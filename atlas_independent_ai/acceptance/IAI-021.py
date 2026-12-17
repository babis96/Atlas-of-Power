import unittest
from candidate import group_by_kind

class Tests(unittest.TestCase):
    def test_contract(self):
        a={"kind":"person","id":"1"}; b={"kind":"organization","id":"2"}
        self.assertEqual(group_by_kind([b,a]),{"person":[a],"organization":[b]})
        with self.assertRaises(ValueError): group_by_kind([{"kind":"unknown"}])

if __name__ == "__main__":
    unittest.main()
