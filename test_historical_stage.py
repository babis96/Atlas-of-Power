import unittest,sqlite3
from pathlib import Path
from historical_stage import load,ingest
class HistoricalStageTests(unittest.TestCase):
    def test_replay(self):
        rows=load(Path("docs"))
        self.assertEqual(len(rows),66)
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE sentinel(x)")
            db.execute("INSERT INTO sentinel VALUES(42)")
            db.commit()
            self.assertEqual(ingest(db,rows),66)
            self.assertEqual(ingest(db,rows),0)
            self.assertEqual(db.execute("SELECT x FROM sentinel").fetchall(),[(42,)])
            self.assertEqual(db.execute("SELECT count(*) FROM historical_source_claims").fetchone()[0],66)
    def test_collision_rollback(self):
        rows=load(Path("docs"))
        with sqlite3.connect(":memory:") as db:
            ingest(db,rows)
            row=rows[0]
            bad=row[:5]+("{}",)
            novel=("other",)+row[1:]
            with self.assertRaises(ValueError): ingest(db,[novel,bad])
            self.assertEqual(db.execute("SELECT count(*) FROM historical_source_claims").fetchone()[0],66)
