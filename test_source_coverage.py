import sqlite3,unittest
from source_coverage import source_coverage,office_periods
class SourceCoverageTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript("""
        CREATE TABLE sources(id TEXT,repository TEXT,sha TEXT,license TEXT,url TEXT);
        CREATE TABLE terms(source_id TEXT);
        CREATE TABLE relationship_claims(source_id TEXT,subject_id TEXT,predicate TEXT,object_id TEXT);
        CREATE TABLE political_offices(starts TEXT);
        INSERT INTO sources VALUES ('a','Example','pin','CC0','https://example.org'),('b','Example 2','pin2','CC0','http://example.org');
        INSERT INTO terms VALUES ('a'),('a');
        INSERT INTO relationship_claims VALUES ('a','PRIVATE_FIXTURE','role','y'),('a','PRIVATE_FIXTURE','role','y'),('b','PRIVATE_FIXTURE','role','y');
        INSERT INTO political_offices VALUES ('1821-01-01'),('1843-12-31'),('1844-01-01'),('1974-01-01'),('0023-01-01'),(NULL);
        """)
    def tearDown(self): self.db.close()
    def test_source_totals(self):
        rows=source_coverage(self.db)
        self.assertEqual([(r["terms"],r["claims"],r["edges"]) for r in rows],[(2,2,1),(0,1,1)])
    def test_link_safety(self):
        self.assertIsNone(source_coverage(self.db)[1]["url"])
    def test_no_individual_identifiers(self):
        self.assertNotIn("PRIVATE_FIXTURE",str(source_coverage(self.db)))
    def test_period_boundaries(self):
        rows=office_periods(self.db)
        self.assertEqual([r["records"] for r in rows],[2,1,0,0,1,0,0,1,1])
    def test_conservation(self):
        self.assertEqual(sum(r["records"] for r in office_periods(self.db)),6)
    def test_absence(self):
        with sqlite3.connect(":memory:") as db:
            self.assertEqual(source_coverage(db),[])
            self.assertEqual(office_periods(db),[])
