import unittest
from candidate import candidate_key
class Acceptance(unittest.TestCase):
    def test_separation(self):
        self.assertNotEqual(candidate_key("person","atlas"),candidate_key("organization","atlas"))
        self.assertEqual(candidate_key("person","Άννα"),("person","Άννα"))
    def test_invalid(self):
        for args in [("entity","x"), ("person"," "), ("organization",None)]:
            with self.assertRaises(ValueError): candidate_key(*args)
if __name__ == "__main__": unittest.main()
