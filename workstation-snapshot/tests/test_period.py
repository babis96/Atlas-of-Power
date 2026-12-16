import unittest
from atlas_period import political,number


class PeriodTest(unittest.TestCase):
    def test_caretaker(self):
        rows=[(dict(cabinet_name='X',caretaker=1,cabinet_party=1,party_name_short='none'),{})]
        title,text=political(rows,False)
        self.assertIn('Υπηρεσιακή',title)
        self.assertNotIn('none',text)

    def test_opposition(self):
        rows=[(dict(cabinet_name='X',caretaker=0,cabinet_party=i,party_name_short=name),{})
              for i,name in [(0,'OUT'),(1,'IN')]]
        self.assertNotIn('OUT',political(rows,False)[1])

    def test_missing_share(self):
        rows=[(dict(election_type='ep',vote_share=None),{})]
        self.assertIn('Κατανομή',political(rows,True)[0])

    def test_numbers(self):
        self.assertEqual(number(10897.95),'10.897,95')
        self.assertEqual(number(0),'0')
