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
