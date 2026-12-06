import unittest, copy
from eie_bulk200_sync import sync
class SyncTests(unittest.TestCase):
    def fixture(self):
        u="https://example.test/a"
        c={"entries":[{"url":u,"title":"A","review_status":"not_reviewed","graph_source_key":None}]}
        b={"entries":{}}
        g={"sources":{},"nodes":[],"claims":[]}
        s={"records":{u:{"url":u,"title":"A","status":"retrieved_unreviewed","sha256":"a"*64,"candidates":[{"status":"needs_review","evidence_sha256":"b"*64}]}},"batch":[u]}
        return c,b,g,s,u
    def test_idempotent_no_promotion(self):
        c,b,g,s,u=self.fixture()
        original=copy.deepcopy(g)
        self.assertEqual(sync(c,b,g,s,1)["new_retrieved_unreviewed"],1)
        self.assertEqual(c["entries"][0]["review_status"],"retrieved_unreviewed")
        self.assertEqual(g,original)
        self.assertEqual(sync(c,b,g,s,1)["new_retrieved_unreviewed"],0)
        self.assertEqual(len(s["completed_batches"]),1)
    def test_failure_archived_but_not_certified(self):
        c,b,g,s,u=self.fixture()
        s["records"][u]={"status":"http_error","code":404}
        sync(c,b,g,s,1)
        self.assertEqual(s["deferred_failures"],[u])
        self.assertEqual(c["entries"][0]["review_status"],"not_reviewed")
    def test_access_blocker_retains_batch(self):
        c,b,g,s,u=self.fixture()
        s["blocker"]={"stage":"robots_denied"}
        sync(c,b,g,s,1)
        self.assertEqual(s["batch"],[u])
    def test_title_mismatch_rejected(self):
        c,b,g,s,u=self.fixture()
        s["records"][u]["title"]="B"
        with self.assertRaises(ValueError): sync(c,b,g,s,1)
    def test_reviewed_not_downgraded(self):
        c,b,g,s,u=self.fixture()
        c["entries"][0]["review_status"]="reviewed_public_facts"
        sync(c,b,g,s,1)
        self.assertEqual(c["entries"][0]["review_status"],"reviewed_public_facts")
if __name__=="__main__": unittest.main()
