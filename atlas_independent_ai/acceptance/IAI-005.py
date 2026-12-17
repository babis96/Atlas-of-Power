import unittest
from candidate import unique_ordered

class Tests(unittest.TestCase):
    def test_contract(self):
        self.assertEqual(unique_ordered(["α","β","α","Α"]),["α","β","Α"])
        self.assertEqual(unique_ordered([]),[])
        with self.assertRaises(ValueError): unique_ordered(["α",1])
        with self.assertRaises(ValueError): unique_ordered("abc")

if __name__ == "__main__":
    unittest.main()
