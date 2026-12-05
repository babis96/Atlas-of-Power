"""Check the new institutional files. Structural QA, not source fact verification."""
import json,unittest
from pathlib import Path
def load(name):return json.loads(Path("docs",name).read_text(encoding="utf-8"))
class TB139Tests(unittest.TestCase):
    def test_finance_orgs(self):
        d=load("historical-finance-maritime-links.json")
        ids={r["id"] for r in d["organizations"]}
        self.assertEqual(len(ids),len(d["organizations"]))
        self.assertEqual(len(d["events"]),9)
        self.assertEqual(len({r["id"] for r in d["events"]}),9)
        for r in d["events"]:
            self.assertIn(r["organization"],ids)
            self.assertTrue(1821<=r["year"]<=1974)
            self.assertTrue(r["source_refs"])
            self.assertTrue(all(x in d["sources"] for x in r["source_refs"]))
    def test_finance_links(self):
        d=load("historical-finance-maritime-links.json")
        ids={r["id"] for r in d["organizations"]}
        self.assertEqual(len(d["relations"]),7)
        for r in d["relations"]:
            self.assertIn(r["subject"],ids);self.assertIn(r["object"],ids)
            self.assertNotEqual(r["subject"],r["object"])
            self.assertTrue(r["source_refs"])
            self.assertTrue(all(x in d["sources"] for x in r["source_refs"]))
            if r["year"] is not None:self.assertTrue(1821<=r["year"]<=1974)
    def test_distinct_banks(self):
        d=load("bank-athens-identity-history.json")
        ids={r["id"]:r for r in d["organizations"]}
        self.assertEqual(ids["bank-athens-1893"]["established"],1893)
        self.assertEqual(ids["bank-athens-1924"]["established"],1924)
        self.assertEqual(len(d["names"]),5)
        self.assertEqual(d["non_equivalence"][0]["right"],"bank-athens-1924")
        self.assertEqual(d["non_equivalence"][0]["left"],"bank-athens-1893")
        self.assertEqual(len(d["relations"]),4)
        self.assertTrue(all(r["subject"] in ids and r["object"] in ids and r["source"] in d["sources"] for r in d["relations"]))
    def test_power_semantics(self):
        d=load("electricity-consolidation-history.json")
        self.assertEqual(len(d["records"]),6)
        self.assertEqual(len(d["measurements"]),6)
        self.assertEqual(len(d["relations"]),2)
        m={r["id"]:r for r in d["measurements"]}
        self.assertEqual(m["agra-capacity"]["year"],1954)
        self.assertEqual(m["louros-capacity"]["year"],1954)
        self.assertEqual(m["liptol-target-share"]["value"],90)
        self.assertEqual(m["ppc-bond-principal"]["unit"],"GRD_nominal")
        self.assertEqual(m["ppc-bond-rate"]["value"],8)
        self.assertEqual({r["predicate"] for r in d["relations"]},{"decided_to_acquire_share_of","signed_acquisition_agreement_with"})
    def test_ontology_receipt(self):
        d=load("sealit-ontology-receipt.json")
        self.assertEqual(d["results"]["ontology_classes"],46)
        self.assertEqual(d["verification"]["run_id"],47465461354)
        for r in d["results"]["files"].values():
            self.assertEqual(r["files"],71)
            self.assertEqual(r["ship_class_or_subclass_distinct_uris"],0)
        self.assertIn("mapping unresolved",d["note"])
if __name__=="__main__":unittest.main()
