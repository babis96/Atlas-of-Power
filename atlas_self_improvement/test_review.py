import unittest

from review import GATE_FAILURE, propose, replay


class ProposalTests(unittest.TestCase):
    def event(self, **kw):
        return dict({"run_id": "synthetic-run", "task": "SYN-001", "status": GATE_FAILURE, "candidate_sha256": "a" * 64,
                     "fixture_sha256": "b" * 64, "qa_revision_sha256": "c" * 64}, **kw)

    def test_exact_repeat_reuse_synthetic_control(self):
        events = [self.event(), self.event(), self.event(candidate_sha256="d" * 64)]
        self.assertEqual(replay(events), {
            "baseline_qa": 3, "shadow_qa": 2, "shadow_reused_negative": 1,
        })

    def test_scope_and_task_disagreement_prevent_reuse(self):
        for changed in [
            self.event(task="SYN-002"), self.event(run_id="other-run"), self.event(run_id=None), self.event(fixture_sha256="d" * 64),
            self.event(qa_revision_sha256="d" * 64), self.event(qa_revision_sha256=None),
            self.event(candidate_sha256="invalid"),
        ]:
            with self.subTest(event=changed):
                self.assertEqual(replay([self.event(), changed])["shadow_qa"], 2)

    def test_positive_and_infrastructure_outcomes_are_never_reused(self):
        for status in ("candidate-pass", "qa-timeout", "qa-infrastructure-error"):
            with self.subTest(status=status):
                self.assertEqual(replay([self.event(status=status), self.event()])["shadow_qa"], 2)
                self.assertEqual(replay([self.event(), self.event(status=status), self.event()])["shadow_qa"], 3)

    def test_reports_history_as_upper_bound_not_verified_savings(self):
        events = {str(i): self.event(qa_revision_sha256=None) for i in range(4)}
        result = propose({"event_ledger": events})
        self.assertEqual(result["historical_exact_repeats_upper_bound"], 3)
        self.assertEqual(result["within_scope_shadow_replay"]["shadow_reused_negative"], 0)

    def test_no_proposal_without_signal(self):
        self.assertIsNone(propose({"event_ledger": {"one": self.event()}}))
