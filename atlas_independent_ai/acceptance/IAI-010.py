import unittest
from candidate import difference

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(difference(["b","a","b"],["a"]),["b"])
        self.assertEqual(difference(["a"],["a"]),[])

if __name__ == "__main__":
    unittest.main()
