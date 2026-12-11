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

    def test_tb111_real_candidate_merge(self):
        candidate = json.loads(pathlib.Path("docs/atlas-05/tb111-research-intake-candidate.json").read_text())
        self.assertEqual(len(validate(candidate)["entries"]), 19)
        before = copy.deepcopy(self.doc)
        expected = {r["id"]: r for r in before["entries"]}
        for entry in candidate["entries"]:
            if entry["id"] in expected:
                self.assertEqual(expected[entry["id"]], entry)
            expected[entry["id"]] = entry
        result = merge(self.doc, candidate)
        self.assertEqual({r["id"]: r for r in result["entries"]}, expected)
        self.assertEqual(len(result["entries"]), len(expected))
        self.assertEqual(self.doc, before)
        self.assertEqual(merge(result, candidate), result)

    def test_tb111_candidate_evidence_blobs(self):
        import hashlib
        candidate = json.loads(pathlib.Path("docs/atlas-05/tb111-research-intake-candidate.json").read_text())
        evidence = [r["evidence"] for r in candidate["entries"]
                    if r.get("evidence", {}).get("path") and r["evidence"].get("blob")]
        self.assertEqual(len(evidence), 9)
        for item in evidence:
            with self.subTest(path=item["path"]):
                payload = pathlib.Path(item["path"]).read_bytes()
                blob = hashlib.sha1(("blob %d" % len(payload)).encode("ascii") + b"\0" + payload).hexdigest()
                self.assertEqual(blob, item["blob"])
