"""Regression tests for source-local historical graph export."""
import json
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from historical_network_sqlite import DEFAULT, export

class HistoricalNetworkTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.data=json.loads(DEFAULT.read_text(encoding="utf-8"))

    def test_real_graph_roundtrip(self):
        out=self.root/"real.sqlite"
        result=export(DEFAULT,out)
        self.assertEqual(result["node"],len(self.data["nodes"]))
        self.assertEqual(result["claim"],len(self.data["claims"]))
        self.assertEqual(result["source"],len(self.data["sources"]))
        self.assertEqual(result["identity_candidate"],len(self.data["identity_review"]["candidates"]))
        self.assertEqual(result["integrity"],"ok")
        self.assertEqual(result["foreign_key_violations"],0)
        with closing(sqlite3.connect(out)) as db:
            rows=[json.loads(r[0]) for r in db.execute("SELECT payload FROM claim ORDER BY id")]
            self.assertEqual(rows,self.data["claims"])
            self.assertEqual(db.execute("SELECT COUNT(*) FROM node").fetchone()[0],len(self.data["nodes"]))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM candidate_node").fetchone()[0],
                sum(len(c["ids"]) for c in self.data["identity_review"]["candidates"]))

    def test_refuses_overwrite(self):
        out=self.root/"existing.sqlite"
        out.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            export(DEFAULT,out)
        self.assertEqual(out.read_bytes(),b"keep")

    def test_duplicate_claim_is_atomic(self):
        self.data["claims"].append(dict(self.data["claims"][0]))
        src=self.root/"duplicate.json"
        src.write_text(json.dumps(self.data),encoding="utf-8")
        out=self.root/"duplicate.sqlite"
        with self.assertRaises(sqlite3.IntegrityError):
            export(src,out)
        self.assertFalse(out.exists())

    def test_invalid_claim_is_atomic(self):
        self.data["claims"][0]["subject"]="missing-id"
        src=self.root/"bad.json"
        src.write_text(json.dumps(self.data),encoding="utf-8")
        out=self.root/"bad.sqlite"
        with self.assertRaises(sqlite3.IntegrityError):
            export(src,out)
        self.assertFalse(out.exists())

    def test_invalid_candidate_is_atomic(self):
        self.data["identity_review"]["candidates"][0]["ids"].append("missing-id")
        src=self.root/"bad.json"
        src.write_text(json.dumps(self.data),encoding="utf-8")
        out=self.root/"bad.sqlite"
        with self.assertRaises(sqlite3.IntegrityError):
            export(src,out)
        self.assertFalse(out.exists())

if __name__=="__main__":
    unittest.main()
