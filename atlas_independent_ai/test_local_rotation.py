import unittest
from datetime import datetime, timezone
from autonomous_repair import available_models, MODELS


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
