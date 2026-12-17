import unittest
from model_router import rank_models, record_model

class RouterTests(unittest.TestCase):
    def test_routing(self):
        state = {}
        record_model(state, {"model":"a","status":"candidate-failed-isolated-qa"})
        record_model(state, {"model":"b","status":"candidate-pass"})
        self.assertEqual(rank_models(["a","b","c","b"],state),["b","c","a"])
        self.assertEqual(state["model_stats"]["b"]["passed"],1)
        record_model(state, {"status":"http-429"})
        self.assertEqual(len(state["model_stats"]),2)
