import sqlite3, unittest
from engine import SCHEMA, ingest, candidates
class IntegrationTests(unittest.TestCase):
    def test_unknown_polytonic_and_idempotence(self):
        db=sqlite3.connect(':memory:')
        db.executescript(SCHEMA)
        record=dict(text='Ὁ πρόεδρος Νικόλαος Δοκιμάκης.',source='fixture',family='fixture')
        ingest(db,record); ingest(db,record)
        groups=list(candidates(db))
        self.assertTrue(any(e['surface']=='Νικόλαος Δοκιμάκης' for g in groups for e in g['evidence']))
        self.assertEqual(db.execute('SELECT count(*) FROM documents').fetchone()[0],1)
        self.assertTrue(all(not g['identity_verified'] for g in groups))
