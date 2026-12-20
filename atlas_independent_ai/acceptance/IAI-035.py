import copy
import unittest
from candidate import next_worker_action as f


class Tests(unittest.TestCase):
    def test_contract(self):
        for args, expected in [
            ((True,['x'],[],None),('complete',None)),
            ((False,['x'],['a'],None),('wait-prerequisites',None)),
            ((False,[],[],'a'),('wait-capacity',None)),
            ((False,[],['b','a'],None),('generate','b')),
            ((False,[],['b','a','c'],'b'),('repair','a')),
            ((False,[],['b','a'],'c'),('repair','b')),
            ((False,[],['a'],'a'),('wait-alternate',None))]:
            before = copy.deepcopy(args)
            with self.subTest(args=args):
                self.assertEqual(f(*args), expected)
                self.assertEqual(args, before)


if __name__ == "__main__":
    unittest.main()
