import copy, unittest
from worldbank_collect import parse, SERIES
CODE = "NV.IND.MANF.ZS"
def row(year, value):
    return {"date": str(year), "value": value, "countryiso3code":"GRC", "indicator":{"id":CODE}}
def fixture():
    return [{"page":1,"pages":1,"total":3,"lastupdated":"2026-01-01"},[row(2002,0),row(2000,5.25),row(2001,None)]]
class WorldBankTests(unittest.TestCase):
    def test_sort_zero_and_null(self):
        r=parse(fixture(),CODE)
        self.assertEqual(r["observations"],[{"year":2000,"value":5.25},{"year":2002,"value":0}])
        self.assertEqual(r["missing_years"],[2001])
        self.assertIn(1960,r["unreturned_years"])
    def test_attribution(self):
        r=parse(fixture(),CODE)
        self.assertEqual(r["license"],"CC BY 4.0")
        self.assertIn("The World Bank: World Development Indicators:",r["attribution"])
    def test_country(self):
        p=fixture();p[1][0]["countryiso3code"]="USA"
        with self.assertRaises(ValueError):parse(p,CODE)
    def test_indicator(self):
        p=fixture();p[1][0]["indicator"]["id"]="other"
        with self.assertRaises(ValueError):parse(p,CODE)
    def test_duplicate(self):
        p=fixture();p[1][0]["date"]="2000"
        with self.assertRaises(ValueError):parse(p,CODE)
    def test_pagination(self):
        p=fixture();p[0]["pages"]=2
        with self.assertRaises(ValueError):parse(p,CODE)
    def test_total(self):
        p=fixture();p[0]["total"]=9
        with self.assertRaises(ValueError):parse(p,CODE)
    def test_invalid_values(self):
        for v in [True,"9",float("inf"),float("nan")]:
            p=fixture();p[1][0]["value"]=v
            with self.assertRaises(ValueError):parse(p,CODE)
    def test_year(self):
        p=fixture();p[1][0]["date"]="1959"
        with self.assertRaises(ValueError):parse(p,CODE)
    def test_empty(self):
        p=fixture()
        for r in p[1]:r["value"]=None
        with self.assertRaises(ValueError):parse(p,CODE)
