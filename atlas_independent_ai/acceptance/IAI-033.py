import copy
import unittest
from candidate import summarize_attempts as f


class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(f({}, 'A'), {})
        e = {'a': {'task':'A','model':'m','status':'candidate-pass'}, 'b': {'task':'A','model':'m','status':'candidate-failed-isolated-qa'}, 'c': {'task':'A','model':'n','status':'finish-length'}, 'd': {'task':'B','model':'m','status':'candidate-pass'}, 'e': {'task':'A','status':'candidate-pass'}, 'f': {'task':'A','model':'x','status':'unapproved-import'}, 'g': {'task':'A','model':'','status':'finish-length'}}
        e['h'] = dict(e['b'])
        before = copy.deepcopy(e)
        self.assertEqual(f(e, 'A'), {'m': {'passed':1,'failed':2,'truncated':0},'n': {'passed':0,'failed':0,'truncated':1}})
        self.assertEqual(e, before)


if __name__ == "__main__":
    unittest.main()
