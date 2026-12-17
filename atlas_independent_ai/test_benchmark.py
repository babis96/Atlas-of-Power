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

    def test_coding_gate(self):
        from unittest.mock import patch
        from benchmark import coding_score
        from pathlib import Path
        with patch("engine.qa", return_value=True) as qa:
            self.assertTrue(coding_score("def f(): return 1", "IAI-004", Path(".")))
            qa.assert_called_once()
        with patch("engine.qa") as qa:
            self.assertFalse(coding_score("import os", "IAI-004", Path(".")))
            qa.assert_not_called()
