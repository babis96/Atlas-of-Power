import sqlite3,unittest
from timeline_export import year,series,export
class TimelineTests(unittest.TestCase):
    def test_date(self): self.assertEqual(year("1821-03-25"),1821)
    def test_timestamp(self): self.assertEqual(year("2020-01-01T00:00:00Z"),2020)
    def test_invalid(self):
        for value in (None,"","2020","2020-02-30","0000-01-01","bad"):
            self.assertIsNone(year(value))
    def test_leap(self): self.assertEqual(year("2020-02-29"),2020)
    def test_series(self):
        self.assertEqual(series([("2001-01-01",),("2000-01-01",),("2001-12-01",),(None,)]),
            {"years":[{"year":2000,"count":1},{"year":2001,"count":2}],"unknown":1,"total":4})
    def test_separation(self):
        with sqlite3.connect(":memory:") as db:
            db.executescript("CREATE TABLE terms(starts TEXT); CREATE TABLE political_offices(starts TEXT); INSERT INTO terms VALUES ('1800-01-01'); INSERT INTO political_offices VALUES ('2000-01-01'),(NULL);")
            result=export(db)
            self.assertEqual(result["congress_terms"]["years"],[{"year":1800,"count":1}])
            self.assertEqual(result["greek_offices"]["unknown"],1)
    def test_absence(self):
        with sqlite3.connect(":memory:") as db: self.assertEqual(export(db),{"greek_offices":None,"congress_terms":None})
