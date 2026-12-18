import unittest
from candidate import version_links as fn


class Contract(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(fn([("A","2","X"),("B","1","X"),("A","1","Y"),("A","2","X")]), {"A":[("1","Y"),("2","X")],"B":[("1","X")]})
        self.assertEqual(fn([]), {})
        with self.assertRaises(ValueError): fn([("A","1","X"),("A","1","Y")])


if __name__ == "__main__":
    unittest.main()
