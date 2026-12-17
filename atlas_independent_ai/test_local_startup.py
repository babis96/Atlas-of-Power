import unittest
from unittest.mock import patch
import local_runner


class StartupTests(unittest.TestCase):
    @patch.dict("os.environ", {"ATLAS_HANDOFF": "1"})
    def test_pre_inference_failure_allows_another_model(self):
        with patch.object(local_runner, "main", side_effect=local_runner.ModelStartupFailure("load failed")):
            with self.assertRaises(SystemExit) as result:
                local_runner.entrypoint()
        self.assertEqual(result.exception.code, 74)

    @patch.dict("os.environ", {"ATLAS_HANDOFF": "1"})
    def test_other_errors_never_reuse_the_allowance(self):
        with patch.object(local_runner, "main", side_effect=RuntimeError("generation failed")):
            with self.assertRaises(RuntimeError):
                local_runner.entrypoint()
