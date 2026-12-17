import unittest
from candidate import year_gap

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(year_gap(1974,1967),7)
        self.assertEqual(year_gap(1900,1900),0)
        with self.assertRaises(ValueError): year_gap(True,1900)

if __name__ == "__main__":
    unittest.main()
