import unittest,json
from institutional_context import parse,extract
HEADER="Entity,Code,Year,Electoral democracy index (central estimate)\n"
def raw(rows): return (HEADER+rows).encode()
class ContextTests(unittest.TestCase):
    def test_greece_only(self):
        self.assertEqual(parse(raw("Greece,GRC,1830,0.2\nFrance,FRA,1830,0.4\n")),[{"year":1830,"value":0.2}])
    def test_order(self):
        self.assertEqual([r["year"] for r in parse(raw("Greece,GRC,1900,0.3\nGreece,GRC,1830,0.2\n"))],[1830,1900])
    def test_invalid(self):
        for v in ("-1","1.1","NaN","Infinity"):
            with self.assertRaises(ValueError): parse(raw("Greece,GRC,1830,"+v+"\n"))
    def test_duplicate(self):
        with self.assertRaises(ValueError): parse(raw("Greece,GRC,1830,0.2\nGreece,GRC,1830,0.3\n"))
    def test_no_history(self):
        with self.assertRaises(ValueError): parse(raw("Greece,GRC,2025,0.8\n"))
    def test_no_interpolation(self):
        self.assertEqual(len(parse(raw("Greece,GRC,1830,0.2\nGreece,GRC,1840,0.3\n"))),2)
    def test_metadata(self):
        data=extract(raw("Greece,GRC,1830,0.2\n"),json.dumps({"columns":{"Electoral democracy index (central estimate)":{"citation":"V-Dem 2026 v16","owidVariableId":1209753},"World region according to OWID":{}}}).encode())
        self.assertEqual(data["license"],"CC BY-SA 4.0")
        self.assertEqual(len(data["csv_sha256"]),64)
    def test_additional_region_column(self):
        data=b"Entity,Code,Year,Electoral democracy index (central estimate),World region according to OWID\nGreece,GRC,1830,0.2,Europe\n"
        self.assertEqual(parse(data),[{"year":1830,"value":0.2}])
    def test_observed_csv_header(self):
        data=b"Entity,Code,Year,Electoral democracy index,World region according to OWID\nGreece,GRC,1830,0.2,Europe\n"
        self.assertEqual(parse(data),[{"year":1830,"value":0.2}])
    def test_version_gate(self):
        with self.assertRaises(ValueError): extract(raw("Greece,GRC,1830,0.2\n"),b'{"columns":{"index":{"citation":"other"}}}')
