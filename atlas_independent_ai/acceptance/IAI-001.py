import unittest
from candidate import normalize_name
class Acceptance(unittest.TestCase):
    def test_greek(self):
        self.assertEqual(normalize_name("  Άννα\t Παππάς "), "αννα παππασ")
    def test_latin(self):
        self.assertEqual(normalize_name("Éléonore  O’Neil"), "eleonore o’neil")
    def test_type(self):
        with self.assertRaises(TypeError): normalize_name(None)
    def test_empty(self):
        self.assertEqual(normalize_name(" \n "), "")
if __name__ == "__main__": unittest.main()
