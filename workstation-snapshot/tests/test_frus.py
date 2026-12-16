import sqlite3
import unittest
from atlas_frus import RULES,integrate


class FrusTests(unittest.TestCase):
    def test_word_boundaries(self):
        self.assertFalse(any(r.search('paid in full') for r in RULES.values()))
        self.assertEqual(sum(bool(r.search('Greek elections and economic aid')) for r in RULES.values()),2)

    def test_missing_anchor(self):
        c=sqlite3.connect(':memory:')
        self.addCleanup(c.close)
        c.row_factory=sqlite3.Row
        c.executescript("""
        CREATE TABLE records(pk,year,source_id,label,source,detail,collection);
        INSERT INTO records VALUES(1,NULL,'frus1947v05/d163','Note','url','unrelated','frus:frus1947v05');
        """)
        years={1947:[]}
        integrate(c,years)
        self.assertFalse(years[1947])
        c.execute("UPDATE records SET detail='June 20, 1947'")
        integrate(c,years)
        self.assertEqual(years[1947][0]['date'],'1947-06-20')
        self.assertIsNone(years[1947][0]['refs'][0]['year'])
