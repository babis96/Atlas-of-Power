"""Structural checks for published non-person historical sources; no live fact-check claim."""
import json,unittest
from pathlib import Path
def load(name):return json.loads(Path("docs",name).read_text(encoding="utf-8"))
class MaritimeInstitutionTests(unittest.TestCase):
    def test_vessel_count_and_scope(self):
        rows=load("historical-vessels.json")["records"]
        self.assertEqual(len(rows),11)
        self.assertEqual(len({r["id"] for r in rows}),11)
        for r in rows:
            self.assertTrue(1821<=r["built"]<=r["logbook_start_year"]<=r["logbook_end_year"]<=1974)
            self.assertEqual(r["source"],"https://sealitproject.eu/ship-voyages")
            self.assertEqual(set(r),{"id","name","type","built","building_place","registry","logbook_start_year","logbook_end_year","grt","nrt","archive","source"})
    def test_vessel_tonnage(self):
        rows=load("historical-vessels.json")["records"]
        self.assertEqual(sum(r["grt"] is not None for r in rows),5)
        for r in rows:
            if r["grt"] is None:self.assertIsNone(r["nrt"])
            else:self.assertTrue(0<r["nrt"]<=r["grt"])
    def test_crete_registers(self):
        rows=load("crete-trade-registers.json")["records"]
        self.assertEqual(len(rows),7)
        self.assertEqual(sum(r["registers"] for r in rows),47)
        self.assertEqual(len({r["id"] for r in rows}),7)
        for r in rows:
            self.assertTrue(all(1821<=a<=b<=1974 for a,b in r["periods"]))
        self.assertEqual(next(r for r in rows if r["id"]=="transit")["periods"],[[1834,1844],[1857,1897]])
    def test_chambers_dates(self):
        d=load("chambers-industry-history.json")
        self.assertEqual(len(d["records"]),14)
        self.assertEqual(len({r["id"] for r in d["records"]}),14)
        for r in d["records"]:
            self.assertTrue(1821<=r["year"]<=1974)
            self.assertIn(r["source"],d["sources"])
        events={r["id"]:r["year"] for r in d["records"]}
        self.assertLess(events["athens-cci"],events["athens-operations"])
        self.assertLess(events["tcci-operation"],events["tcci-decree"])
    def test_institutional_relationship_semantics(self):
        d=load("chambers-industry-history.json")
        self.assertEqual(len(d["relations"]),4)
        for r in d["relations"]:
            self.assertIn(r["source"],d["sources"])
            self.assertIn(r["predicate"],{"reported_hosted_by","renamed_to"})
            self.assertNotEqual(r["subject"],r["object"])
            if r["predicate"]=="reported_hosted_by":self.assertTrue(1821<=r["start"]<=r["end"]<=1974)
            else:self.assertEqual(r["year"],1946)
if __name__=="__main__":unittest.main()
