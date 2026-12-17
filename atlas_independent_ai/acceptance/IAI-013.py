import unittest
from candidate import shared_sources

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(shared_sources(["a","a","b"],["a","c"]),1)
        self.assertEqual(shared_sources([],[]),0)

if __name__ == "__main__":
    unittest.main()
