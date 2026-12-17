import unittest
from event_ledger import append_event,migrate,merge_ledgers

class LedgerTests(unittest.TestCase):
    def test_idempotence(self):
        state={"events":[{"at":"a","model":"m"}]}
        migrate(state)
        migrate(state)
        self.assertEqual(len(state["event_ledger"]),1)
        self.assertFalse(append_event(state,{"model":"m","at":"a"}))
    def test_union(self):
        a,b={},{}
        append_event(a,{"at":"a"})
        append_event(b,{"at":"b"})
        self.assertEqual(len(merge_ledgers(a["event_ledger"],b["event_ledger"])),2)
        self.assertEqual(merge_ledgers(a["event_ledger"],a["event_ledger"]),a["event_ledger"])
