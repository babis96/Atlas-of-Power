import unittest
from candidate import directed_edges

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(directed_edges([{"source":"b","target":"a"},{"source":"a","target":"b"},{"source":"a","target":"a"}]),[("a","a"),("a","b"),("b","a")])

if __name__ == "__main__":
    unittest.main()
