import json,unittest
from pathlib import Path
class InstitutionalMilestonesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(Path("docs/institutional-milestones.json").read_text(encoding="utf-8"))
        cls.rows=cls.data["records"]
    def test_count(self):
        self.assertEqual(len(self.rows),20)
        self.assertEqual(len({r["id"] for r in self.rows}),20)
    def test_scope_and_order(self):
        years=[r["year"] for r in self.rows]
        self.assertEqual(years,sorted(years))
        self.assertTrue(all(1821<=y<=2026 for y in years))
        self.assertEqual(sum(y<1950 for y in years),15)
    def test_provenance(self):
        for r in self.rows:
            self.assertTrue(r["source_refs"])
            self.assertTrue(all(self.data["sources"][s].startswith("https://") for s in r["source_refs"]))
    def test_sector_counts(self):
        from collections import Counter
        self.assertEqual(Counter(r["sector"] for r in self.rows),{"banking":10,"shipping":6,"industry":2,"market":2})
    def test_metadata_only(self):
        self.assertTrue(all(set(r)=={"id","year","sector","institution","event","source_refs"} for r in self.rows))
