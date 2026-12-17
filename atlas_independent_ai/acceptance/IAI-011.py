import unittest
from candidate import union

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(union(["b","a"],["c","a"]),["a","b","c"])
        self.assertEqual(union([],[]),[])

if __name__ == "__main__":
    unittest.main()
