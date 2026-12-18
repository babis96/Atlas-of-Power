import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import engine

class RepairTests(unittest.TestCase):
    def test_resume_repair(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root/"candidates").mkdir()
            (root/"backlog.json").write_text('[{"id":"IAI-002","spec":"synthetic"}]')
            (root/"checkpoint.json").write_text('{}')
            prompts = []
            def fake(url, key, payload):
                prompts.append(payload["messages"][1]["content"])
                return {"choices":[{"finish_reason":"stop","message":{"content":"def f(): return 1"}}]}
            def reject(*args):
                raise engine.AcceptanceFailure(["Acceptance.test_exact"])
            env = {"ATLAS_AI_LIVE":"1","ATLAS_LOCAL_ONLY":"1"}
            engine.run(root, env, fake, reject)
            self.assertFalse(list((root/"candidates").iterdir()))
            checkpoint = json.loads((root / "checkpoint.json").read_text())
            failure, = checkpoint["event_ledger"].values()
            self.assertEqual(failure["status"], "candidate-failed-isolated-qa")
            self.assertEqual(failure["candidate_sha256"],
                             hashlib.sha256(b"def f(): return 1\n").hexdigest())
            self.assertNotIn("source", failure)
            engine.run(root, env, fake, lambda *args: True)
            self.assertIn("Acceptance.test_exact", prompts[1])
            self.assertIn("def f(): return 1", prompts[1])
            state = json.loads((root/"checkpoint.json").read_text())
            self.assertEqual(len(state["calls"]["local"]), 2)
            self.assertFalse(state["repairs"])
            self.assertIn("IAI-002",state["accepted"])

    def test_only_confirmed_repeat_adds_repair_hint_and_keeps_qa(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text('[{"id":"IAI-002","spec":"synthetic"}]')
            (root / "checkpoint.json").write_text("{}")
            prompts, tested = [], []
            def fake(url, key, payload):
                prompts.append(payload["messages"][1]["content"])
                return {"choices": [{"finish_reason": "stop",
                                     "message": {"content": "def f(): return 1"}}]}
            def reject(code, *args):
                tested.append(code)
                raise engine.AcceptanceFailure(["Acceptance.test_exact"])
            env = {"ATLAS_AI_LIVE": "1", "ATLAS_LOCAL_ONLY": "1"}
            for _ in range(3):
                engine.run(root, env, fake, reject)
            self.assertNotIn("same candidate failed", prompts[0])
            self.assertNotIn("same candidate failed", prompts[1])
            self.assertIn("same candidate failed", prompts[2])
            self.assertEqual(len(tested), 3)
            self.assertFalse(list((root / "candidates").iterdir()))
