import unittest
from candidate import reconcile_counts as fn


class Contract(unittest.TestCase):
    def test_examples(self):
        self.assertTrue(fn(10,4,3,2,1))
        self.assertTrue(fn(0,0,0,0,0))
        self.assertFalse(fn(3,1,1,1,1))
        for bad in (-1, True, 2.0, "2"):
            with self.assertRaises(ValueError): fn(2,0,0,0,bad)


if __name__ == "__main__":
    unittest.main()
