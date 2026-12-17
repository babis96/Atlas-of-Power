import unittest
from candidate import conflicting_values

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(conflicting_values([{"claim_id":"a","value":"x"},{"claim_id":"a","value":"y"},{"claim_id":"b","value":"x"}]),["a"])
        self.assertEqual(conflicting_values([]),[])

if __name__ == "__main__":
    unittest.main()
