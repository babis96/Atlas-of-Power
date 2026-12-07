import copy, json, pathlib, unittest
from tools.atlas_research_intake import validate, merge
class IntakeQA(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads(pathlib.Path("docs/atlas-02/research-intake.json").read_text())
    def test_validate(self):
        self.assertEqual(len(validate(self.doc)["entries"]),6)
    def test_idempotent(self):
        self.assertEqual(merge(self.doc,self.doc),self.doc)
    def test_conflict(self):
        other=copy.deepcopy(self.doc);other["entries"][0]["rights"]="unknown"
        with self.assertRaises(ValueError): merge(self.doc,other)
    def test_evidence(self):
        other=copy.deepcopy(self.doc);other["entries"][0]["status"]="verified"
        with self.assertRaises(ValueError): validate(other)
    def test_duplicate(self):
        other=copy.deepcopy(self.doc);other["entries"].append(other["entries"][0])
        with self.assertRaises(ValueError): validate(other)
