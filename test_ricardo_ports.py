import unittest
from verify_ricardo_ports import flags,git_sha,finite
class PortTests(unittest.TestCase):
    def test_hash(self):self.assertEqual(git_sha(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
    def test_missing_flow(self):self.assertEqual(flags({"flow":"?","unit":"1000","currency":"francs","year":"1845"}),"non_numeric_flow")
    def test_zero(self):self.assertEqual(flags({"flow":"0","unit":"1","currency":"francs","year":"1845"}),"")
    def test_qualifiers(self):self.assertEqual(flags({"flow":"1","unit":"0","currency":"","year":"1800"}),"uncertain_unit;missing_currency;uncertain_year")
    def test_nonfinite(self):self.assertFalse(finite("NaN"));self.assertFalse(finite("Infinity"))
