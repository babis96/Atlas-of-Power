import unittest
from candidate import year_bucket

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(year_bucket(1967),1960)
        self.assertEqual(year_bucket(1900),1900)
        self.assertEqual(year_bucket(1),0)
        for x in [True,0,10000,"1900"]:
            with self.assertRaises(ValueError): year_bucket(x)

if __name__ == "__main__":
    unittest.main()
