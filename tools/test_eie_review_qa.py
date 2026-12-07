import copy
import unittest
from eie_review_qa import audit

class RecoveryReceiptTests(unittest.TestCase):
    def setUp(self):
        self.u="https://example.test/a"
        self.receipt={"checkpoint":"docs/eie-recovery-20261207.json","sha256":"a"*64,"run_id":42,"retrieval_url":self.u}
        self.c={"entries":[{"url":self.u,"title":"A","review_status":"retrieved_unreviewed","recovery_receipt":copy.deepcopy(self.receipt)}]}
        self.b={"entries":{self.u:{"title":"A","status":"retrieved_unreviewed","recovery_receipt":copy.deepcopy(self.receipt),"sha256":"a"*64,"retrieval_run":42}}}
        self.g={"nodes":[],"sources":{},"claims":[]}
        self.r={"records":{self.u:{"url":self.u,"title":"A","status":"retrieved_unreviewed","sha256":"a"*64,"retrieval_url":self.u}}}
    def check(self): return audit(self.c,self.b,self.g,self.r)["errors"]
    def test_valid(self): self.assertEqual(self.check(),[])
    def test_registry_receipt_missing(self):
        self.b["entries"][self.u].pop("recovery_receipt")
        self.assertTrue(self.check())
    def test_checkpoint_hash_mismatch(self):
        self.r["records"][self.u]["sha256"]="b"*64
        self.assertTrue(self.check())
    def test_checkpoint_absent(self):
        self.r={"records":{}}
        self.assertTrue(self.check())
    def test_registry_run_mismatch(self):
        self.b["entries"][self.u]["retrieval_run"]=43
        self.assertTrue(self.check())
    def test_no_retrieval_certification_from_failure(self):
        self.r["records"][self.u]["status"]="error"
        self.assertTrue(self.check())

if __name__=="__main__": unittest.main()
