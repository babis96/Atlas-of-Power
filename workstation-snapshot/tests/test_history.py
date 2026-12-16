import unittest
import sqlite3
import tempfile
from pathlib import Path
import atlas_history as h


class HistoryTests(unittest.TestCase):
    def test_calendar(self):
        dates=list(h.references('1853-07-10 / 02/07/1853 / 10/07/1853 / 31/02/1853'))
        self.assertEqual([str(d) for d,_ in dates],['1853-07-10','1853-07-02'])

    def test_context(self):
        text='Greeks and Greece'+' '*500+'Athens'
        self.assertEqual([p for p,_ in h.passages(text)],[0,text.index('Athens')])
        self.assertEqual(list(h.passages('Greekish')),[])

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            c=sqlite3.connect(root/'atlas.sqlite')
            self.addCleanup(c.close)
            c.row_factory=sqlite3.Row
            c.executescript("""
            CREATE TABLE collections(id,updated,object_sha,actual);
            INSERT INTO collections VALUES('frus:test','a','sha',1);
            CREATE TABLE records(pk INTEGER PRIMARY KEY,year,kind,collection,detail,label,source,end_year,status);
            INSERT INTO records VALUES(1,1947,'document','frus:test','In Greece','Letter','ref',1947,'ok');
            """)
            h.build(root)
            with c:
                d=h.browse(c,root,dict(year='1947',category='frus'))
                self.assertEqual(d['rows'][0]['excerpt'],'In Greece')
            c.execute('DETACH hist')
            with c:
                c.execute("UPDATE collections SET updated='b'")
            with self.assertRaises(ValueError),c:
                h.browse(c,root,{})
            c.close()
