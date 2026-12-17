import unittest
from datetime import datetime, timezone
from autonomous_repair import available_models, rank_for_repairs, choices, MODELS


class RotationTests(unittest.TestCase):
    def test_second_local_truncation_excludes_model_until_expiry(self):
        instant = datetime(2026, 12, 18, tzinfo=timezone.utc)
        event = dict(at=instant.isoformat(), provider="local", status="finish-length", model=MODELS["deepseek"])
        state = {"event_ledger": {"one": event}}
        self.assertIn(event["model"], available_models(state, MODELS["7b"], instant))
        state["event_ledger"]["two"] = dict(event, task="different")
        available = available_models(state, MODELS["7b"], instant)
        self.assertNotIn(event["model"], available)
        self.assertNotIn(MODELS["7b"], available)
        self.assertIn(event["model"], available_models(state, MODELS["7b"], instant.replace(day=19)))

    def test_all_authors_contribute_to_routing(self):
        instant = datetime(2026, 12, 18, tzinfo=timezone.utc)
        repairs = [("IAI-005", MODELS["7b"]), ("IAI-006", MODELS["3b"])]
        ranked = rank_for_repairs({}, repairs, instant)
        self.assertEqual(set(ranked[:2]), {MODELS["granite"], MODELS["deepseek"]})
        self.assertEqual(set(ranked[2:]), {MODELS["3b"], MODELS["7b"]})
        self.assertEqual(ranked, rank_for_repairs({}, repairs[::-1], instant))

    def test_only_isolated_pass_stops_cohort(self):
        state = {"accepted": {"IAI-005": {"provider": "local", "model": "b", "repaired_from_model": "a"}},
                 "repairs": {"IAI-006": {"model": "a", "checks": []}}}
        self.assertEqual(choices(state), [("IAI-006", "a")])
        state["accepted"]["IAI-005"]["qa"] = "isolated-pass"
        self.assertEqual(choices(state), [])
