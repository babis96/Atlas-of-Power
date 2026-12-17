import unittest
from candidate import coverage_ratio

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(coverage_ratio(3,4),.75)
        self.assertEqual(coverage_ratio(0,0),0.0)
        with self.assertRaises(ValueError): coverage_ratio(5,4)
        with self.assertRaises(ValueError): coverage_ratio(True,4)

if __name__ == "__main__":
    unittest.main()
