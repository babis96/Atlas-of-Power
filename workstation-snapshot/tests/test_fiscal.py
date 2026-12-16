import unittest
from decimal import Decimal
from atlas_fiscal import balance


class FiscalTests(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(balance({'GR4E_A':100,'GR4F_A':12}),(None,None))

    def test_zero(self):
        self.assertEqual(balance({'GR4A_A':0,'GR4E_A':100,'GR4F_A':12}),(-100,None))

    def test_1893(self):
        diff,ratio=balance(dict(GR4A_A=Decimal('96723.4'),GR4E_A=Decimal('97016.2'),GR4F_A=Decimal('25973.7')))
        self.assertEqual(diff,Decimal('-292.8'))
        self.assertEqual(round(ratio,2),Decimal('26.85'))
