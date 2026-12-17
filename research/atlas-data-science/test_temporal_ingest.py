import unittest,sqlite3
from engine import SCHEMA,ingest,candidates
class TemporalIngestTests(unittest.TestCase):
    def test_long_span(self):
        db=sqlite3.connect(':memory:'); db.executescript(SCHEMA)
        for year in (1820,1950):
            ingest(db,dict(text='Νικόλαος Δοκιμάκης',source=str(year),family='fixture',active_year=year))
        g=next(candidates(db))
        self.assertEqual(g['observed_years'],[1820,1950])
        self.assertTrue(g['temporal_review_required'])
        self.assertFalse(g['identity_verified'])
