import unittest
from candidate import run_project as f


class Tests(unittest.TestCase):
    def test_contract(self):
        calls = []
        def check(payload, files):
            calls.append((payload, files))
            return ['ok']
        profile = {'repository':'org/X','revision':'abc','input':'f.json','check':'audit'}
        a = {'project':'x','revision':'abc'}
        s = {'repository':'org/X','revision':'abc','path':'f.json','payload':{},'files':['a']}
        args = ({'x': profile}, 'x', a, s, {'audit':check})
        self.assertEqual(f(*args), ['ok'])
        for idx, patch in [(2,{'project':'y'}),(2,{'revision':'old'}),(3,{'repository':'org/Y'}),(3,{'revision':'old'}),(3,{'path':'g'}),(4,None)]:
            parts = list(args)
            parts[idx] = {} if patch is None else dict(parts[idx], **patch)
            with self.assertRaises(ValueError):
                f(*parts)
        self.assertEqual(calls, [({}, ['a'])])


if __name__ == "__main__":
    unittest.main()
