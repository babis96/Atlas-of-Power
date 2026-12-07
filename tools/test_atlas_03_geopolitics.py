"""Validate curated geopolitical facts independently of the 0.2 release."""
import json, pathlib, re, unittest
from datetime import date
from urllib.parse import urlparse
ROOT=pathlib.Path(__file__).resolve().parents[1]
def parse_date(s):
    if re.fullmatch(r"[0-9]{4}",s): return date(int(s),1,1)
    return date.fromisoformat(s)
class GeopoliticsQA(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((ROOT/"docs/atlas-03/geopolitics.json").read_text(encoding="utf-8"))
        self.rows=self.doc["records"]
    def test_structure(self):
        self.assertEqual(self.doc["schema"],1)
        self.assertEqual(len({x["id"] for x in self.rows}),len(self.rows))
        for x in self.rows:
            for k in ("id","subject","object","predicate","start","label","source","status"):
                self.assertTrue(x[k],(x["id"],k))
            self.assertEqual(x["status"],"documented")
            self.assertIn(x["source"],self.doc["sources"])
            start=parse_date(x["start"])
            if x["end"]: self.assertLessEqual(start,parse_date(x["end"]))
        for url in self.doc["sources"].values():
            self.assertEqual(urlparse(url).scheme,"https")
            self.assertTrue(urlparse(url).netloc)
    def test_finance_semantics(self):
        rows={x["id"]:x for x in self.rows}
        for x in self.rows:
            if "amount" in x:
                self.assertIs(type(x["amount"]),int)
                self.assertGreater(x["amount"],0)
                self.assertIn(x["currency"],{"EUR","USD","GBP","gold_franc","franc"})
                self.assertIn(x["measure"],{"requested","initial_envelope","maximum_envelope","disbursed","nominal_issued","allocated","planned_allocation","proposed","approved_principal"})
            else: self.assertFalse({"currency","measure"} & x.keys())
        self.assertEqual(rows["truman-request-1947"]["object"],"Ελλάδα και Τουρκία")
        self.assertEqual(rows["truman-request-1947"]["measure"],"requested")
        self.assertEqual(rows["esm-envelope"]["amount"],86000000000)
        self.assertEqual(rows["esm-disbursed"]["amount"],61900000000)
        self.assertLess(rows["esm-disbursed"]["amount"],rows["esm-envelope"]["amount"])
        self.assertEqual(rows["efsf-2012"]["amount"],141800000000)
        self.assertEqual(rows["loan-1824"]["amount"],800000)
        self.assertEqual(rows["loan-1825"]["amount"],2000000)
        self.assertEqual(rows["loan-1890"]["measure"],"nominal_issued")
        self.assertEqual(rows["us-gr-1947"]["measure"],"allocated")
        self.assertEqual(rows["stabilization-loan-1927"]["amount"],9000000)
        self.assertEqual(rows["stabilization-allocation-1927"]["measure"],"planned_allocation")
        self.assertEqual(rows["us-debt-proposal-1927"]["measure"],"proposed")
        self.assertEqual(rows["imf-1945"]["start"],"1945-12-27")
        self.assertEqual(rows["icsid-force-1969"]["start"],"1969-05-21")
        self.assertEqual(rows["ibrd-education-iv-1978"]["measure"],"approved_principal")
        self.assertEqual(rows["ibrd-education-iv-1978"]["amount"],60000000)
        self.assertEqual(rows["gatt-1950"]["start"],"1950-03-01")
        self.assertEqual(rows["coe-notification-1969"]["predicate"],"withdrawal_notification")
        self.assertEqual(rows["coe-withdrawal-1970"]["start"],"1970-12-31")
        self.assertEqual(rows["echr-denunciation-1970"]["start"],"1970-06-13")
        self.assertEqual(rows["echr-ratification-1974"]["start"],"1974-11-28")
if __name__=="__main__": unittest.main()
