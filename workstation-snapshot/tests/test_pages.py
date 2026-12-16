import sqlite3
import tempfile
import unittest
from pathlib import Path
from atlas_pages import read


class PagesTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.c=sqlite3.connect(':memory:')
        self.addCleanup(self.c.close)
        self.c.row_factory=sqlite3.Row
        self.c.executescript("""
        CREATE TABLE library_documents(id,source,title,rights,sha256);
        INSERT INTO library_documents VALUES('a','url','title','local','hash');
        CREATE TABLE records(pk,year,label,detail,source,source_id,collection);
        INSERT INTO records VALUES(1,1964,'x','y','url#page=1','z','pilot');
        """)
        db=sqlite3.connect(self.root/'pages.sqlite')
        db.executescript("""
        CREATE TABLE pages(sha,n,body,image);
        INSERT INTO pages VALUES('hash',1,'Greece 1964',NULL),('hash',2,'19640',NULL);
        """)
        db.close()

    def test_exact_year(self):
        self.assertEqual(len(read(self.c,self.root,dict(year='1964'))['hits']),1)

    def test_reverse_reference(self):
        self.assertEqual(read(self.c,self.root,dict(id='a',page=1))['refs'][0]['pk'],1)

    def test_outside_document(self):
        with self.assertRaises(ValueError):
            read(self.c,self.root,dict(id='a',page=3),True)
