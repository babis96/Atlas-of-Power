import unittest
from eie_catalogue import parse_index,normalize_url,ROOT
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
if __name__=="__main__":
    unittest.main()
