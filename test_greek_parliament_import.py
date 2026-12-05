import unittest,sqlite3,hashlib
from unittest.mock import patch
import greek_parliament_import as g
class GreekHistoryTests(unittest.TestCase):
    def test_hash(self):
        self.assertEqual(g.blob_sha(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
    def test_schema(self):
        with self.assertRaises(ValueError): list(g.parse(b"wrong\nvalue\n",("name",)))
    def test_quoted(self):
        self.assertEqual(list(g.parse(b'name,role\n"A,B",minister\n',("name","role")))[0][1]["name"],"A,B")
    def test_gate_and_replay(self):
        data=b"name,role\nA,minister\n"
        sha=g.blob_sha(data)
        with sqlite3.connect(":memory:") as db,patch.object(g,"FILES",{"fixture":(sha,("name","role"))}):
            with patch.object(g,"APPROVED_BLOBS",frozenset()):
                with self.assertRaises(PermissionError): g.ingest(db,"fixture",data)
            with patch.object(g,"APPROVED_BLOBS",frozenset([sha])):
                g.ingest(db,"fixture",data)
                g.ingest(db,"fixture",data)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM greek_history_records").fetchone()[0],1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM people").fetchone()[0],0)
    def test_corruption(self):
        with sqlite3.connect(":memory:") as db:
            with self.assertRaises(ValueError): g.ingest(db,next(iter(g.FILES)),b"bad")

    def test_normalize_government(self):
        row={"gov_name":"Fixture","date_from":"1989-07-02","date_to":"1989-10-12"}
        self.assertEqual(g.normalize("governments_1989onwards.csv",row),("government","Fixture",None,"1989-07-02","1989-10-12"))
    def test_normalize_role_dates(self):
        row={"member_name":"Fixture","role":"minister","role_start_date":"07/10/2009","role_end_date":"21/05/2010"}
        self.assertEqual(g.normalize("formatted_roles_gov_members_data.csv",row)[3:],("2009-10-07","2010-05-21"))
    def test_normalize_reversed(self):
        with self.assertRaises(ValueError): g.normalize("governments_1989onwards.csv",{"gov_name":"Fixture","date_from":"2020-01-01","date_to":"2019-01-01"})
    def test_normalize_parliament(self):
        row={"member_name":"Fixture","member_start_date":"2015-09-20","member_end_date":"2019-06-11"}
        self.assertEqual(g.normalize("parl_members_activity_1989onwards_with_gender.csv",row)[0],"parliamentary_activity")
