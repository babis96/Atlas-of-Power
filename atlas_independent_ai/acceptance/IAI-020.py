import unittest
from candidate import missing_years

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(missing_years(1967,1970,[1968,1970,1975]),[1967,1969])
        self.assertEqual(missing_years(1,1,[1]),[])
        with self.assertRaises(ValueError): missing_years(2,1,[])

if __name__ == "__main__":
    unittest.main()
