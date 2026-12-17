import ast
import json
import unittest
from engine import ROOT
from backlog_registry import reconcile

class InventoryTests(unittest.TestCase):
    def test_inventory(self):
        tasks = reconcile(ROOT, json.loads((ROOT / "backlog.json").read_text()))
        self.assertGreaterEqual(len(tasks), 30)
        self.assertEqual(len(tasks), len({t["id"] for t in tasks}))
        for task in tasks:
            with self.subTest(task=task["id"]):
                path = ROOT / "acceptance" / (task["id"] + ".py")
                tree = ast.parse(path.read_text(encoding="utf-8"))
                self.assertTrue(any(isinstance(n, ast.FunctionDef) and n.name.startswith("test_") for n in ast.walk(tree)))
