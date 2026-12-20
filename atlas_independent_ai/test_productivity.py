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

    def test_stage_report_distinguishes_prerequisites_from_capacity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            instant = dt.datetime(2026, 12, 17, tzinfo=dt.timezone.utc)
            (root / "backlog.json").write_text(json.dumps([
                {"id": "IAI-101"}, {"id": "IAI-102", "depends_on": ["IAI-101"]},
                {"id": "IAI-103", "depends_on": ["IAI-101", "IAI-102"]},
            ]))
            path = root / "checkpoint.json"
            state = {"accepted": {"IAI-101": {"provider": "local", "qa": "pending"}}}
            path.write_text(json.dumps(state))
            status = report(root, instant)
            self.assertEqual(status["local_status"], "waiting-for-prerequisites")
            self.assertTrue(status["local_ready"])
            self.assertEqual(status["startable"], [])
            self.assertEqual(status["blocked_by_prerequisites"], {
                "IAI-102": ["IAI-101"], "IAI-103": ["IAI-101", "IAI-102"],
            })
            state["accepted"]["IAI-101"]["qa"] = "isolated-pass"
            state["cooldown"] = {"local": instant.timestamp() + 60}
            path.write_text(json.dumps(state))
            before = path.read_bytes()
            status = report(root, instant)
            self.assertEqual(status["local_status"], "budget-or-cooldown")
            self.assertEqual(status["startable"], ["IAI-102"])
            self.assertEqual(status["blocked_by_prerequisites"], {"IAI-103": ["IAI-102"]})
            status = report(root, instant + dt.timedelta(seconds=61))
            self.assertEqual(status["local_status"], "ready")
            self.assertEqual(path.read_bytes(), before)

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

    def test_verified_tb005_metric_excludes_interactive_repairs(self):
        import hashlib
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text("[]")
            source = b"fixture\n"
            (root / "candidates/IAI-005.py.txt").write_bytes(source)
            state = {
                "accepted": {
                    "IAI-004": dict(provider="interactive-session", model="Codex", repaired_from_model="a"),
                    "IAI-005": dict(provider="local", model="b", repaired_from_model="a",
                                    qa="isolated-pass", sha256=hashlib.sha256(source).hexdigest()),
                },
                "event_ledger": {"fixture": dict(task="IAI-005", provider="local", model="b",
                                                 previous_model="a", role="repair", status="candidate-pass")},
            }
            path = root / "checkpoint.json"
            path.write_text(json.dumps(state))
            metrics = report(root)
            self.assertEqual(metrics["cross_model_repair_passes"], 2)
            self.assertEqual(metrics["verified_tb005_handoffs"], ["IAI-005"])
            self.assertEqual(metrics["verified_tb005_repair_contexts"], {"IAI-005": "unknown"})
            state["event_ledger"]["fixture"]["repair_context"] = "contract-only"
            path.write_text(json.dumps(state))
            self.assertEqual(report(root)["verified_tb005_repair_contexts"], {"IAI-005": "contract-only"})
            state["event_ledger"].clear()
            path.write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError, "missing matching acceptance event"):
                report(root)
