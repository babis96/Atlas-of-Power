import unittest
from audit_ekt import classify,key_from_url
class Audit(unittest.TestCase):
    def test_types(self):
        for types,expected in [(['Εφημερίδα'],'newspaper_candidate'),(['http://semantics.gr/authorities/ekt-item-types/efhmerida','Επίσημη έκδοση'],'official_publication_review'),(['Περιοδικό'],'periodical'),(['Απόκομμα εφημερίδας, περιοδικού'],'clipping'),(['http://semantics.gr/authorities/ekt-item-types/Newspaper-part'],'newspaper_part'),(['Φωτογραφία'],'non_press_or_unclassified')]:
            self.assertEqual(classify({'types':types}),expected)
    def test_exact_key(self):
        self.assertEqual(key_from_url('https://www.searchculture.gr/aggregator/edm/ELIA/000100-33_348606'),'ELIA/000100-33_348606')
        self.assertIsNone(key_from_url('https://example.com/aggregator/edm/ELIA/x'))
if __name__=='__main__': unittest.main()
