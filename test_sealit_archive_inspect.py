import io,unittest,zipfile
from sealit_archive_inspect import inspect
def fixture(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for p,v in files:z.writestr(p,v)
    return b.getvalue()
class SeaLitTests(unittest.TestCase):
    def test_inventory(self):
        d=inspect(fixture([("record 1/ships.trig","v"),("record 1/organizations.trig","x"),("record 2/ships.trig","y")]))
        self.assertEqual(d["files_by_kind"],{"ships.trig":2,"organizations.trig":1})
        self.assertEqual(d["record_directories"],2)
    def test_unsafe(self):
        with self.assertRaises(ValueError):inspect(fixture([("../ships.trig","x")]))
    def test_no_ship(self):
        with self.assertRaises(ValueError):inspect(fixture([("records.trig","x")]))
    def test_content_excluded(self):
        self.assertNotIn("FIXTURE_LABEL",str(inspect(fixture([("ships.trig","FIXTURE_LABEL")]))))
