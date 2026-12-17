import unittest
from candidate import source_coverage

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(source_coverage(["A","B","A"]),{"A":2,"B":1})
        self.assertEqual(source_coverage([]),{})
        for x in [[""],[1],"A"]:
            with self.assertRaises(ValueError): source_coverage(x)

if __name__ == "__main__":
    unittest.main()
