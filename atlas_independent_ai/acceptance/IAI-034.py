import copy
import unittest
from candidate import rank_eligible as f


class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(f([], {'paid': {'passed':100}}), [])
        names = ['b','a','z','b','c','d']
        counts = {'b':{'truncated':1},'a':{'passed':2},'c':{},'d':{'failed':1,'passed':2},'other':{'passed':99}}
        before = copy.deepcopy(counts)
        self.assertEqual(f(names, counts), ['a','z','c','d','b'])
        self.assertEqual(names, ['b','a','z','b','c','d'])
        self.assertEqual(counts, before)


if __name__ == "__main__":
    unittest.main()
