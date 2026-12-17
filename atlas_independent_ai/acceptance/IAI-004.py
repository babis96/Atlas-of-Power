import unittest
from candidate import overlaps

class Tests(unittest.TestCase):
    def test_overlap(self):
        self.assertTrue(overlaps(1900, 1910, 1910, 1920))
        self.assertTrue(overlaps(1900, 1950, 1910, 1920))
        self.assertFalse(overlaps(1900, 1909, 1910, 1920))
        self.assertFalse(overlaps(1910, 1920, 1900, 1909))
    def test_invalid(self):
        for args in [(1910,1900,1900,1920),(1900,1910,1920,1900),(True,1910,1900,1920),("1900",1910,1900,1920)]:
            with self.assertRaises(ValueError):
                overlaps(*args)

if __name__ == "__main__":
    unittest.main()
