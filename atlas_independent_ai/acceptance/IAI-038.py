import unittest
from candidate import audit_node_entries as f


class Tests(unittest.TestCase):
    def test_contract(self):
        p = {'scripts':{'b':'node ./missing.js','a':'node q.mjs','c':'node ok.cjs','d':'other missing.js','e':'node q.mjs --extra','f':'node ../up.js','g':'node /abs.js','h':'node --flag.js','i':'node input.txt'}}
        self.assertEqual(f(p,['ok.cjs']), [('a','q.mjs'),('b','missing.js')])
        self.assertEqual(f({'scripts':{}},[]), [])

    def test_node_flag_is_not_an_entrypoint(self):
        self.assertEqual(f({'scripts': {'h': 'node --flag.js'}}, []), [])

    def test_non_javascript_input_is_not_an_entrypoint(self):
        self.assertEqual(f({'scripts': {'i': 'node input.txt'}}, []), [])

    def test_tracked_and_missing_entries(self):
        self.assertEqual(f({'scripts': {'a': 'node q.mjs', 'c': 'node ok.cjs'}}, ['ok.cjs']),
                         [('a', 'q.mjs')])


if __name__ == "__main__":
    unittest.main()
