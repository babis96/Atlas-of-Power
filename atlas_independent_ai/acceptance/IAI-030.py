import unittest
from candidate import rank_counts

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(rank_counts({"b":2,"a":2,"c":3}),[("c",3),("a",2),("b",2)])
        self.assertEqual(rank_counts({}),[])

if __name__ == "__main__":
    unittest.main()
