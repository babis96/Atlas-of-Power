import unittest
from model_router import rebuild_stats
from event_ledger import append_event
from checkpoint_merge import merge

class LedgerStatsTests(unittest.TestCase):
    def test_rebuild_and_merge(self):
        a={"events":[]}; b={"events":[]}
        e={"model":"m","status":"candidate-pass","at":"1"}
        append_event(a,e); append_event(b,e)
        append_event(b,{"model":"m","status":"candidate-failed-isolated-qa","at":"2"})
        rebuild_stats(a); rebuild_stats(b)
        result=merge(a,b)
        self.assertEqual(result["model_stats"]["m"]["attempts"],2)
        self.assertEqual(result["model_stats"]["m"]["passed"],1)
        self.assertEqual(merge(result,result)["model_stats"],result["model_stats"])
