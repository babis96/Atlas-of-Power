import json,sqlite3,tempfile,unittest
from pathlib import Path
from aggregate_export import institutional,collect,generate,render
class AggregateTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.db.executescript("""
        CREATE TABLE people(id TEXT,name TEXT,wikidata TEXT);
        CREATE TABLE organizations(id TEXT,name TEXT);
        CREATE TABLE terms(starts TEXT);
        CREATE TABLE relationship_claims(subject_id TEXT,predicate TEXT,object_id TEXT);
        CREATE TABLE political_offices(office_qid TEXT,office_name TEXT,starts TEXT,cabinet_qid TEXT);
        INSERT INTO people VALUES ('x','Fixture','Q1');
        INSERT INTO political_offices VALUES ('Q2','Office A','2000-01-01','Q3'),('Q2','Office A',NULL,NULL),('Q4','Office B','2001-01-01',NULL);
        INSERT INTO relationship_claims VALUES ('x','cabinet_membership','y'),('x','cabinet_membership','y');
        """)
    def tearDown(self): self.db.close()
    def test_group_totals(self):
        self.assertEqual([r["records"] for r in institutional(self.db)],[2,1])
    def test_dated(self):
        self.assertEqual(sum(r["dated"] for r in institutional(self.db)),2)
    def test_qualifier(self):
        self.assertEqual(institutional(self.db)[0]["cabinet_qualifier"],1)
    def test_conservation(self):
        result=collect(self.db)
        self.assertEqual(result["history"]["greek_offices"]["total"],3)
        self.assertEqual(result["metrics"]["claims"],2)
        self.assertEqual(result["metrics"]["distinct_edges"],1)
    def test_no_person_fields(self):
        self.assertNotIn("Fixture",render(collect(self.db)))
    def test_missing_table(self):
        self.db.execute("DROP TABLE political_offices")
        self.assertEqual(institutional(self.db),[])
    def test_readonly_and_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.sqlite"
            with sqlite3.connect(p) as disk: self.db.backup(disk)
            before=p.read_bytes()
            self.assertEqual(render(generate(p)),render(generate(p)))
            self.assertEqual(p.read_bytes(),before)
