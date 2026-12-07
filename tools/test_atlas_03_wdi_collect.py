"""Offline tests for external WDI import; no fabricated data is published."""
import unittest
from tools.atlas_03_collect_wdi import normalize
class WDIQA(unittest.TestCase):
    def setUp(self):
        self.code="NE.TRD.GNFS.ZS"
        self.meta={"id":self.code,"source":{"id":"2"}}
    def row(self,year,value,country="GRC",code=None):
        return {"indicator":{"id":code or self.code},"countryiso3code":country,"date":str(year),"value":value}
    def test_missing_and_zero(self):
        x=normalize(self.code,self.meta,[self.row(1960,0),self.row(1962,None)],1962)
        self.assertEqual([v["state"] for v in x],["reported_value","not_returned","api_null"])
        self.assertEqual(x[0]["value"],0)
        self.assertIsNone(x[1]["value"])
    def test_foreign_country(self):
        with self.assertRaises(ValueError): normalize(self.code,self.meta,[self.row(1960,3,"ITA")],1960)
    def test_duplicate(self):
        with self.assertRaises(ValueError): normalize(self.code,self.meta,[self.row(1960,2),self.row(1960,3)],1960)
    def test_bad_values(self):
        for v in [float("inf"),float("nan"),"1",True]:
            with self.assertRaises(ValueError): normalize(self.code,self.meta,[self.row(1960,v)],1960)
    def test_metadata(self):
        with self.assertRaises(ValueError): normalize(self.code,{"id":self.code,"source":{"id":"1"}},[self.row(1960,3)],1960)
if __name__=="__main__": unittest.main()
