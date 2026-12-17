import sqlite3
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'workstation-snapshot'))
import atlas_ds_lineage as ds


class LineageTest(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)

    def test_dry_run_and_wrong_schema(self):
        ds.migrate(self.db,True)
        self.assertEqual(self.db.execute('SELECT count(*) FROM sqlite_schema').fetchone()[0],0)
        self.db.execute('CREATE TABLE production(id)')
        before=list(self.db.iterdump())
        with self.assertRaises(ValueError):
            ds.migrate(self.db)
        self.assertEqual(before,list(self.db.iterdump()))

    def test_world_and_dag(self):
        ds.migrate(self.db)
        a=ds.derive(self.db,'historical','input',{'sha':'a'},[])
        b=ds.derive(self.db,'historical','input',{'sha':'b'},[])
        deps=[('historical',a,'text'),('historical',b,'scope')]
        c=ds.derive(self.db,'historical','extract',{},deps)
        self.assertEqual(c,ds.derive(self.db,'historical','extract',{},reversed(deps)))
        final=ds.derive(self.db,'historical','summary',{},[('historical',c,'result')])
        self.assertEqual(set(ds.affected(self.db,'historical',a)),{c,final})
        self.assertNotEqual(c,ds.fingerprint('historical','extract',{'revision':2},deps))
        with self.assertRaises(ValueError):
            ds.derive(self.db,'historical','extract',{},[('synthetic',b,'scope')])
        with self.assertRaises(sqlite3.IntegrityError):
            ds.derive(self.db,'synthetic','extract',{},[('synthetic',a,'text')])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO ds_dependency VALUES(?,?,?,?)',('historical',final,a,'bad'))

    def test_future_version_preserves_existing_artifacts(self):
        ds.migrate(self.db)
        ds.derive(self.db, 'historical', 'source', {'revision': 1}, [])
        future_version = ds.VERSION + 1
        self.db.execute(f'PRAGMA user_version={future_version}')
        before = self.db.serialize()
        for dry_run in (True, False):
            with self.assertRaises(ValueError):
                ds.migrate(self.db, dry_run)
            self.assertEqual(self.db.serialize(), before)
