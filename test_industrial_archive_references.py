import json,unittest
from pathlib import Path
class ArchiveReferencesTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path("docs/industrial-archive-references.json").read_text(encoding="utf-8"))
        self.rows=self.data["records"]
    def test_records(self):
        self.assertEqual(len(self.rows),8)
        self.assertEqual(len({r["source"] for r in self.rows}),8)
    def test_date_precision(self):
        self.assertTrue(all(1821<=r["document_year_from"]<=r["document_year_to"]<=2026 for r in self.rows))
        self.assertEqual(sum(r["document_year_to"]<1950 for r in self.rows),3)
        self.assertEqual(sum(r["date_basis"]=="normalized range" for r in self.rows),2)
    def test_scope(self):
        self.assertEqual(self.data["metadata_license"],"CC0 1.0")
        for r in self.rows:
            self.assertTrue(r["source"].startswith("https://www.searchculture.gr/aggregator/edm/pandektis_industrial/"))
            self.assertEqual(set(r),{"source","label","place","sector","document_year_from","document_year_to","date_basis"})
