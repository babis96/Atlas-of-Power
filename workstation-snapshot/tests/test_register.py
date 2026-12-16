import sqlite3
import unittest
from unittest.mock import patch
import atlas_register as reg


class RegisterTest(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(':memory:',isolation_level=None)
        self.addCleanup(self.c.close)
        self.c.executescript("""
        CREATE TABLE collections(id,object_sha);
        INSERT INTO collections VALUES('master:history','sha');
        CREATE TABLE records(pk,source_id,label,source,year,collection);
        INSERT INTO records VALUES(1,'history:0','A — B','url',1950,'master:history'),
        (2,'history:1','A — B','url',NULL,'master:history');
        """)
        nodes={i:dict(id=i,label=i[0]) for i in ('A1','A2','B')}
        claims=[dict(subject=i,object='B',predicate='member_of',source='s',status=status)
                for i,status in [('A1','documented'),('A2','reported')]]
        mock=patch.object(reg,'load',return_value=(nodes,claims,{'s':dict(url='url')}))
        mock.start()
        self.addCleanup(mock.stop)

    def test_scoped(self):
        d=reg.register(self.c,None,str.lower,dict(node='A2'))
        self.assertEqual(d['total'],1)
        self.assertEqual(d['events'][0]['status'],'reported')

    def test_undated(self):
        d=reg.register(self.c,None,str.lower,dict(year='-1'))
        self.assertEqual([x['pk'] for x in d['events']],[2])

    def test_wrong_url(self):
        self.c.execute("UPDATE records SET source='bad'")
        with self.assertRaises(ValueError):
            reg.register(self.c,None,str.lower,{})
