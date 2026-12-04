import unittest
from verify_coverage_ledger import counts,blob_sha
class LedgerTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(counts([{"year":1821},{"year":1843},{"year":1844},{"year":2026}],"annual_observations"),[2,1,0,0,0,0,1])
    def test_duplicate_annual(self):
        with self.assertRaises(ValueError): counts([{"year":1821},{"year":1821}],"annual_observations")
    def test_same_year_events(self):
        self.assertEqual(counts([{"year":1821},{"year":1821}],"event_index_entries")[0],2)
    def test_outside(self):
        for y in [1820,2027,True,"1821"]:
            with self.assertRaises(ValueError): counts([{"year":y}],"event_index_entries")
    def test_git_empty_blob(self):
        self.assertEqual(blob_sha(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
