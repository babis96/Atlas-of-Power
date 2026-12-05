import unittest
from eie_catalogue import parse_index,normalize_url,reconcile,ROOT
class CatalogueTests(unittest.TestCase):
    def test_headings(self):
        html='<h3><a href="/α-β/">Α Β</a></h3><h3><a href="/α-β/">Α Β</a></h3><h3><a href="https://evil.example/γ/">Γ</a></h3><h2><a href="/δ/">Δ</a></h2>'
        self.assertEqual(len(parse_index(html)),1)
        self.assertEqual(parse_index(html)[0]["title"],"Α Β")
    def test_normalization(self):
        self.assertEqual(normalize_url("/Χούτας%20Στυλιανός/"),normalize_url("/Χούτας Στυλιανός"))
    def test_conflict(self):
        with self.assertRaises(ValueError):
            parse_index('<h3><a href="/α/">Α</a></h3><h3><a href="/α/">Β</a></h3>')
    def test_alias_and_manual_review_preserved(self):
        a={"url":ROOT+"a/","title":"Χούτας Στυλιανός"}
        b={"url":ROOT+"b/","title":"Other"}
        reconcile([a,b],{b["url"]:"b"},{"houtas_eie":{"url":ROOT+"old/"},"b":{"url":b["url"]}},
                  [{"url":b["url"],"graph_source_key":"b","review_status":"reviewed_public_facts"}])
        self.assertEqual(a["graph_source_key"],"houtas_eie")
        self.assertEqual(b["review_status"],"reviewed_public_facts")
if __name__=="__main__":
    unittest.main()
