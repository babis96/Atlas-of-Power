import unittest
from candidate import interval_intersection

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(interval_intersection(1,5,5,8),(5,5))
        self.assertIsNone(interval_intersection(1,4,5,8))
        with self.assertRaises(ValueError): interval_intersection(5,1,2,3)

if __name__ == "__main__":
    unittest.main()
