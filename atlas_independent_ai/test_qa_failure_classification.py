import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import engine


class QAFailureClassificationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "acceptance").mkdir()
        (self.root / "acceptance/IAI-005.py").write_text(
            "class Tests:\n    def test_contract(self):\n        pass\n"
        )

    def test_docker_errors_are_not_failed_contracts(self):
        for rc in (125, 126, 127):
            with self.subTest(rc=rc), patch.object(engine.subprocess, "run",
                    return_value=subprocess.CompletedProcess([], rc)) as invoke:
                with self.assertRaisesRegex(engine.Stop, "^qa-infrastructure-error$"):
                    engine.diagnose("pass", "IAI-005", self.root)
                self.assertEqual(invoke.call_count, 1)

    def test_unavailable_runtime_and_timeout(self):
        for error, status in [(FileNotFoundError(), "qa-infrastructure-error"),
                              (subprocess.TimeoutExpired("docker", 45), "qa-timeout")]:
            with self.subTest(status=status), patch.object(engine.subprocess, "run",
                    side_effect=[error, subprocess.CompletedProcess([], 0)]):
                with self.assertRaisesRegex(engine.Stop, "^" + status + "$"):
                    engine.diagnose("pass", "IAI-005", self.root)

    def test_test_failure_still_reports_trusted_selector(self):
        with patch.object(engine.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaises(engine.AcceptanceFailure) as result:
                engine.diagnose("pass", "IAI-005", self.root)
            self.assertEqual(result.exception.checks, ["Tests.test_contract"])
