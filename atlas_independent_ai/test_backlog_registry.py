import json
import tempfile
import unittest
from pathlib import Path
from backlog_registry import reconcile

class RegistryTests(unittest.TestCase):
    def test_reconcile(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            task = {"id":"IAI-005","spec":"trusted spec"}
            (root/"trusted_specs.json").write_text(json.dumps([task]))
            with self.assertRaises(ValueError):
                reconcile(root, [])
            (root/"acceptance").mkdir()
            (root/"acceptance"/"IAI-005.py").write_text("# fixed")
            self.assertEqual(reconcile(root, []), [task])
            self.assertEqual(reconcile(root, [task]), [task])
            with self.assertRaises(ValueError):
                reconcile(root, [{"id":"IAI-005","spec":"changed"}])
