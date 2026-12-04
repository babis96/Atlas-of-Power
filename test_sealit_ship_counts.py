import io,unittest,zipfile
from sealit_ship_counts import ship_subjects,summarize
def trig(*ids):
    return ("@prefix s: <http://www.sealitproject.eu/ontology/> .\n"
            "<http://example.org/graph> {\n"+"\n".join("<http://example.org/"+x+"> a s:Ship ." for x in ids)+"\n}").encode()
def archive(files):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:
        for path,raw in files:z.writestr(path,raw)
    return stream.getvalue()
class ShipCountTests(unittest.TestCase):
    def test_explicit_types(self):
        raw=trig("ship1","ship1","ship2")+b'\n<http://example.org/person> a <http://example.org/Person> .'
        self.assertEqual(len(ship_subjects(raw)),2)
    def test_cross_file_duplicates(self):
        d=summarize(archive([("a/ships.trig",trig("ship1","ship2")),("b/ships.trig",trig("ship2","ship3"))]),2)
        self.assertEqual(d["distinct_ship_uris"],3)
        self.assertEqual(d["within_file_distinct_ship_occurrences"],4)
        self.assertEqual(d["repeated_uri_occurrences"],1)
        self.assertNotIn("ship1",str(d))
    def test_exclude_other_graphs(self):
        d=summarize(archive([("a/ships.trig",trig("ship1")),("a/persons.trig",trig("ship2"))]))
        self.assertEqual(d["distinct_ship_uris"],1)
    def test_empty(self):
        with self.assertRaises(ValueError):summarize(archive([("a/ships.trig",trig())]))
    def test_incomplete(self):
        with self.assertRaises(ValueError):summarize(archive([("a/ships.trig",trig("ship1"))]),2)
