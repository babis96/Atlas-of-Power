import json,unittest
from pathlib import Path
class PlantAndSchemaTests(unittest.TestCase):
    def load(self,name):return json.loads(Path("docs",name).read_text(encoding="utf-8"))
    def test_plants(self):
        d=self.load("historical-industrial-plants.json")
        self.assertEqual(len(d["records"]),8)
        self.assertEqual(len({r["id"] for r in d["records"]}),8)
        for r in d["records"]:
            self.assertTrue(1821<=r["year"]<=2026)
            self.assertTrue(r["source_refs"])
            self.assertTrue(all(s in d["sources"] for s in r["source_refs"]))
        events={r["id"]:r["year"] for r in d["records"]}
        self.assertLess(events["gas-foundation"],events["gas-operation"])
        self.assertLess(events["brick-foundation"],events["brick-closure"])
    def test_undated_measurements(self):
        d=self.load("historical-industrial-plants.json")
        self.assertEqual(len(d["measurements"]),3)
        self.assertEqual({r["metric"]:r["value"] for r in d["measurements"]},{"site_area":22000,"installed_power":300,"employment":250})
        self.assertTrue(all(r["year"] is None and r["source"] in d["sources"] for r in d["measurements"]))
    def test_schema_receipt(self):
        d=self.load("sealit-schema-receipt.json")
        self.assertEqual(d["ship_files"],71)
        self.assertEqual(d["record_files"],71)
        self.assertEqual(d["explicit_expected_ship_class_occurrences"],0)
        self.assertEqual(d["verification"]["run_id"],47434987563)
        self.assertEqual(d["verification"]["conclusion"],"success")
        self.assertEqual(d["license"],"CC BY 4.0")
        self.assertNotIn("distinct_ship_uris",d)
    def test_source_status(self):
        d=self.load("sealit-source.json")
        self.assertEqual(d["verification"]["schema_receipt"],"sealit-schema-receipt.json")
        self.assertIn("not established",d["status"])
