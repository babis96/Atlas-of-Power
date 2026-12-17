import sqlite3
import tempfile
import unittest
from pathlib import Path
from precheck import inspect


class BackupTest(unittest.TestCase):
    def test_wal_restore_and_unusual_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            live = root/'live.sqlite'
            writer = sqlite3.connect(live)
            try:
                writer.execute('PRAGMA journal_mode=WAL')
                writer.execute('CREATE TABLE "quote''test"(id INTEGER PRIMARY KEY, label TEXT)')
                writer.execute('INSERT INTO "quote''test" VALUES(1,?)',('Αθήνα',))
                writer.execute('CREATE INDEX by_label ON quotetest(label COLLATE NOCASE DESC) WHERE label IS NOT NULL')
                writer.commit()
                result = inspect(live,root/'backup.sqlite')
                self.assertTrue(result['restored'])
                self.assertTrue(result['wal_present'])
                self.assertEqual(result['write_probe'], 'SQLITE_READONLY')
                self.assertEqual(writer.execute("SELECT count(*) FROM sqlite_schema WHERE name LIKE 'atlas_precheck_%'").fetchone()[0], 0)
                self.assertEqual(next(iter(result['tables'].values()))['rows'],1)
                self.assertEqual(result['tables']['quotetest']['index_columns']['by_label'][0][2:],
                                 ('label', 1, 'NOCASE', 1))
                self.assertEqual(writer.execute('SELECT total_changes()').fetchone()[0],1)
            finally:
                writer.close()
