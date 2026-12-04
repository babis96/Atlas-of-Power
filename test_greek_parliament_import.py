import unittest,sqlite3,hashlib
from unittest.mock import patch
import greek_parliament_import as g
class GreekHistoryTests(unittest.TestCase):
    def test_hash(self):
        self.assertEqual(g.blob_sha(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
    def test_schema(self):
        with self.assertRaises(ValueError): list(g.parse(b"wrong\nvalue\n",("name",)))
    def test_quoted(self):
        self.assertEqual(list(g.parse(b'name,role\n"A,B",minister\n',("name","role")))[0][1]["name"],"A,B")
    def test_gate_and_replay(self):
        data=b"name,role\nA,minister\n"
        sha=g.blob_sha(data)
        with sqlite3.connect(":memory:") as db,patch.object(g,"FILES",{"fixture":(sha,("name","role"))}):
            with self.assertRaises(PermissionError): g.ingest(db,"fixture",data)
            with patch.object(g,"APPROVED_BLOBS",frozenset([sha])):
                g.ingest(db,"fixture",data)
                g.ingest(db,"fixture",data)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM greek_history_records").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM people").fetchone()[0],0)
    def test_corruption(self):
        with sqlite3.connect(":memory:") as db:
            with self.assertRaises(ValueError): g.ingest(db,next(iter(g.FILES)),b"bad")
