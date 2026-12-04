import sqlite3, unittest
from wikidata_import import setup, resolve, ingest_page
from wikidata_claims import ingest_claim
from popolo_import import ingest
class ExpansionTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        setup(self.db)
    def tearDown(self): self.db.close()
    def test_existing_identity(self):
        self.db.execute("INSERT INTO people VALUES ('bioguide:A000001','Original','Q123')")
        self.assertEqual(resolve(self.db,"Q123","Alternate","person"),"bioguide:A000001")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM people").fetchone()[0],1)
    def test_no_name_merge(self):
        self.assertNotEqual(resolve(self.db,"Q123","Same","person"),resolve(self.db,"Q124","Same","person"))
    def test_page(self):
        row={"item":{"value":"http://www.wikidata.org/entity/Q123"},"label":{"value":"Fixture"}}
        self.assertEqual(ingest_page(self.db,"businesspeople",[row]),1)
        self.assertEqual(self.db.execute("SELECT cursor FROM wd_progress").fetchone()[0],"Q123")
        with self.assertRaises(ValueError): ingest_page(self.db,"businesspeople",[row])
    def test_reference_required(self):
        with self.assertRaises(ValueError): ingest_claim(self.db,"Q123","A","Q124","B","P108","bad","")
    def test_claim_replay(self):
        args=("Q123","A","Q124","B","P108","http://www.wikidata.org/entity/statement/Q123-test","https://example.org/reference")
        ingest_claim(self.db,*args); ingest_claim(self.db,*args)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM relationship_claims").fetchone()[0],1)
    def test_license_gate(self):
        with self.assertRaises(ValueError): ingest(self.db,{},"x","GR","unknown","")
    def test_popolo_replay(self):
        doc={"persons":[{"id":"a","name":"Fixture","identifiers":[{"scheme":"wikidata","identifier":"Q123"}]}],"memberships":[{"person_id":"a","legislative_period_id":"term/1"}]}
        for _ in range(2): ingest(self.db,doc,"fixture","GR","CC0","https://example.org/license")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM people").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM terms").fetchone()[0],1)
    def test_greek_provenance(self):
        from atlas_metrics import metrics
        row={"item":{"value":"http://www.wikidata.org/entity/Q123"},"label":{"value":"Fixture"}}
        ingest_page(self.db,"gr_politicians",[row])
        ingest_page(self.db,"gr_businesspeople",[row])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM wd_entity_groups").fetchone()[0],2)
        self.assertEqual(metrics(self.db)["greek_tracked_qids"],1)
        self.assertEqual(metrics(self.db)["distinct_identity_keys"],1)
    def test_page_rollback(self):
        row={"item":{"value":"http://www.wikidata.org/entity/Q123"},"label":{"value":"Fixture"}}
        with self.assertRaises(ValueError): ingest_page(self.db,"gr_politicians",[row,row])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM wd_entity_groups").fetchone()[0],0)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM wd_progress").fetchone()[0],0)
    def test_retry_delay(self):
        from wikidata_import import retry_delay
        self.assertEqual(retry_delay("60",0),60)
        self.assertEqual(retry_delay(None,0),15)
        self.assertEqual(retry_delay(None,2),60)
    def test_rate_limit(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        from wikidata_import import query, RateLimited
        error=HTTPError("https://query.wikidata.org/sparql",429,"limited",{"Retry-After":"300"},None)
        with patch("wikidata_import.time.sleep"), patch("wikidata_import.urllib.request.urlopen",side_effect=error) as request:
            with self.assertRaises(RateLimited): query("SELECT * WHERE {}")
            self.assertEqual(request.call_count,1)
    def test_ownership_progress(self):
        from unittest.mock import patch
        from wikidata_claims import collect_ownership_next
        row={"item":{"value":"http://www.wikidata.org/entity/Q123"},"label":{"value":"Fixture"}}
        ingest_page(self.db,"gr_companies",[row])
        with patch("wikidata_claims.collect_ownership") as collect:
            self.assertEqual(collect_ownership_next(self.db),1)
            self.assertEqual(collect_ownership_next(self.db),0)
            collect.assert_called_once_with(self.db,["Q123"])
    def test_ownership_throttle(self):
        from unittest.mock import patch
        from wikidata_claims import collect_ownership_next
        from wikidata_import import RateLimited
        row={"item":{"value":"http://www.wikidata.org/entity/Q123"},"label":{"value":"Fixture"}}
        ingest_page(self.db,"gr_companies",[row])
        with patch("wikidata_claims.collect_ownership",side_effect=RateLimited("fixture")):
            with self.assertRaises(RateLimited): collect_ownership_next(self.db)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM ownership_done_v2").fetchone()[0],0)
    def test_dated_office_replay(self):
        from greek_offices import init, ingest
        from atlas_metrics import metrics
        init(self.db)
        row={k:{"value":v} for k,v in {"person":"http://www.wikidata.org/entity/Q123","office":"http://www.wikidata.org/entity/Q4377230","cabinet":"http://www.wikidata.org/entity/Q456","statement":"http://www.wikidata.org/entity/statement/Q123-fixture","start":"1900-01-01","end":"1901-01-01"}.items()}
        ingest(self.db,row)
        ingest(self.db,row)
        self.assertEqual(metrics(self.db)["political_offices"],1)
        self.assertEqual(metrics(self.db)["cabinet_memberships"],1)
        self.assertEqual(self.db.execute("SELECT starts,ends FROM political_offices").fetchone(),("1900-01-01","1901-01-01"))
    def test_reversed_office_dates(self):
        from greek_offices import init, ingest
        init(self.db)
        row={k:{"value":v} for k,v in {"person":"http://www.wikidata.org/entity/Q123","office":"http://www.wikidata.org/entity/Q4377230","statement":"http://www.wikidata.org/entity/statement/Q123-fixture","start":"1901-01-01","end":"1900-01-01"}.items()}
        with self.assertRaises(ValueError): ingest(self.db,row)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM political_offices").fetchone()[0],0)
    def test_gateway_errors(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        from wikidata_import import query, RateLimited
        for code in (502,503,504):
            with self.subTest(code=code):
                error=HTTPError("https://query.wikidata.org/sparql",code,"temporary",{},None)
                with patch("wikidata_import.time.sleep"), patch("wikidata_import.urllib.request.urlopen",side_effect=error) as request:
                    with self.assertRaises(RateLimited): query("SELECT * WHERE {}")
                    self.assertEqual(request.call_count,3)
    def test_completed_group_and_refresh(self):
        from unittest.mock import patch
        from wikidata_import import collect, refresh_completed
        row={"item":{"value":"http://www.wikidata.org/entity/Q123"},"label":{"value":"Fixture"}}
        with patch("wikidata_import.query",side_effect=[[row],[]]) as query, patch("wikidata_import.time.sleep"):
            collect(self.db,"gr_politicians",pages=2)
            collect(self.db,"gr_politicians",pages=2)
            self.assertEqual(query.call_count,2)
        self.assertEqual(refresh_completed(self.db,"global"),0)
        self.assertEqual(refresh_completed(self.db,"greece"),1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM people").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM wd_progress").fetchone()[0],0)
    def test_bibliographic_reference(self):
        from unittest.mock import patch
        from wikidata_claims import collect_claims
        row={k:{"value":v} for k,v in {"person":"http://www.wikidata.org/entity/Q123","other":"http://www.wikidata.org/entity/Q456","personLabel":"Fixture A","otherLabel":"Fixture B","statement":"http://www.wikidata.org/entity/statement/Q123-test","reference":"https://www.wikidata.org/wiki/Q789"}.items()}
        with patch("wikidata_claims.query",side_effect=[[row]]+[[]]*6) as request:
            collect_claims(self.db,["Q123"])
            self.assertIn("pr:P248",request.call_args_list[0].args[0])
            self.assertIn("pr:P854",request.call_args_list[0].args[0])
        self.assertEqual(self.db.execute("SELECT evidence_url FROM relationship_claims").fetchone()[0],"https://www.wikidata.org/wiki/Q789")
    def test_adaptive_request_size(self):
        from unittest.mock import Mock
        from urllib.error import HTTPError
        from wikidata_claims import bounded_batch
        collector=Mock(side_effect=[HTTPError("https://example.org",414,"oversized",{},None),None])
        self.assertEqual(bounded_batch(self.db,["Q1","Q2"],collector),["Q1"])
    def test_adaptive_respects_cooldown(self):
        from unittest.mock import Mock
        from wikidata_claims import bounded_batch
        from wikidata_import import RateLimited
        collector=Mock(side_effect=RateLimited("cooldown"))
        with self.assertRaises(RateLimited): bounded_batch(self.db,["Q1","Q2"],collector)
        self.assertEqual(collector.call_count,1)
    def test_office_priority_and_resume(self):
        from unittest.mock import patch
        from greek_offices import collect_next
        for group,q in (("gr_politicians","Q123"),("gr_businesspeople","Q124")):
            ingest_page(self.db,group,[{"item":{"value":"http://www.wikidata.org/entity/"+q},"label":{"value":"Fixture"}}])
        with patch("greek_offices.query",return_value=[]) as query:
            self.assertEqual(collect_next(self.db),1)
            self.assertEqual(collect_next(self.db),0)
            self.assertIn("wd:Q123",query.call_args.args[0])
            self.assertNotIn("wd:Q124",query.call_args.args[0])
    def test_office_checkpoint_schema(self):
        from greek_offices import init
        init(self.db)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM office_done_v3").fetchone()[0],0)
    def test_collection_metrics_empty(self):
        from atlas_metrics import metrics
        result=metrics(self.db)
        self.assertEqual(result["connected_entity_ids"],0)
        self.assertEqual(result["collection_checkpoints"]["office_done_v3"],0)
    def test_collection_metrics_duplicate_evidence(self):
        from atlas_metrics import metrics
        for ref in ("https://example.org/a","https://example.org/b"):
            ingest_claim(self.db,"Q123","A","Q124","B","P108","http://www.wikidata.org/entity/statement/Q123-test",ref)
        result=metrics(self.db)
        self.assertEqual(result["connected_entity_ids"],2)
        self.assertEqual(result["distinct_edges"],1)
        self.assertEqual(result["claims"],2)
    def test_bad_office_does_not_abort_batch(self):
        from unittest.mock import patch
        from greek_offices import collect_next
        ingest_page(self.db,"gr_politicians",[{"item":{"value":"http://www.wikidata.org/entity/Q123"},"label":{"value":"Fixture"}}])
        bad={k:{"value":v} for k,v in {"person":"http://www.wikidata.org/entity/Q123","office":"http://www.wikidata.org/entity/Q4377230","statement":"http://www.wikidata.org/entity/statement/Q123-bad","start":"1901-01-01","end":"1900-01-01"}.items()}
        good={**bad,"statement":{"value":"http://www.wikidata.org/entity/statement/Q123-good"},"end":{"value":"1902-01-01"}}
        with patch("greek_offices.query",return_value=[bad,good]):
            self.assertEqual(collect_next(self.db),1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM office_quarantine").fetchone()[0],1)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM political_offices").fetchone()[0],1)
if __name__=="__main__": unittest.main()
