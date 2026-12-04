"""Verify historical archival references separately from trade observations."""
import json,unittest
from pathlib import Path
def load(name):return json.loads(Path("docs",name).read_text(encoding="utf-8"))
class HistoricalReferenceTests(unittest.TestCase):
    def test_bank_series(self):
        d=load("bank-archive-series.json")
        self.assertEqual(len(d["records"]),16)
        self.assertEqual(len({r["id"] for r in d["records"]}),16)
        for r in d["records"]:
            self.assertEqual(r["type"],"archival_coverage")
            self.assertTrue(1821<=r["archive_start"]<=r["archive_end"]<=2026)
            self.assertIn(r["source"],d["sources"])
            self.assertNotIn("established",r)
    def test_bank_events(self):
        d=load("bank-archive-series.json")
        self.assertEqual(len(d["additional_events"]),2)
        for r in d["additional_events"]:
            self.assertIn(r["source"],d["sources"])
            if r["type"]=="operating_interval":
                self.assertTrue(1821<=r["start"]<=r["end"]<=2026)
            else:
                self.assertTrue(1821<=r["year"]<=2026)
    def test_ports(self):
        d=load("historical-port-events.json")
        self.assertEqual(len(d["records"]),11)
        self.assertEqual(len({r["id"] for r in d["records"]}),11)
        self.assertEqual([r["year"] for r in d["records"]],sorted(r["year"] for r in d["records"]))
        for r in d["records"]:
            self.assertTrue(1821<=r["year"]<=2026)
            self.assertIn(r["source"],d["sources"])
    def test_sources(self):
        for name in ("historical-port-events.json","bank-archive-series.json"):
            d=load(name)
            self.assertTrue(all(v.startswith("https://") for v in d["sources"].values()))
    def test_ekt_receipt(self):
        d=load("ekt-history-coverage.json")
        self.assertEqual(sum(d["dates"].values()),1644)
        self.assertEqual(len(set(d["page_sha256"])),17)
        self.assertEqual(d["verification"]["status"],"success")
        self.assertEqual(d["license"],"CC0 1.0")
if __name__=="__main__":unittest.main()
