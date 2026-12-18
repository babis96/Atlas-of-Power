import unittest
from candidate import interval_relation

class Tests(unittest.TestCase):
    def test_bounds(self):
        for a,b,want in [((1,2),(2,2),"overlap"),((1,2),(3,4),"disjoint"),((None,2),(3,None),"disjoint"),((None,3),(2,4),"unknown"),((None,None),(None,None),"unknown")]:
            self.assertEqual(interval_relation(a,b),want)
            self.assertEqual(interval_relation(b,a),want)
    def test_invalid(self):
        with self.assertRaises(ValueError): interval_relation((3,1),(None,None))

if __name__ == "__main__":
    unittest.main()
