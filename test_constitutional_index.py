import json,unittest
from pathlib import Path
class ConstitutionalIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path("docs/constitutional-data.json").read_text(encoding="utf-8"))
        cls.rows=cls.data["records"]
    def test_count(self):
        self.assertEqual(len(self.rows),24)
        self.assertEqual(len({r["id"] for r in self.rows}),24)
    def test_modern_scope(self):
        years=[r["year"] for r in self.rows]
        self.assertEqual(years,sorted(years))
        self.assertTrue(all(1821<=y<=2026 for y in years))
        self.assertEqual(sum(y<1900 for y in years),13)
    def test_sources(self):
        for r in self.rows:
            self.assertTrue(self.data["sources"][r["source"]].startswith("https://www.hellenicparliament.gr/"))
    def test_distinct_historical_status(self):
        self.assertEqual([r["year"] for r in self.rows if r["kind"]=="dictatorship_text"],[1968,1973])
        self.assertEqual([r["year"] for r in self.rows if r["kind"]=="revision" and r["year"]>1975],[1986,2001,2008,2019])
    def test_factual_metadata_only(self):
        for r in self.rows:
            self.assertEqual(set(r),{"id","year","label","kind","source"})
if __name__=="__main__":unittest.main()
