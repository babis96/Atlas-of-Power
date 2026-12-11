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

    def test_tb114_actual_validator_cli(self):
        import subprocess, sys, tempfile
        registry = pathlib.Path("docs/atlas-02/research-intake.json")
        candidate = pathlib.Path("docs/atlas-05/tb114-fiscal-intake-candidate.json")
        doc = validate(json.loads(candidate.read_text()))
        self.assertEqual(len(doc["entries"]), 7)
        expected = merge(self.doc, doc)
        self.assertEqual(len(expected["entries"]), 286)
        self.assertEqual(merge(expected, doc), expected)
        self.assertEqual(expected["entries"][:279], self.doc["entries"][:279])
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "merged.json"
            proc = subprocess.run(
                [sys.executable, "tools/atlas_research_intake.py",
                 "--registry", str(registry), "--input", str(candidate),
                 "--out", str(out)], check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(proc.stdout), {"valid": True, "entries": 286})
            self.assertEqual(json.loads(out.read_text()), expected)
            self.assertEqual(json.loads(registry.read_text()), self.doc)
            print("TB115_TB114_VALIDATOR_MERGE_286_PASS")

    def test_tb114_fiscal_evidence_integrity(self):
        import hashlib
        candidate = validate(json.loads(pathlib.Path(
            "docs/atlas-05/tb114-fiscal-intake-candidate.json").read_text()))
        total = 0
        all_keys = set()
        for item in candidate["qa"]["checks"]:
            with self.subTest(path=item["path"]):
                payload = pathlib.Path(item["path"]).read_bytes()
                audit = pathlib.Path(item["audit_path"]).read_bytes()
                def git_blob(data):
                    return hashlib.sha1(("blob %d" % len(data)).encode("ascii") + b"\0" + data).hexdigest()
                self.assertEqual(git_blob(payload), item["blob"])
                self.assertEqual(git_blob(audit), item["audit_blob"])
                source = json.loads(payload)
                audit_doc = json.loads(audit)
                self.assertEqual(audit_doc.get("source_blob", item["blob"]), item["blob"])
                n = 0
                for series in source["series"]:
                    for obs in series["observations"]:
                        key = (series["indicator"], str(obs.get("period", obs.get("year"))))
                        self.assertNotIn(key, all_keys)
                        all_keys.add(key)
                        self.assertEqual(float(str(obs["raw"]).replace(",", "")), obs["value"])
                        n += 1
                self.assertEqual(n, item["rows"])
                self.assertEqual(item["audit_reported_matches"], n)
                self.assertEqual(item["audit_mismatches"], 0)
                total += n
        self.assertEqual(total, 339)
        print("TB115_FISCAL_339_BLOB_AND_RAW_PASS")


    def test_tb116_maddison_staged_integrity(self):
        import hashlib
        import re
        from decimal import Decimal
        path = pathlib.Path("docs/atlas-05/tb115-maddison-grc-source.json")
        payload = path.read_bytes()
        blob = hashlib.sha1(("blob %d" % len(payload)).encode("ascii") + b"\0" + payload).hexdigest()
        self.assertEqual(blob, "b327cd012ca79ffec276752c944e02f58581a715")
        doc = json.loads(payload)
        self.assertEqual(doc["country"], "GRC")
        self.assertEqual(doc["source"]["doi"], "https://doi.org/10.34894/INZBF2")
        self.assertEqual(doc["rights"]["license"], "CC BY 4.0")
        self.assertTrue(doc["rights"]["attribution"])
        self.assertEqual({r["cell"] for r in doc["rights"]["greek_source_sheet"]}, {"C82", "C83"})
        rows = doc["rows"]
        years = [r["year"] for r in rows]
        self.assertEqual(len(years), 208)
        self.assertEqual(years, sorted(set(years)))
        self.assertEqual((years[0], years[-1]), (1, 2022))
        keys = set()
        counts = {"gdp_per_capita_raw": 0, "population_thousands_raw": 0}
        modern = dict.fromkeys(counts, 0)
        for row in rows:
            self.assertIsInstance(row["year"], int)
            self.assertRegex(row["year_cell"], r"^D[1-9][0-9]*$")
            suffix = row["year_cell"][1:]
            for key, column, cell_key in (
                ("gdp_per_capita_raw", "E", "gdp_per_capita_cell"),
                ("population_thousands_raw", "F", "population_cell"),
            ):
                self.assertEqual(row[cell_key], column + suffix)
                raw = row[key]
                if raw is None:
                    continue
                self.assertIsInstance(raw, str)
                value = Decimal(raw)
                self.assertTrue(value.is_finite() and value > 0)
                identity = (row["year"], key)
                self.assertNotIn(identity, keys)
                keys.add(identity)
                counts[key] += 1
                modern[key] += int(row["year"] >= 1821)
        self.assertEqual(counts, {"gdp_per_capita_raw": 191, "population_thousands_raw": 208})
        self.assertEqual(modern, {"gdp_per_capita_raw": 190, "population_thousands_raw": 202})
        self.assertEqual(len(keys), 399)
        self.assertEqual(sum(r["year"] >= 1821 for r in rows), 202)
        self.assertEqual(doc["qa"]["production_rows_published"], 0)
        self.assertEqual(doc["qa"]["comparison_differences_after_documented_rounding"], 0)
        self.assertEqual(doc["status"], "retrieved_verified_source_values_staged_not_indexed")
        print("TB116_MADDISON_399_STAGED_RAW_AND_COORDINATES_PASS")


    def test_tb118_temporal_evidence_pilot(self):
        from tools.atlas_06_temporal_evidence import query, evidence_window, bounds
        from datetime import date
        doc = json.loads(pathlib.Path("docs/military-political-1941-1974.json").read_text())
        self.assertEqual(len(doc["nodes"]), 2495)
        self.assertEqual(len(doc["claims"]), 5068)
        self.assertEqual(len(doc["sources"]), 442)
        out = query(doc, "bog2006:bank", 1967, 1967)
        subjects = {r["subject"] for r in out["claims"] if r["predicate"] == "director_of"}
        self.assertTrue({"bog2006:zolotas", "bog2006:galanis"} <= subjects)
        for r in out["claims"]:
            original = doc["claims"][r["claim_index"]]
            self.assertEqual(r["status"], "documented")
            self.assertEqual(r["source_url"], doc["sources"][original["source"]]["url"])
            self.assertEqual(r["subject"], original["subject"])
            self.assertEqual(r["object"], original["object"])
        self.assertEqual(bounds("1944-02"), (date(1944, 2, 1), date(1944, 2, 29)))
        self.assertIsNone(bounds("1944-02-30"))
        self.assertIsNone(bounds("circa 1944"))
        self.assertEqual(evidence_window({"start":"1944","end":None})[0], "start_date_only")
        self.assertEqual(evidence_window({"start":"1944","end":"invalid"})[0], "unresolved_date")
        self.assertEqual(evidence_window({"start":"1945","end":"1944"})[0], "unresolved_date")
        self.assertEqual(evidence_window({"event_date":"1944-10-12","start":"1944","end":None})[0], "dated_event")
        sample = {"nodes":[{"id":"a","label":"A"},{"id":"b","label":"B"}],
                  "sources":{"s":{"url":"https://example.org","rights":"test"}},
                  "claims":[{"subject":"a","object":"b","predicate":"listed_member","start":"1944","end":None,"source":"s","status":"reported"}]}
        self.assertEqual(query(sample, "a", 1945, 1945, True)["claims"], [])
        self.assertEqual(query(sample, "a", 1944, 1944)["claims"], [])
        self.assertEqual(len(query(sample, "a", 1944, 1944, True)["claims"]), 1)
        with self.assertRaises(ValueError):
            query(doc, "bog2006:bank", 1974, 1941)
        with self.assertRaises(ValueError):
            query(doc, "unverified-name", 1941, 1974)
        print("TB118_TEMPORAL_EVIDENCE_PILOT_PASS")
