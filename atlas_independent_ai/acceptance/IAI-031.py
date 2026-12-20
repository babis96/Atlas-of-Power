import unittest
from candidate import historical_date_bounds


class Tests(unittest.TestCase):
    def test_partial_dates(self):
        for value, expected in [
            ("1821", ("1821-01-01", "1821-12-31")),
            ("0001", ("0001-01-01", "0001-12-31")),
            ("9999-12", ("9999-12-01", "9999-12-31")),
            ("1900-02", ("1900-02-01", "1900-02-28")),
            ("2000-02", ("2000-02-01", "2000-02-29")),
            ("1974-04", ("1974-04-01", "1974-04-30")),
            ("1974-07-24", ("1974-07-24", "1974-07-24")),
            ("2000-02-29", ("2000-02-29", "2000-02-29")),
        ]:
            with self.subTest(value=value):
                self.assertEqual(historical_date_bounds(value), expected)

    def test_invalid_dates_do_not_gain_precision(self):
        for value in (None, 1974, "", "0000", "10000", "1974-7", "1974-07-4", "1974-00",
                      "1974-13", "1900-02-29", "1974-04-31", "1974-07-00", " 1974",
                      "1974\n", "１９７４", "1974/07", "1974-07-24T00:00:00"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                historical_date_bounds(value)


if __name__ == "__main__":
    unittest.main()
