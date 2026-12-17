import unittest
from candidate import year_histogram

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(year_histogram([1967,1974,1967]),{1967:2,1974:1})
        self.assertEqual(year_histogram([]),{})

if __name__ == "__main__":
    unittest.main()
