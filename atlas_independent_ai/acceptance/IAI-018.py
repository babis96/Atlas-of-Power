import unittest
from candidate import contains_year

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertTrue(contains_year(1967,1974,1974))
        self.assertFalse(contains_year(1967,1974,1975))
        with self.assertRaises(ValueError): contains_year(2,1,1)

if __name__ == "__main__":
    unittest.main()
