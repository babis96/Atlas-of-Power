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
            (root / "acceptance").mkdir()
            fixed_test = "# immutable synthetic acceptance fixture\n"
            fixture = root / "acceptance" / "IAI-002.py"
            fixture.write_text(fixed_test)
            prompts, tested, sampling = [], [], []
            def fake(url, key, payload):
                prompts.append(payload["messages"][1]["content"])
                sampling.append((payload["temperature"], payload["max_tokens"]))
                return {"choices": [{"finish_reason": "stop",
                                     "message": {"content": "def f(): return 1"}}]}
            def reject(code, *args):
                tested.append(code)
                raise engine.AcceptanceFailure(["Acceptance.test_exact"])
            env = {"ATLAS_AI_LIVE": "1", "ATLAS_LOCAL_ONLY": "1"}
            for _ in range(5):
                engine.run(root, env, fake, reject)
            self.assertNotIn("same candidate failed", prompts[0])
            self.assertNotIn("same candidate failed", prompts[1])
            self.assertIn("same candidate failed", prompts[2])
            self.assertIn("def f(): return 1", prompts[3])
            self.assertNotIn("def f(): return 1", prompts[4])
            self.assertIn("Acceptance.test_exact", prompts[4])
            self.assertIn("Write a fresh implementation", prompts[4])
            self.assertEqual(sampling, [(0.1, 1024)] * 2 + [(0.35, 1024)] * 3)
            checkpoint = json.loads((root / "checkpoint.json").read_text())
            self.assertEqual(checkpoint["events"][-1]["sampling"], "local-repeat-diversity")
            self.assertEqual(checkpoint["events"][-1]["repair_context"], "contract-only")
            self.assertEqual(len(checkpoint["calls"]["local"]), 5)
            self.assertTrue(all(fixed_test in prompt for prompt in prompts))
            self.assertEqual(fixture.read_text(), fixed_test)
            self.assertEqual(len(tested), 5)
            self.assertFalse(list((root / "candidates").iterdir()))

    def test_long_candidate_repeat_uses_full_digest_not_prompt_prefix(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text('[{"id":"IAI-002","spec":"synthetic"}]')
            (root / "checkpoint.json").write_text("{}")
            source = "# " + ("x" * 3090) + "\nvalue = 1\n# source tail"
            prompt_list = []
            def fake(url, key, payload):
                prompt_list.append(payload["messages"][1]["content"])
                return {"choices": [{"finish_reason": "stop", "message": {"content": source}}]}
            def reject(*args):
                raise engine.AcceptanceFailure(["Acceptance.test_exact"])
            env = {"ATLAS_AI_LIVE": "1", "ATLAS_LOCAL_ONLY": "1"}
            for _ in range(3):
                engine.run(root, env, fake, reject)
            checkpoint = json.loads((root / "checkpoint.json").read_text())
            repair = checkpoint["repairs"]["IAI-002"]
            self.assertEqual(len(repair["source"]), 3000)
            self.assertIn("same candidate failed", prompt_list[2])
            self.assertNotIn("source tail", prompt_list[2])
            for prompt in prompt_list[1:]:
                self.assertIn("The previous source is incomplete", prompt)
                self.assertIn("Write a fresh implementation", prompt)
                self.assertIn("Acceptance.test_exact", prompt)
                self.assertNotIn("Previous source:", prompt)
                self.assertNotIn("x" * 100, prompt)
            self.assertEqual(len(checkpoint["calls"]["local"]), 3)
            self.assertFalse(checkpoint.get("accepted"))
            self.assertEqual(checkpoint["events"][-1]["repair_context"], "contract-only")
            self.assertEqual(repair["candidate_sha256"],
                             hashlib.sha256(engine.validate(source).encode("utf-8")).hexdigest())

    def test_local_prompt_exposes_the_guard_import_allowlist(self):
        with tempfile.TemporaryDirectory() as td:
            state_path = Path(td) / "checkpoint.json"
            payloads = []
            def fake(url, key, payload):
                payloads.append(payload)
                return {"choices": [{"finish_reason": "stop", "message": {"content": "value = 1"}}]}
            engine.infer("local", {"id": "IAI-002", "spec": "synthetic"}, "none",
                         {}, state_path, {}, fake)
            allowlist = "Allowed imports only: " + ", ".join(sorted(engine.ALLOWED_IMPORTS)) + "."
            self.assertIn(allowlist, payloads[0]["messages"][0]["content"])
            self.assertEqual(payloads[0]["max_tokens"], 1024)
            self.assertEqual(engine.validate("import json\nvalue = 1"), "import json\nvalue = 1\n")
            with self.assertRaises(engine.Stop):
                engine.validate("import os\nvalue = 1")

    def test_distinct_cross_model_plateau_uses_contract_checklist_without_raising_limits(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text('[{"id":"IAI-002","spec":"synthetic"}]')
            (root / "checkpoint.json").write_text("{}")
            payloads = []
            def fake(url, key, payload):
                payloads.append(payload)
                return {"choices": [{"finish_reason": "stop",
                                     "message": {"content": f"value = {len(payloads)}"}}]}
            def reject(*args):
                raise engine.AcceptanceFailure(["Acceptance.test_contract"])
            env = {"ATLAS_AI_LIVE": "1", "ATLAS_LOCAL_ONLY": "1"}
            for model in ["7b", "granite"] * 4:
                engine.run(root, {**env, "ATLAS_LOCAL_MODEL": model}, fake, reject)
            prompt = lambda p: p["messages"][1]["content"]
            self.assertIn("Previous source:", prompt(payloads[5]))
            self.assertNotIn("Different implementations", prompt(payloads[5]))
            self.assertIn("Different implementations", prompt(payloads[6]))
            self.assertIn("Acceptance.test_contract", prompt(payloads[6]))
            self.assertNotIn("Previous source:", prompt(payloads[6]))
            self.assertTrue(all(p["max_tokens"] == 1024 for p in payloads))
            state = json.loads((root / "checkpoint.json").read_text())
            self.assertEqual(len(state["calls"]["local"]), 8)
            self.assertEqual(state["events"][-1]["repair_strategy"], "validate-contract-cases")
            self.assertFalse(state.get("accepted"))

    def test_plateau_excludes_infrastructure_or_a_changed_failure(self):
        checks = ["Tests.test_contract"]
        events = [
            {"task": "IAI-002", "provider": "local", "at": str(i),
             "status": "candidate-failed-isolated-qa", "failed_checks": checks,
             "candidate_sha256": str(i), "model": str(i % 2)} for i in range(6)
        ]
        self.assertTrue(engine.stalled_local_repair(events, "IAI-002", checks))
        for override in [
            {"status": "qa-timeout"}, {"failed_checks": ["Tests.test_other"]},
            {"candidate_sha256": None}, {"task": "IAI-003"}, {"provider": "groq"},
        ]:
            with self.subTest(override=override):
                self.assertFalse(engine.stalled_local_repair(
                    events[:-1] + [{**events[-1], **override}], "IAI-002", checks))
