import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from productivity import report

class ProductivityTests(unittest.TestCase):
    def test_local_history_does_not_block_pending_work(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            instant = dt.datetime(2026, 12, 17, tzinfo=dt.timezone.utc)
            (root / "backlog.json").write_text(json.dumps([{"id":"IAI-001"},{"id":"IAI-002"}]))
            state = {"accepted":{"IAI-001":{"provider":"local"}}, "calls":{"local":[instant.timestamp()]*24}, "events":[{"status":"candidate-pass"}]}
            (root / "checkpoint.json").write_text(json.dumps(state))
            result = report(root, instant)
            self.assertEqual(result["accepted"], 1)
            self.assertEqual(result["pending"], ["IAI-002"])
            self.assertEqual(result["local_status"], "ready")
            self.assertEqual(report(root, instant + dt.timedelta(days=1))["local_status"], "ready")
            state["accepted"]["IAI-002"] = {"provider":"local"}
            (root / "checkpoint.json").write_text(json.dumps(state))
            self.assertEqual(report(root, instant)["local_status"], "complete")
