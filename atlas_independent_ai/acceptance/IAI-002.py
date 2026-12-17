import hashlib, json, unittest
from candidate import evidence_id
class Acceptance(unittest.TestCase):
    def test_exact(self):
        args = ("ΦΕΚ", "σ. 12", "  Τεκμήριο ")
        expected = hashlib.sha256(json.dumps(args, ensure_ascii=False, separators=(",",":")).encode()).hexdigest()
        self.assertEqual(evidence_id(*args), expected)
    def test_boundary(self):
        self.assertNotEqual(evidence_id("ab","c","d"), evidence_id("a","bc","d"))
    def test_invalid(self):
        for args in [("", "p", "q"), ("s", None, "q"), ("s", "p", 123)]:
            with self.assertRaises(ValueError): evidence_id(*args)
if __name__ == "__main__": unittest.main()
