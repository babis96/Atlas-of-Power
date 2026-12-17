import sqlite3,unittest
from engine import SCHEMA,ingest
from knowledge import hypotheses
class KnowledgeTests(unittest.TestCase):
    def test_reverse_temporal_evidence(self):
        db=sqlite3.connect(':memory:');db.executescript(SCHEMA)
        for text,year in [('Νικόλαος Δοκιμάκης',1820),('Δοκιμάκης Νικόλαος',1950)]:
            ingest(db,dict(text=text,source=str(year),family=str(year),active_year=year))
        rows=list(hypotheses(db))
        self.assertEqual(len(rows),1)
        self.assertTrue(rows[0]['temporal_review_required'])
        self.assertFalse(rows[0]['identity_verified'])
        self.assertEqual(len(rows[0]['evidence']),2)
