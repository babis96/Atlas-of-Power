import sqlite3
import unittest
import atlas
from atlas_network import explore


class NetworkTest(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(':memory:')
        self.addCleanup(self.c.close)
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
        CREATE TABLE records(pk INTEGER PRIMARY KEY,collection,kind,payload,source,year,label);
        CREATE VIRTUAL TABLE search_index USING fts5(text);
        INSERT INTO records VALUES
        (1,'pilot','relation','{"subject":"Alpha","object":"Beta","limit":"uncertain"}','url',1950,'A'),
        (2,'pilot','financial_observation','{"subject":"Alpha","value":0}','',1940,'B'),
        (3,'frus:x','document','{}','url',1950,'C'),
        (4,'pilot','document','{}','',1950,'D');
        INSERT INTO search_index(rowid,text) VALUES(3,'alpha beta'),(4,'alpha');
        """)

    def test_timeline(self):
        d = explore(self.c,atlas.fold,{'name':'Alpha'})
        self.assertEqual([x['pk'] for x in d['timeline']],[2,1])
        self.assertEqual(d['timeline'][0]['value'],0)
        self.assertEqual(d['timeline'][1]['limit'],'uncertain')
        self.assertEqual([x['pk'] for x in d['docs']],[3])
        self.assertEqual(len(d['hits']),2)

    def test_no_inferred_identity(self):
        d = explore(self.c,atlas.fold,{'q':'ALPHA'})
        self.assertEqual(d['names'],[('Alpha',2)])
        self.assertFalse(d['timeline'])
        self.assertFalse(explore(self.c,atlas.fold,{'name':'alpha'})['timeline'])
