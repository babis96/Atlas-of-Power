import unittest
from candidate import token_counts

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(token_counts(["A","a","A"]),{"A":2,"a":1})
        self.assertEqual(token_counts([]),{})

if __name__ == "__main__":
    unittest.main()
