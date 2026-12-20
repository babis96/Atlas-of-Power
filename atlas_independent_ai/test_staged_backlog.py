"""Integration coverage for approved multi-stage synthetic work."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import engine
import local_runner
from task_planner import plan


class StagedBacklogTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "candidates").mkdir()
        (self.root / "acceptance").mkdir()
        self.tasks = [
            {"id": "IAI-103", "spec": "stage 3: summarize normalized labels", "depends_on": ["IAI-102"]},
            {"id": "IAI-102", "spec": "stage 2: normalize valid labels", "depends_on": ["IAI-101"]},
            {"id": "IAI-101", "spec": "stage 1: validate raw labels"},
        ]
        for task in self.tasks:
            (self.root / "acceptance" / (task["id"] + ".py")).write_text("# fixed acceptance fixture\n")
        (self.root / "backlog.json").write_text("[]")
        (self.root / "trusted_specs.json").write_text(json.dumps(self.tasks))
        self.state = self.root / "checkpoint.json"
        self.state.write_text("{}")
        self.env = {"ATLAS_AI_LIVE": "1", "ATLAS_LOCAL_ONLY": "1"}

    @staticmethod
    def transport(*args):
        return {"choices": [{"finish_reason": "stop", "message": {"content": "value = 1"}}]}

    def test_failed_stage_blocks_children_then_saved_pass_unlocks_chain(self):
        seen = []

        def tester(code, tid, root):
            accepted = json.loads(self.state.read_text()).get("accepted", {})
            seen.append(tid)
            if tid == "IAI-101" and len(seen) == 1:
                raise engine.AcceptanceFailure(["Tests.test_labels"])
            task = next(item for item in self.tasks if item["id"] == tid)
            for dep in task.get("depends_on", []):
                self.assertEqual(accepted[dep]["qa"], "isolated-pass")
            return True

        engine.run(self.root, self.env, self.transport, tester)
        self.assertEqual(seen, ["IAI-101"])
        self.assertTrue(local_runner.has_pending(self.root))
        engine.run(self.root, self.env, self.transport, tester)
        self.assertEqual(seen, ["IAI-101", "IAI-101", "IAI-102", "IAI-103"])
        state = json.loads(self.state.read_text())
        self.assertEqual(len(state["calls"]["local"]), 4)
        self.assertEqual(set(state["accepted"]), {t["id"] for t in self.tasks})
        self.assertFalse(local_runner.has_pending(self.root))

    def test_unlocked_stage_rolls_over_without_exceeding_batch_limit(self):
        seen = []

        def tester(code, tid, root):
            seen.append(tid)
            return True

        with patch.object(engine, "MAX_RUN", 2):
            engine.run(self.root, self.env, self.transport, tester)
        self.assertEqual(seen, ["IAI-101", "IAI-102"])
        self.assertEqual(len(json.loads(self.state.read_text())["calls"]["local"]), 2)
        engine.run(self.root, self.env, self.transport, tester)
        self.assertEqual(seen, ["IAI-101", "IAI-102", "IAI-103"])

    def test_non_qa_receipt_cannot_unlock_stages_or_launch_local_runtime(self):
        state = {"accepted": {"IAI-101": {"qa": "pending"}}}
        self.state.write_text(json.dumps(state))
        self.assertEqual(plan(self.tasks, state), [])
        self.assertFalse(local_runner.has_pending(self.root))

    def test_unknown_duplicate_and_cyclic_prerequisites_fail_before_inference(self):
        for deps, error in [
            (["IAI-999"], "invalid prerequisite"),
            (["IAI-101", "IAI-101"], "duplicate prerequisite"),
            (["IAI-103"], "cyclic task"),
        ]:
            with self.subTest(deps=deps):
                tasks = [*self.tasks[:-1], {**self.tasks[-1], "depends_on": deps}]
                (self.root / "trusted_specs.json").write_text(json.dumps(tasks))
                with self.assertRaisesRegex(ValueError, error):
                    engine.run(self.root, self.env, lambda *args: self.fail("reserved inference"))
                self.assertEqual(json.loads(self.state.read_text()), {})
