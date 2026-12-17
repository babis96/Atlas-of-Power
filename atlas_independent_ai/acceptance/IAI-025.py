import unittest
from candidate import evidence_pairs

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(evidence_pairs([{"source_id":"s","locator":"2"},{"source_id":"s","locator":"1"},{"source_id":"s","locator":"2"}]),[("s","1"),("s","2")])
        self.assertEqual(evidence_pairs([]),[])

if __name__ == "__main__":
    unittest.main()
