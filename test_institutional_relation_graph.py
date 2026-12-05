import json,unittest
from pathlib import Path
from build_institutional_relation_graph import build,SOURCES
class GraphTests(unittest.TestCase):
    def setUp(self):self.d=build()
    def test_graph(self):
        d=self.d
        self.assertEqual(len(d["edges"]),19)
        ids={n["id"] for n in d["nodes"]}
        self.assertEqual(len(ids),len(d["nodes"]))
        for r in d["edges"]:
            self.assertIn(r["subject"],ids);self.assertIn(r["object"],ids)
            self.assertNotEqual(r["subject"],r["object"])
            self.assertTrue(all(u.startswith("https://") for u in r["sources"]))
    def test_non_equivalence(self):
        r=self.d["non_equivalence"][0]
        self.assertNotEqual(r["left"],r["right"])
        self.assertTrue(r["left"].endswith("bank-athens-1893"))
        self.assertTrue(r["right"].endswith("bank-athens-1924"))
    def test_source_rows(self):
        for r in self.d["edges"]:
            data=json.loads(Path("docs",r["dataset"]).read_text(encoding="utf-8"))
            original=data["relations"][int(r["json_pointer"].split("/")[-1])]
            self.assertEqual(r["predicate"],original["predicate"])
            self.assertEqual(r["year"],original.get("year"))
    def test_no_cross_dataset_merge(self):
        for r in self.d["edges"]:
            self.assertEqual(r["subject"].split(":")[0],r["object"].split(":")[0])
    def test_share_not_ownership(self):
        r=next(r for r in self.d["edges"] if r["share_percent"]==90)
        self.assertEqual(r["predicate"],"decided_to_acquire_share_of")
    def test_published_export_matches_source(self):
        published=json.loads(Path("docs/institutional-relation-graph.json").read_text(encoding="utf-8"))
        self.assertEqual(published,self.d)
