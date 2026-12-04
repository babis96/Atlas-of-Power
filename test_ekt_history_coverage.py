import unittest
from ekt_history_coverage import date_bounds,classify_date,analyze_page
class HistoryCoverageTests(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(date_bounds("1910"),(1910,1910))
        self.assertEqual(date_bounds("22/4/1900"),(1900,1900))
    def test_ranges(self):
        self.assertEqual(classify_date(["1871 - 1900"]),"1844-1913")
        self.assertEqual(classify_date(["1900–1930"]),"cross_period")
    def test_unknown(self):
        self.assertEqual(classify_date(["αρχές 20ού αι."]),"ambiguous")
        self.assertEqual(classify_date([""]),"missing")
        self.assertEqual(classify_date(["1820"]),"ambiguous")
    def test_conflict(self):
        self.assertEqual(classify_date(["1900","2000"]),"ambiguous")
    def test_metadata(self):
        raw='<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/" xmlns:edm="http://www.europeana.eu/schemas/edm/" xmlns:dc="http://purl.org/dc/elements/1.1/"><ListRecords><record><header><identifier>x</identifier></header><metadata><edm:ProvidedCHO><dc:date>1910</dc:date><dc:subject>Ελαιοτριβείο</dc:subject><dc:subject>Αλευρόμυλος</dc:subject><dc:title>EXCLUDED_FIXTURE</dc:title></edm:ProvidedCHO></metadata></record></ListRecords></OAI-PMH>'.encode()
        _,_,_,_,d,s,m=analyze_page(raw)
        self.assertEqual(d,{"1844-1913":1})
        self.assertEqual(s,{"olive_oil":1,"flour":1})
        self.assertEqual(m,0)
        self.assertNotIn("EXCLUDED_FIXTURE",str(s))
