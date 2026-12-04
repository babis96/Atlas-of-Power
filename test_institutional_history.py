"""Structural QA for source-local institutional records; not independent fact checking."""
import json,unittest
from pathlib import Path
def load(name):return json.loads(Path("docs",name).read_text(encoding="utf-8"))
class InstitutionalHistoryTests(unittest.TestCase):
    def test_development_finance(self):
        d=load("development-finance-history.json")
        ids={r["id"] for r in d["organizations"]}
        self.assertEqual(len(ids),len(d["organizations"]))
        self.assertEqual(len(ids),11)
        self.assertEqual(len(d["relations"]),6)
        for r in d["organizations"]:
            self.assertTrue(r["source"].startswith("https://"))
            if r["established"] is not None:self.assertTrue(1821<=r["established"]<=1974)
        for r in d["relations"]:
            self.assertIn(r["subject"],ids);self.assertIn(r["object"],ids)
            self.assertNotEqual(r["subject"],r["object"])
            self.assertTrue(r["source"].startswith("https://"))
            self.assertNotEqual(r["year"] is None,r["not_before"] is None)
        self.assertEqual(sum(r["not_before"]==1929 for r in d["relations"]),2)
    def test_industry(self):
        d=load("industry-infrastructure-history.json")
        self.assertEqual(len(d["records"]),11)
        self.assertEqual(len({r["id"] for r in d["records"]}),11)
        for r in d["records"]:
            self.assertTrue(1821<=r["start"]<=r["end"]<=2026)
            self.assertIn(r["source"],d["sources"])
        self.assertEqual(len(d["relations"]),1)
    def test_shipping(self):
        d=load("shipping-company-history.json")
        self.assertEqual(len(d["records"]),9)
        self.assertEqual(len(d["relations"]),4)
        self.assertEqual(len({r["id"] for r in d["records"]}),9)
        for r in d["records"]:
            self.assertTrue(1821<=r["year"]<=1974)
            self.assertIn(r["source"],d["sources"])
        for r in d["relations"]:
            self.assertNotEqual(r["subject"],r["object"])
            self.assertIn(r["source"],d["sources"])
    def test_public_institutions(self):
        d=load("public-institutions-history.json")
        self.assertEqual(len(d["records"]),13)
        self.assertEqual(len({r["id"] for r in d["records"]}),13)
        for r in d["records"]:
            self.assertTrue(1821<=r["year"]<=1974)
            self.assertIn(r["source"],d["sources"])
        self.assertEqual(len(d["relations"]),1)
    def test_archive_receipt(self):
        d=load("sealit-ship-archive-receipt.json")
        self.assertEqual(d["license"],"CC BY 4.0")
        self.assertEqual(d["record_directories"],71)
        self.assertEqual(sum(d["files_by_kind"].values()),497)
        self.assertEqual(d["archive_members"],497)
        self.assertEqual(d["archive_md5"],"24fdc70b65f48f943b6457098733b82f")
        self.assertEqual(d["verification"]["status"],"success")
        self.assertFalse(d["verification"]["raw_payloads_published"])
if __name__=="__main__":unittest.main()
