import copy, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import eie_bulk200 as m
from eie_review_qa import audit

class RecoveryTests(unittest.TestCase):
    def fixture(self):
        u="https://"+m.HOST+"/old/"
        a="https://"+m.HOST+"/new/"
        e={"url":u,"title":"Δοκιμή","review_status":"not_reviewed"}
        row={"catalogue_url":u,"title":e["title"],"original_status":"http_error","original_http_code":404,"verification":"manual_web_read_full_biography","verified_alternative_url":a}
        return u,a,e,{"entries":[row],"remaining_content_errors":[]}

    def test_exact_manifest_mapping(self):
        u,a,e,manifest=self.fixture()
        self.assertEqual(m.recovery_targets(manifest,[e]),{u:a})
        e["review_status"]="retrieved_unreviewed"
        self.assertEqual(m.recovery_targets(manifest,[e]),{})

    def test_reject_external_and_mismatch(self):
        u,a,e,manifest=self.fixture()
        manifest["entries"][0]["verified_alternative_url"]="https://example.org/new/"
        with self.assertRaises(ValueError): m.recovery_targets(manifest,[e])
        manifest["entries"][0]["verified_alternative_url"]=a
        e["title"]="Other"
        with self.assertRaises(ValueError): m.recovery_targets(manifest,[e])

    def test_independent_checkpoint_and_resume(self):
        u,a,e,manifest=self.fixture()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); cat=root/"catalogue.json"; man=root/"manifest.json"; cp=root/"eie-recovery-test.json"
            cat.write_text(json.dumps({"entries":[e]})); man.write_text(json.dumps(manifest))
            args=["collector","--catalogue",str(cat),"--recovery-manifest",str(man),"--checkpoint",str(cp),"--terms-reviewed"]
            html="<main><h1>Δοκιμή</h1><p>Δοκιμή εξελέγη βουλευτής το 1952. "+"Ιστορική πληροφορία. "*12+"</p><p>Βιβλιογραφία</p></main>"
            robots="User-agent: *\nAllow: /\n"
            with patch("sys.argv",args),patch.object(m,"fetch",side_effect=[robots,html]) as f,patch.object(m.time,"sleep"):
                self.assertIsNone(m.main())
                self.assertEqual(f.call_args_list[-1].args,(a,))
            record=json.loads(cp.read_text())["records"][u]
            self.assertEqual(record["retrieval_url"],a)
            self.assertEqual(record["sha256"],m.hashlib.sha256(html.encode()).hexdigest())
            with patch("sys.argv",args),patch.object(m,"fetch",return_value=robots) as f,patch.object(m.time,"sleep"):
                self.assertIsNone(m.main())
                self.assertEqual(f.call_count,1)
            args[args.index(str(cp))]=str(root/"eie-bulk200-checkpoint.json")
            with patch("sys.argv",args),self.assertRaises(SystemExit):
                m.main()

    def test_proimakis_specific_verified_author_boundary(self):
        title="Πρωϊμάκης Εμμανουήλ"
        body="<p>1905-</p><p>Εξελέγη βουλευτής το 1956. "+"Ιστορική πληροφορία. "*12+"</p>"
        html="<main><h1>"+title+"</h1>"+body+"<h4>About author</h4><p>Βουλευτής 1999</p></main>"
        result=m.extract(html,title)
        self.assertTrue(any("1956" in q["years"] for q in result))
        self.assertFalse(any("1999" in q["years"] for q in result))
        with self.assertRaises(ValueError):
            m.extract(html.replace("About author","Other"),title)
        with self.assertRaises(ValueError):
            m.extract(html.replace(title,"Άλλο Πρόσωπο"),"Άλλο Πρόσωπο")
        with self.assertRaises(ValueError):
            m.extract(html.replace("<h4>About author</h4>","<h4>About author</h4><h4>About author</h4>"),title)

    def test_actual_manifest_plan(self):
        c=json.loads(Path("docs/eie-catalogue.json").read_text())
        s=json.loads(Path("docs/eie-bulk200-checkpoint.json").read_text())
        manifest=json.loads(Path("docs/eie-retrieval-exceptions-review-20261207.json").read_text())
        recovery_path=Path("docs/eie-recovery-20261207.json")
        recovered=json.loads(recovery_path.read_text())["records"] if recovery_path.exists() else {}
        targets=m.recovery_targets(manifest,c["entries"],recovered)
        self.assertEqual(len(targets),4)
        self.assertTrue(all(s["records"][u]["status"] in ("error","http_error") for u in targets))

class ReviewQATests(unittest.TestCase):
    def test_bidirectional_and_count(self):
        p={"source_key":"s","claims_added":1,"date":"2026-12-07"}
        e={"url":"u","title":"A","review_status":"retrieved_unreviewed","catalogue_graph_node_id":"n","partial_public_fact_review":p}
        c={"entries":[e]}
        b={"entries":{"u":{"title":"A","status":"retrieved_unreviewed","partial_public_fact_review":copy.deepcopy(p)}}}
        g={"nodes":[{"id":"n"}],"sources":{"s":{}},"claims":[{"subject":"n","source":"s","status":"documented"}]}
        self.assertEqual(audit(c,b,g)["errors"],[])
        b["entries"]["u"].pop("partial_public_fact_review")
        self.assertTrue(audit(c,b,g)["errors"])
        b["entries"]["u"]["partial_public_fact_review"]=p
        e.pop("partial_public_fact_review")
        self.assertTrue(audit(c,b,g)["errors"])
        e["partial_public_fact_review"]=p
        g["claims"]=[]
        self.assertTrue(audit(c,b,g)["errors"])

if __name__=="__main__": unittest.main()
