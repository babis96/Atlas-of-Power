import unittest
from atlas_ibrd import reconcile


class LoanTests(unittest.TestCase):
    def setUp(self):
        self.x=dict(loan_number='x',project_id='p',original_principal_amount=10,
                    disbursed_amount=9.9,cancelled_amount=0.1,board_approval_date='14-Mar-1968',
                    agreement_signing_date='18-Mar-1968')
        self.p=dict(id='p',currency='USD',approval_date='1968-03-18',reported_amounts={'ibrdcommamt':10})
        self.loans=[dict(id='x',original=self.x)]

    def test_signature(self):
        result=reconcile(self.loans,[self.p])[0]
        self.assertEqual(len(result[-1]),1)
        self.assertIn('υπογραφή',result[-1][0])
        self.assertEqual(result[3],'1968-03-14')

    def test_discrepancies(self):
        self.x['cancelled_amount']=0
        self.p['reported_amounts']['ibrdcommamt']=11
        self.assertEqual(len(reconcile(self.loans,[self.p])[0][-1]),3)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            reconcile(self.loans,[self.p,self.p])
