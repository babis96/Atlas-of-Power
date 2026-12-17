import unittest
from candidate import interval_length

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(interval_length(1967,1974),8)
        self.assertEqual(interval_length(1900,1900),1)
        with self.assertRaises(ValueError): interval_length(2,1)

if __name__ == "__main__":
    unittest.main()
