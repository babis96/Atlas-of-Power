import unittest
from candidate import compare_date_bounds


class Tests(unittest.TestCase):
    def test_relations(self):
        left = ("1974-01-01", "1974-01-31")
        self.assertEqual(compare_date_bounds(left, ("1974-02-01", "1974-02-28")), ("before", 0))
        self.assertEqual(compare_date_bounds(left, ("1973-01-01", "1973-12-31")), ("after", 0))
        self.assertEqual(compare_date_bounds(left, ("1974-01-31", "1974-02-10")), ("overlap", 1))
        self.assertEqual(compare_date_bounds(left, ("1974-01-03", "1974-01-06")), ("overlap", 4))
        self.assertEqual(compare_date_bounds(left, left), ("overlap", 31))
        self.assertEqual(compare_date_bounds(("1968-02-28", "1968-03-01"),
                                             ("1968-02-29", "1968-03-03")), ("overlap", 2))

    def test_bounds(self):
        self.assertEqual(compare_date_bounds(("9999-12-31", "9999-12-31"),
                                             ("9999-12-01", "9999-12-31")), ("overlap", 1))
        valid = ("1974-01-01", "1974-01-31")
        for invalid in (["1974-01-01", "1974-01-31"], (), "1974-01-01", None,
                        ("1974-02-01", "1974-01-01"), ("1974-1-01", "1974-01-31"),
                        ("1974-01-01", "1974-02-29"), ("１９７４-01-01", "1974-12-31"),
                        ("1974-01-01\n", "1974-12-31"), (None, "1974-01-31")):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    compare_date_bounds(invalid, valid)
                with self.assertRaises(ValueError):
                    compare_date_bounds(valid, invalid)


if __name__ == "__main__":
    unittest.main()
