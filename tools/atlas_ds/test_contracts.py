import sys
import unittest
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'workstation-snapshot'))
import atlas_ds_contracts as ds


class ContractTest(unittest.TestCase):
    def test_scoped_ids(self):
        same=lambda:ds.source_entity('historical','catalogue-a','12')
        self.assertEqual(same(),same())
        self.assertNotEqual(same(),ds.source_entity('historical','catalogue-b','12'))
        self.assertNotEqual(same(),ds.source_entity('synthetic','catalogue-a','12'))
        a=ds.source_version('historical','work-a','edition-1','a'*64)
        self.assertNotEqual(a,ds.source_version('historical','work-b','edition-1','a'*64))
        self.assertNotEqual(a,ds.source_version('historical','work-a','edition-2','a'*64))

    def test_intervals(self):
        d=date(1920,1,1)
        point=ds.HistoricalInterval(d,d)
        self.assertTrue(point.overlaps(point))
        self.assertIsNone(point.overlaps(ds.HistoricalInterval(None,None)))
        self.assertTrue(point.overlaps(ds.HistoricalInterval(None,d,open_start=True)))
        self.assertFalse(point.overlaps(ds.HistoricalInterval(date(1930,1,1),None)))

    def test_late_review(self):
        ledger=[dict(seq=1,recorded='2020-01-01T10:00:00Z',status='candidate'),
                dict(seq=2,recorded='2021-01-01T10:00:00Z',status='approved')]
        self.assertIsNone(ds.assessment_at(ledger,'2019-01-01T00:00:00Z'))
        self.assertEqual(ds.assessment_at(ledger,'2020-01-01T12:00:00+02:00')['status'],'candidate')

    def test_amount(self):
        for raw in ('0','0.00','-512345678901234567890.000001'):
            self.assertEqual(format(ds.decimal_value(raw),'f'),raw)
        self.assertIsNone(ds.decimal_value(None))
        with self.assertRaises(ValueError):
            ds.decimal_value(1.3)
