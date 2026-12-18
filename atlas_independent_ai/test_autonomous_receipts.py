import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from verify_autonomous_receipts import verify


class ReceiptTests(unittest.TestCase):
    def test_verify_candidate_bytes_and_model_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "candidates").mkdir()
            candidate = root / "candidates/IAI-005.py.txt"
            candidate.write_bytes(b"fixture\n")
            digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
            receipt = dict(provider="local", model="b", repaired_from_model="a", qa="isolated-pass", sha256=digest)
            event = dict(task="IAI-005", provider="local", model="b", previous_model="a", role="repair", status="candidate-pass")
            state = {"accepted": {"IAI-005": receipt}, "event_ledger": {"fixture": event}}
            path = root / "checkpoint.json"
            path.write_text(json.dumps(state))
            self.assertEqual(verify(root)[0]["sha256"], digest)
            candidate.write_bytes(b"fixture\r\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                verify(root)
            candidate.write_bytes(b"fixture\n")
            event["previous_model"] = "c"
            path.write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError, "event"):
                verify(root)

    def test_explicit_malformed_local_handoffs_fail_closed(self):
        for author, model in [("a", "a"), ("a", " a "), ("a", None), (None, "b"), ("", "b"), ("a", 9)]:
            with self.subTest(author=author, model=model), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                receipt = dict(provider="local", model=model, repaired_from_model=author)
                (root / "checkpoint.json").write_text(json.dumps({"accepted": {"IAI-005": receipt}}))
                with self.assertRaisesRegex(ValueError, "independent model pair"):
                    verify(root)

    def test_non_handoff_and_interactive_receipts_are_not_counted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            state = {"accepted": {"IAI-005": {"provider": "local", "model": "a"},
                                  "IAI-006": {"provider": "interactive-session", "repaired_from_model": "a"}}}
            (root / "checkpoint.json").write_text(json.dumps(state))
            self.assertEqual(verify(root), [])
