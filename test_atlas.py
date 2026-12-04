import sqlite3, unittest
import atlas

RAW=b"""- id: {bioguide: A000001, wikidata: Q1}
  name: {first: Test, last: Person}
  terms:
  - {type: rep, start: '1900-01-01', end: '1901-01-01', state: NY, district: 1}
"""
def source(raw=RAW,people=1,terms=1):
    return {"id":"test","repository":"test/test","blob_sha":atlas.git_sha(raw),"license":"CC0-1.0","expected_people":people,"expected_terms":terms}

class ImportTests(unittest.TestCase):
    def setUp(self): self.db=sqlite3.connect(":memory:")
    def tearDown(self): self.db.close()
    def test_import(self):
        self.assertEqual(atlas.ingest(self.db,source(),RAW),{"people":1,"terms":1})
    def test_idempotence(self):
        atlas.ingest(self.db,source(),RAW)
        atlas.ingest(self.db,source(),RAW)
        self.assertEqual(self.db.execute("SELECT count(*) FROM terms").fetchone()[0],1)
    def test_bad_hash(self):
        with self.assertRaises(ValueError): atlas.ingest(self.db,source(),RAW+b" ")
    def test_rollback(self):
        with self.assertRaises(ValueError): atlas.ingest(self.db,source(people=2),RAW)
        self.assertEqual(self.db.execute("SELECT count(*) FROM people").fetchone()[0],0)
    def test_duplicate_identity(self):
        raw=RAW+RAW
        with self.assertRaises(ValueError): atlas.ingest(self.db,source(raw,2,2),raw)
    def test_no_private_columns(self):
        atlas.ingest(self.db,source(),RAW)
        self.assertEqual([r[1] for r in self.db.execute("PRAGMA table_info(people)")],["id","name","wikidata"])
if __name__=="__main__": unittest.main()
