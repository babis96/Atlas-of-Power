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

    def test_duplicates_are_scoped_to_task_and_legacy_events_are_unknown(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "backlog.json").write_text("[]")
            events = [
                {"task": task, "status": "candidate-failed-isolated-qa",
                 **({"candidate_sha256": digest} if digest else {})}
                for task, digest in [("A", "a" * 64), ("A", "a" * 64), ("B", "a" * 64),
                                     ("A", "b" * 64), ("A", None), ("A", "invalid")]
            ]
            events.append({"task": "A", "status": "candidate-pass", "candidate_sha256": "a" * 64})
            (root / "checkpoint.json").write_text(json.dumps({
                "event_ledger": {str(i): event for i, event in enumerate(events)}
            }))
            self.assertEqual(report(root)["failed_candidate_repeats"], {
                "total": 6, "fingerprinted": 4, "distinct_task_candidates": 3,
                "repeat_attempts": 1, "unknown": 2,
            })
