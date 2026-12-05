import unittest
from unittest.mock import patch
from eie_periods import match, period_url
class PeriodTests(unittest.TestCase):
    def test_exact_url_and_no_election_inference(self):
        rows=[{"url":f"https://example.org/{i}","title":str(i)} for i in range(120)]
        catalogue={"entries":rows[:110]}
        with patch("eie_periods.parse_index",return_value=rows):
            result=match("",catalogue,1946)
        self.assertEqual(len(result["matched"]),110)
        self.assertEqual(len(result["unmatched_linked_headings"]),10)
        self.assertTrue(all(x["entry_method"]=="unknown" for x in result["matched"]))
    def test_low_coverage_fails(self):
        with patch("eie_periods.parse_index",return_value=[]):
            with self.assertRaises(ValueError): match("",{"entries":[]},1946)
if __name__=="__main__": unittest.main()
