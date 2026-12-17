import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from autonomous_repair import MODELS
from engine import Stop, now, run
from event_ledger import append_event


class HandoffBudgetTests(unittest.TestCase):
    def test_rotate_mid_batch_and_transfer_only_unused_slots(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tasks = ["IAI-005", "IAI-006", "IAI-007"]
            (root / "backlog.json").write_text(json.dumps([{"id": t, "spec": "fixture"} for t in tasks]))
            state = {"repairs": {t: {"source": "fixture", "checks": [], "model": MODELS["7b"]} for t in tasks}}
            append_event(state, {"provider": "local", "status": "finish-length", "model": MODELS["deepseek"],
                                 "at": now().isoformat(), "task": tasks[0]})
            (root / "checkpoint.json").write_text(json.dumps(state))
            env = {"ATLAS_AI_LIVE": "1", "ATLAS_HANDOFF": "1", "ATLAS_LOCAL_ONLY": "1", "ATLAS_LOCAL_MODEL": "deepseek"}
            with patch("engine.infer", side_effect=Stop("finish-length", MODELS["deepseek"])) as infer:
                self.assertEqual(run(root, env), "rotate:2")
                self.assertEqual(infer.call_count, 1)
            env.update(ATLAS_LOCAL_MODEL="granite", ATLAS_REMAINING="2")
            with patch("engine.infer", side_effect=Stop("finish-length", MODELS["granite"])) as infer:
                self.assertEqual(run(root, env), "run-budget")
                self.assertEqual(infer.call_count, 2)
