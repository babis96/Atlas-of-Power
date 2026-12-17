import unittest
from candidate import group_claims

class Tests(unittest.TestCase):
    def test_contract(self):
        a={"claim_id":"c","value":1}; b={"claim_id":"c","value":2}
        self.assertEqual(group_claims([a,b]),{"c":[a,b]})
        self.assertEqual(group_claims([]),{})

if __name__ == "__main__":
    unittest.main()
