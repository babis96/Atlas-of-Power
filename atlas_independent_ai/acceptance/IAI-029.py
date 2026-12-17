import unittest
from candidate import indegree

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(indegree([("a","b"),("a","b"),("c","b"),("b","b"),("b","d")],"b"),3)
        self.assertEqual(indegree([],"a"),0)

if __name__ == "__main__":
    unittest.main()
