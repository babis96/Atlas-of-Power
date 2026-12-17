import unittest
from candidate import filter_source

class Tests(unittest.TestCase):
    def test_contract(self):
        a={"source_id":"A","id":1}; b={"source_id":"a","id":2}
        self.assertEqual(filter_source([b,a],"A"),[a])
        self.assertEqual(filter_source([],"A"),[])

if __name__ == "__main__":
    unittest.main()
