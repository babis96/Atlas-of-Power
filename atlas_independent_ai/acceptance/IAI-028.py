import unittest
from candidate import neighbors

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(neighbors([("a","b"),("c","a"),("a","b"),("a","d")],"a"),["b","d"])
        self.assertEqual(neighbors([],"a"),[])

if __name__ == "__main__":
    unittest.main()
