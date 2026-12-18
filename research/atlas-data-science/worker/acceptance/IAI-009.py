import unittest
from candidate import source_key as fn


class Contract(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fn("bank","Α-1"), ("bank","Α-1"))
        self.assertNotEqual(fn("bank","1"),fn("court","1"))
        self.assertNotEqual(fn("a:b","c"),fn("a","b:c"))
        for bad in (None, 1, "", " "):
            with self.assertRaises(ValueError): fn(bad,"x")
            with self.assertRaises(ValueError): fn("x",bad)


if __name__ == "__main__":
    unittest.main()
