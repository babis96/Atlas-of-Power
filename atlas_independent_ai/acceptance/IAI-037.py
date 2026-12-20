import unittest
from candidate import audit_sources as f


class Tests(unittest.TestCase):
    def test_contract(self):
        d = {'sources':{'k':'value'},'records':[{'id':'z','source_refs':['k','b','b']},{'id':'a','source_refs':['z','b']}]}
        self.assertEqual(f(d, []), [('a','b'),('a','z'),('z','b')])
        self.assertEqual(f({'sources':{},'records':[]}, []), [])


if __name__ == "__main__":
    unittest.main()
