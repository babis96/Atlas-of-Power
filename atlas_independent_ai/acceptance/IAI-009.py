import unittest
from candidate import intersection

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(intersection(["b","a","a"],["a","b","c"]),["a","b"])
        self.assertEqual(intersection([],["a"]),[])

if __name__ == "__main__":
    unittest.main()
