import unittest
from historical import discover, projection
from resolution import compare

class HistoricalTests(unittest.TestCase):
    def test_polytonic(self):
        text='Ὁ πρόεδρος Νικόλαος Δοκιμάκης.'
        hits=list(discover(text))
        self.assertTrue(any(x['surface']=='Νικόλαος Δοκιμάκης' for x in hits))
        for x in hits: self.assertEqual(text[x['start']:x['end']],x['surface'])
    def test_combining(self):
        s='Α\u0301βγ'; p,spans=projection(s)
        self.assertEqual(p,'Αβγ'); self.assertEqual(spans[0],(0,2))
    def test_unknown(self):
        self.assertTrue(any(x['surface']=='Αλέξανδρος Δοκιμόπουλος' for x in discover('Αλέξανδρος Δοκιμόπουλος')))
    def test_org(self):
        self.assertTrue(any(x['kind']=='organization' for x in discover('Τράπεζα της Ελλάδος')))
    def test_reverse(self):
        a=dict(kind='person',surface='Νίκος Παππάς')
        b=dict(kind='person',surface='Παππάς Νίκος')
        self.assertTrue(compare(a,b)['reversed_name']); self.assertFalse(compare(a,b)['merge'])
    def test_time(self):
        a=dict(kind='person',surface='Νίκος Παππάς',death_year=1900)
        b=dict(kind='person',surface='Νίκος Παππάς',active_year=1950)
        self.assertEqual(compare(a,b)['status'],'conflict')
    def test_kind(self):
        self.assertEqual(compare(dict(kind='person',surface='Α'),dict(kind='organization',surface='Α'))['status'],'incompatible_kind')
if __name__=='__main__': unittest.main()
