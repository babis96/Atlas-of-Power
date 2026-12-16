import sqlite3
import unittest
from atlas_press_history import readings,KEY


class PressHistoryTests(unittest.TestCase):
    def setUp(self):
        c=self.c=sqlite3.connect(':memory:')
        c.row_factory=sqlite3.Row
        self.addCleanup(c.close)
        c.executescript("""
        ATTACH ':memory:' AS news;
        CREATE TABLE news.pages(id,n,stamp,issue);
        CREATE TABLE records(pk,year,source_id,label,source,detail,collection);
        """)
        self.key='BibliographicResource_3000073481276'
        c.execute('INSERT INTO records VALUES(1,1833,?,"a","b","c",?)',(KEY+':'+self.key,'master:'+KEY))
        for n in range(1,4):
            c.execute('INSERT INTO news.pages VALUES(?,?,?,?)',(70+n,n,'1833-05-31',self.key))

    def test_date_separation(self):
        card,=readings(self.c,{1833})
        self.assertEqual(card['date'],'1833-02-08')
        self.assertEqual(card['publication'],'1833-05-31')
        self.assertEqual([x['id'] for x in card['paperPages']],[71,72,73])
        self.assertFalse(list(readings(self.c,{1821})))

    def test_partial(self):
        self.c.execute('DELETE FROM news.pages WHERE n=2')
        self.assertFalse(list(readings(self.c)))
