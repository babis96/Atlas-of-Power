import json
import unittest
from pathlib import Path
from urllib.parse import urlparse

class BankingHistoryTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(Path("docs/banking-development-history.json").read_text(encoding="utf-8"))
        self.records=self.data["records"]
        self.relations=self.data["relations"]
    def test_records(self):
        self.assertEqual(len(self.records),16)
        self.assertEqual(len({r["id"] for r in self.records}),16)
        for r in self.records:
            self.assertTrue(r["name"].strip())
            self.assertTrue(r["year"] is None or 1821<=r["year"]<=1974)
    def test_relations(self):
        self.assertEqual(len(self.relations),14)
        ids={r["id"] for r in self.records}
        triples=set()
        for r in self.relations:
            self.assertIn(r["subject"],ids)
            self.assertIn(r["object"],ids)
            self.assertNotEqual(r["subject"],r["object"])
            self.assertTrue(r["year"] is None or 1821<=r["year"]<=1974)
            key=tuple(r[k] for k in ("subject","predicate","object","year"))
            self.assertNotIn(key,triples)
            triples.add(key)
    def test_sources(self):
        for r in self.records+self.relations:
            u=urlparse(r["source"])
            self.assertEqual(u.scheme,"https")
            self.assertIn(u.hostname,{"www.piop.gr","archives.piop.gr"})
    def test_mandates(self):
        triples={(r["subject"],r["predicate"],r["object"]) for r in self.relations}
        for target in ("agricultural-bank","national-mortgage-bank"):
            self.assertIn(("edfo","supported_special_programmes_of",target),triples)
        self.assertIn(("clc","managed_loans_granted_by","amag"),triples)
        self.assertIn(("edfo","collected_payments_on_loans_granted_by","amag"),triples)
        self.assertIn(("edfo","collected_payments_on_loans_granted_by","clc"),triples)
