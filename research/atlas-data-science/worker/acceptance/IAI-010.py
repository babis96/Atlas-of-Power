import unittest
from candidate import visible_assessments

class Tests(unittest.TestCase):
    def test_as_of(self):
        rows = [dict(recorded_year=y, claim="x", assessment=v) for y,v in [(1950,"yes"),(1955,"no"),(1960,"unknown")]]
        self.assertEqual(visible_assessments(rows,1955),rows[:2])
        self.assertEqual(visible_assessments(rows,1940),[])
    def test_invalid(self):
        for row in [{}, {"recorded_year": True}, {"recorded_year": "1950"}]:
            with self.assertRaises(ValueError): visible_assessments([row],2000)
        with self.assertRaises(ValueError): visible_assessments([],False)

if __name__ == "__main__":
    unittest.main()
