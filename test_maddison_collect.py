import unittest
from maddison_collect import parse_rows,number,extract
HEADER=("countrycode","country","region","year","gdppc","pop")
class EconomicTests(unittest.TestCase):
    def test_extract_greece_only(self):
        rows=[HEADER,("GRC","Greece","Europe",1833,1000,800),("FRA","France","Europe",1833,1500,10000)]
        self.assertEqual(parse_rows(rows),[{"year":1833,"gdppc":1000,"population_thousands":800}])
    def test_missing(self):
        self.assertEqual(parse_rows([HEADER,("GRC","Greece","Europe",1833,None,800),("GRC","Greece","Europe",1834,None,None)]),[{"year":1833,"gdppc":None,"population_thousands":800}])
    def test_invalid(self):
        for v in (-1,0,float("nan"),float("inf"),True,"123"):
            with self.assertRaises(ValueError): number(v)
    def test_duplicate(self):
        r=("GRC","Greece","Europe",1833,1000,800)
        with self.assertRaises(ValueError): parse_rows([HEADER,r,r])
    def test_year_boundaries(self):
        rows=[HEADER]+[("GRC","Greece","Europe",y,1000,800) for y in (1820,1821,2022,2023)]
        self.assertEqual([r["year"] for r in parse_rows(rows)],[1821,2022])
    def test_schema(self):
        with self.assertRaises(ValueError): parse_rows([("bad",)])
    def test_pin(self):
        with self.assertRaises(ValueError): extract(b"not the workbook")
