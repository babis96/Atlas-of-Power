import unittest
from benchmark import score, TASKS
class BenchmarkTests(unittest.TestCase):
    def test_fixed_answers(self):
        self.assertEqual(len(TASKS),3)
        self.assertTrue(score("391", "391"))
        self.assertFalse(score("answer: 391", "391"))
        self.assertTrue(score("[1,2,3]", [1,2,3]))
        self.assertFalse(score("[3,2,1]", [1,2,3]))
        self.assertFalse(score("invalid", [1,2,3]))
