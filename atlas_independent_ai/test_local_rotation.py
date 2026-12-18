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

    def test_normal_model_rotation_uses_last_work_after_benchmarks_tie(self):
        from autonomous_repair import normal_variant
        instant = datetime(2026, 12, 18, 8, 30, tzinfo=timezone.utc)
        state = {"benchmarks": [{"model": model} for model in MODELS.values()], "event_ledger": {
            name: dict(at=instant.replace(minute=minute).isoformat(), model=MODELS[name],
                       provider="local", status="candidate-failed-isolated-qa")
            for name, minute in [("granite", 29), ("3b", 20), ("deepseek", 27), ("7b", 26)]
        }}
        self.assertEqual(normal_variant(state, instant), "3b")
        state["benchmarks"] = [row for row in state["benchmarks"] if row["model"] != MODELS["granite"]]
        self.assertEqual(normal_variant(state, instant), "granite")

    def test_normal_rotation_prefers_models_without_recent_truncation(self):
        from autonomous_repair import normal_variant
        instant = datetime(2026, 12, 18, 8, 30, tzinfo=timezone.utc)
        event = dict(at=instant.replace(minute=10).isoformat(), model=MODELS["deepseek"],
                     provider="local", status="finish-length")
        state = {"benchmarks": [{"model": model} for model in MODELS.values() if model != MODELS["deepseek"]],
                 "event_ledger": {"one": event}}
        self.assertEqual(normal_variant(state, instant), "deepseek")
        state["event_ledger"]["malformed"] = dict(event, at="not-a-time")
        self.assertEqual(normal_variant(state, instant), "deepseek")
        state["event_ledger"]["two"] = dict(event, task="different")
        self.assertNotEqual(normal_variant(state, instant), "deepseek")
        self.assertEqual(normal_variant(state, instant.replace(day=19)), "deepseek")
