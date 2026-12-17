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
            engine.run(root, env, fake, lambda *args: True)
            self.assertIn("Acceptance.test_exact", prompts[1])
            self.assertIn("def f(): return 1", prompts[1])
            state = json.loads((root/"checkpoint.json").read_text())
            self.assertEqual(len(state["calls"]["local"]), 2)
            self.assertFalse(state["repairs"])
            self.assertIn("IAI-002",state["accepted"])
