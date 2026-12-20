"""Regression tests for bounded, trusted feedback after a real QA failure."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import engine


class ContractCaseHintTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "acceptance").mkdir()
        self.task = "IAI-006"
        fixture = self.task + ".py"
        self.path = self.root / "acceptance" / fixture
        self.source = (engine.ROOT / "acceptance" / fixture).read_bytes()
        self.path.write_bytes(self.source)

    def test_confirmed_input_failure_adds_only_trusted_text(self):
        calls = []
        def run(cmd, **kwargs):
            mount = cmd[cmd.index("--mount") + 1]
            fixture = Path(mount.split("src=", 1)[1].split(",dst", 1)[0]) / "acceptance.py"
            calls.append((fixture.read_bytes(), kwargs["timeout"]))
            self.assertEqual(kwargs["stdout"], subprocess.DEVNULL)
            self.assertEqual(kwargs["stderr"], subprocess.DEVNULL)
            self.assertIn("none", cmd)
            self.assertIn("--read-only", cmd)
            return subprocess.CompletedProcess(cmd, 7 if len(calls) == 3 else 1)
        with patch.object(engine.subprocess, "run", side_effect=run):
            with self.assertRaises(engine.AcceptanceFailure) as result:
                engine.diagnose("pass", self.task, self.root)
        self.assertEqual(result.exception.checks, ["Tests.test_contract"])
        self.assertEqual(result.exception.case_hint, "year_bucket(True) must raise ValueError.")
        self.assertEqual(calls[:2], [(self.source, 45)] * 2)
        self.assertIn(b"year_bucket(*(True,))", calls[2][0])
        self.assertEqual(calls[2][1], 10)
        self.assertEqual(self.path.read_bytes(), self.source)

    def test_success_and_primary_infrastructure_error_never_probe(self):
        for rc in (0, 125):
            with self.subTest(rc=rc), patch.object(engine.subprocess, "run",
                    return_value=subprocess.CompletedProcess([], rc)) as invoke:
                if rc == 0:
                    self.assertTrue(engine.diagnose("pass", self.task, self.root))
                else:
                    with self.assertRaisesRegex(engine.Stop, "^qa-infrastructure-error$"):
                        engine.diagnose("pass", self.task, self.root)
                self.assertEqual(invoke.call_count, 1)

    def test_probe_pass_import_failure_or_infrastructure_yields_no_hint(self):
        for rc in (0, 1, 125):
            with self.subTest(rc=rc), patch.object(engine.subprocess, "run",
                    side_effect=[subprocess.CompletedProcess([], code) for code in (1, 1, rc)]):
                with self.assertRaises(engine.AcceptanceFailure) as result:
                    engine.diagnose("pass", self.task, self.root)
                self.assertIsNone(result.exception.case_hint)

    def test_fixture_change_disables_probe(self):
        self.path.write_bytes(self.source + b"\n")
        with patch.object(engine.subprocess, "run",
                return_value=subprocess.CompletedProcess([], 1)) as invoke:
            with self.assertRaises(engine.AcceptanceFailure) as result:
                engine.diagnose("pass", self.task, self.root)
        self.assertIsNone(result.exception.case_hint)
        self.assertEqual(invoke.call_count, 2)

    def test_confirmed_hint_reaches_next_local_prompt(self):
        import json
        (self.root / "candidates").mkdir()
        (self.root / "backlog.json").write_text('[{"id":"IAI-006","spec":"synthetic"}]')
        (self.root / "checkpoint.json").write_text("{}")
        payloads = []
        def infer(url, key, payload):
            payloads.append(payload)
            return {"choices": [{"finish_reason": "stop",
                                 "message": {"content": "value = 1"}}]}
        hint = engine.CONTRACT_PROBES[self.task][3]
        def tester(*args):
            raise engine.AcceptanceFailure(["Tests.test_contract"], hint)
        env = {"ATLAS_AI_LIVE": "1", "ATLAS_LOCAL_ONLY": "1"}
        engine.run(self.root, env, infer, tester)
        engine.run(self.root, env, infer, tester)
        self.assertNotIn(hint, payloads[0]["messages"][1]["content"])
        self.assertIn("Verified failing input: " + hint, payloads[1]["messages"][1]["content"])
        self.path.write_bytes(self.source + b"\n")
        engine.run(self.root, env, infer, tester)
        self.assertNotIn(hint, payloads[2]["messages"][1]["content"])
        self.assertIn("Tests.test_contract", payloads[2]["messages"][1]["content"])
        state = json.loads((self.root / "checkpoint.json").read_text())
        self.assertEqual(len(state["calls"]["local"]), 3)
        self.assertFalse(state.get("accepted"))

    def test_repair_hint_requires_matching_check_text_and_fixture(self):
        hint = engine.CONTRACT_PROBES[self.task][3]
        repair = {"checks": ["Tests.test_contract"], "failed_case_hint": hint}
        self.assertEqual(engine.current_repair_hint(self.task, self.root, repair), hint)
        self.assertIsNone(engine.current_repair_hint(
            self.task, self.root, {**repair, "checks": ["Tests.test_other"]}))
        self.assertIsNone(engine.current_repair_hint(
            self.task, self.root, {**repair, "failed_case_hint": "untrusted note"}))
        self.path.unlink()
        self.assertIsNone(engine.current_repair_hint(self.task, self.root, repair))

    def test_all_probes_match_frozen_fixtures(self):
        from hashlib import sha256
        for task, (digest, function, args, hint) in engine.CONTRACT_PROBES.items():
            source = (engine.ROOT / "acceptance" / (task + ".py")).read_bytes()
            self.assertEqual(sha256(source).hexdigest(), digest)
            self.assertIn(function.encode(), source)
