import unittest
from unittest.mock import patch
import atlas_usda as u


class Tables(unittest.TestCase):
    def test_cells(self):
        cells=dict(u.cells())
        self.assertEqual(len(cells),224)
        self.assertEqual(sum(v[0]=='<0.5' for v in cells.values()),8)
        self.assertFalse(any(k[1]=='1948' and k[2]=='Per capita consumption' for k in cells))
        self.assertFalse(any(k[1]=='1958' and k[2]=='Dried fruit' for k in cells))

    def test_intervals(self):
        cells=[(k,*v,'pdf',[]) for k,v in u.cells()]
        with patch.object(u,'audit',return_value=cells):
            years={1948:[]}
            overview=[]
            u.integrate(None,years,overview)
            self.assertFalse(overview)
            self.assertEqual(len(years[1948]),2)
            self.assertFalse(any(row[0]=='Βαμβάκι' for e in years[1948] for row in e['rows']))
            u.integrate(None,{y:[] for y in range(1935,1939)},overview)
            self.assertEqual(overview[0]['rows'][0][2],'2605')
