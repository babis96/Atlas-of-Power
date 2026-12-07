import copy, json, pathlib, unittest
from tools.atlas_research_intake import validate, merge
class IntakeQA(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads(pathlib.Path("docs/atlas-02/research-intake.json").read_text())
    def test_validate(self):
        ids={x["id"] for x in validate(self.doc)["entries"]}
        self.assertTrue({"seemhn","nbg-archive","greek-fiscal-state","wdi-capital","wdi-manufacturing","wdi-credit"} <= ids)
    def test_idempotent(self):
        self.assertEqual(merge(self.doc,self.doc),self.doc)
    def test_append_candidate(self):
        entry=copy.deepcopy(self.doc["entries"][0]);entry["id"]="qa-only-candidate";entry["status"]="candidate"
        other={"schema":1,"entries":[entry]}
        before=copy.deepcopy(self.doc)
        result=merge(self.doc,other)
        self.assertEqual(len(result["entries"]),len(before["entries"])+1)
        self.assertEqual(self.doc,before)
        self.assertEqual(merge(result,other),result)
    def test_conflict(self):
        other=copy.deepcopy(self.doc);other["entries"][0]["rights"]="unknown"
        with self.assertRaises(ValueError): merge(self.doc,other)
    def test_evidence(self):
        other=copy.deepcopy(self.doc);other["entries"][0]["status"]="verified"
        with self.assertRaises(ValueError): validate(other)
    def test_duplicate(self):
        other=copy.deepcopy(self.doc);other["entries"].append(other["entries"][0])
        with self.assertRaises(ValueError): validate(other)
