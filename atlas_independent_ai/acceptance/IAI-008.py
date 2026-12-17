import unittest
from candidate import jaccard

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertAlmostEqual(jaccard(["a","a","b"],["b","c"]),1/3)
        self.assertEqual(jaccard([],[]),1.0)
        self.assertEqual(jaccard([],["a"]),0.0)
        with self.assertRaises(ValueError): jaccard([1],[])

if __name__ == "__main__":
    unittest.main()
