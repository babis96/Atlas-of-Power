import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import engine

class Tests(unittest.TestCase):
    def test_repair_model_rotation(self):
        from model_router import rank_for_task
        models = ["a", "b", "c"]
        state = {"events": [{"task": "T", "model": "a"},
                            {"task": "T", "model": "b"},
                            {"task": "other", "model": "c"}],
                 "repairs": {"T": {"model": "b"}}}
        self.assertEqual(rank_for_task(models, state, "T"), ["c", "a", "b"])
        self.assertEqual(rank_for_task(["b"], state, "T"), ["b"])
        self.assertEqual(rank_for_task(models, state, "new"), models)

    def test_plan_alternates_and_resumes_from_ledger(self):
        from task_planner import plan
        from event_ledger import append_event
        backlog = [{"id": name} for name in ("a", "b", "c", "d", "e")]
        state = {"accepted": {"e": {}}, "repairs": {"a": {"source": "a"}, "c": {"source": "c"}}}
        append_event(state, {"task": "a", "role": "repair", "at": "2026-01-02"})
        state["events"] = [{"task": "d", "at": "2026-01-01"}]
        self.assertEqual([task["id"] for task in plan(backlog, state)], ["b", "c", "d", "a"])
        append_event(state, {"task": "b", "at": "2026-01-03"})
        self.assertEqual(plan(backlog, state)[0]["id"], "c")

    def test_cross_model_repair_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text(json.dumps([{"id": "IAI-001", "spec": "synthetic"}]))
            (root / "checkpoint.json").write_text("{}")
            models = ["qwen/a:free", "nvidia/b:free"]
            prompts = []
            def fake(url, key=None, payload=None):
                if payload is None:
                    return {"data": [{"id": m, "pricing": {"prompt": "0", "completion": "0"}} for m in models]}
                prompts.append(payload)
                return {"choices": [{"finish_reason": "stop", "message": {"content": "value = " + str(len(prompts))}}]}
            def tester(code, tid, root):
                if code.strip() == "value = 1":
                    raise engine.AcceptanceFailure(["Tests.test_value"])
                return code.strip() == "value = 2"
            for _ in range(2):
                engine.run(root, {"ATLAS_AI_LIVE": "1"}, fake, tester)
            state = json.loads((root / "checkpoint.json").read_text())
            receipt = state["accepted"]["IAI-001"]
            self.assertNotEqual(prompts[0]["model"], prompts[1]["model"])
            self.assertEqual(receipt["repaired_from_model"], prompts[0]["model"])
            self.assertEqual(receipt["model"], prompts[1]["model"])
            self.assertIn("Tests.test_value", prompts[1]["messages"][1]["content"])
            self.assertIn("value = 1", prompts[1]["messages"][1]["content"])
            self.assertEqual(len(state["calls"]["kilo"]), 2)
            from productivity import report
            self.assertEqual(report(root)["cross_model_repair_passes"], 1)

    def test_select_free(self):
        def item(name, price): return {"id":name,"pricing":{"prompt":price,"completion":"0"}}
        self.assertEqual(engine.select_free({"data":[item("qwen/test:free","0"),item("qwen/paid:free","1"),item("qwen/no-tag","0"),item("openai/test:free","0"),{"id":"qwen/no-prices:free"}]}), ["qwen/test:free"])

    def test_all_price_fields(self):
        self.assertEqual(engine.select_free({"data":[{"id":"qwen/x:free","pricing":{"prompt":"0","completion":"0","request":"0.001"}}]}), [])

    def test_eligibility(self):
        now=dt.datetime(2026,12,17,tzinfo=dt.timezone.utc)
        self.assertTrue(engine.eligible("kilo",{}, {},now))
        self.assertFalse(engine.eligible("openrouter",{}, {},now))
        self.assertFalse(engine.eligible("groq",{}, {"ATLAS_GROQ_KEY":"key"},now))
        self.assertTrue(engine.eligible("groq",{}, {"ATLAS_GROQ_KEY":"key","ATLAS_GROQ_FREE_UNTIL":"2026-12-20"},now))
        self.assertFalse(engine.eligible("groq",{}, {"ATLAS_GROQ_KEY":"key","ATLAS_GROQ_FREE_UNTIL":"2027-12-20"},now))
        self.assertFalse(engine.eligible("kilo",{"calls":{"kilo":[now.timestamp()]*6}}, {},now))
        self.assertFalse(engine.eligible("kilo",{"cooldown":{"kilo":now.timestamp()+1}}, {},now))

    def test_validate(self):
        self.assertEqual(engine.validate("def f():\n    return 1"),"def f():\n    return 1\n")
        for code in ("import os", "from .x import y", "open('x')", "x.__class__", "import subprocess", "eval('1')", "def !!!"):
            with self.subTest(code=code), self.assertRaises(engine.Stop):
                engine.validate(code)

    def test_run_checkpoint_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"candidates").mkdir()
            (root/"backlog.json").write_text(json.dumps([{"id":"IAI-001","spec":"synthetic"}]))
            (root/"checkpoint.json").write_text("{}")
            calls=[]
            def fake(url,key=None,payload=None):
                calls.append((url,payload))
                if payload is None: return {"data":[{"id":"qwen/test:free","pricing":{"prompt":"0","completion":"0"}}]}
                self.assertEqual(payload["model"],"qwen/test:free")
                self.assertIsNone(key)
                return {"choices":[{"finish_reason":"stop","message":{"content":"def f():\n    return 1"}}]}
            self.assertEqual(engine.run(root,{},fake),"disabled")
            self.assertEqual(calls,[])
            engine.run(root,{"ATLAS_AI_LIVE":"1"},fake,lambda *a:True)
            state=json.loads((root/"checkpoint.json").read_text())
            self.assertEqual(state["accepted"]["IAI-001"]["qa"],"isolated-pass")
            self.assertTrue((root/"candidates/IAI-001.py.txt").exists())
            engine.run(root,{"ATLAS_AI_LIVE":"1"},fake,lambda *a:True)
            self.assertEqual(len(calls),2)

    def test_no_paid_fallback_and_rate_limit(self):
        import urllib.error
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"candidates").mkdir()
            (root/"backlog.json").write_text(json.dumps([{"id":"IAI-001","spec":"synthetic"}]))
            (root/"checkpoint.json").write_text("{}")
            def fake(url,key=None,payload=None):
                if payload is None: return {"data":[{"id":"qwen/test:free","pricing":{"prompt":"0","completion":"0"}}]}
                raise urllib.error.HTTPError(url,429,"",{},None)
            engine.run(root,{"ATLAS_AI_LIVE":"1"},fake,lambda *a:True)
            state=json.loads((root/"checkpoint.json").read_text())
            self.assertIn("kilo",state["cooldown"])
            self.assertFalse(state.get("accepted"))
            self.assertEqual(len(state["calls"]["kilo"]),1)
            self.assertEqual(state["events"][0]["status"],"http-429")

    def test_qa_failure_no_candidate(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"candidates").mkdir()
            (root/"backlog.json").write_text(json.dumps([{"id":"IAI-001","spec":"synthetic"}]))
            (root/"checkpoint.json").write_text("{}")
            def fake(url,key=None,payload=None):
                if payload is None: return {"data":[{"id":"qwen/test:free","pricing":{"prompt":"0","completion":"0"}}]}
                return {"choices":[{"finish_reason":"stop","message":{"content":"def f():\n    return 1"}}]}
            engine.run(root,{"ATLAS_AI_LIVE":"1"},fake,lambda *a:False)
            self.assertFalse(list((root/"candidates").iterdir()))

    def test_finish_reason_diagnostic_and_budget(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text(json.dumps([
                {"id": "IAI-001", "spec": "synthetic"},
                {"id": "IAI-002", "spec": "synthetic"},
            ]))
            (root / "checkpoint.json").write_text("{}")
            def fake(url, key=None, payload=None):
                if payload is None:
                    return {"data":[{"id":"qwen/test:free","pricing":{"prompt":"0","completion":"0"}}]}
                self.assertEqual(payload["max_tokens"], 4096)
                return {"choices":[{"finish_reason":"length","message":{"content":"partial"}}]}
            engine.run(root, {"ATLAS_AI_LIVE":"1"}, fake, lambda *a:True)
            state = json.loads((root / "checkpoint.json").read_text())
            self.assertEqual(len(state["calls"]["kilo"]), 2)
            self.assertFalse(state.get("cooldown"))
            self.assertEqual(state["events"][0]["status"], "finish-length")
            self.assertEqual(state["events"][0]["model"], "qwen/test:free")
            self.assertFalse(state.get("accepted"))

    def test_provider_error_not_candidate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text(json.dumps([{"id":"IAI-001","spec":"synthetic"}]))
            (root / "checkpoint.json").write_text("{}")
            def fake(url, key=None, payload=None):
                if payload is None:
                    return {"data":[{"id":"qwen/test:free","pricing":{"prompt":"0","completion":"0"}}]}
                return {"error":{"message":"untrusted response"}}
            engine.run(root, {"ATLAS_AI_LIVE":"1"}, fake, lambda *a:True)
            state = json.loads((root / "checkpoint.json").read_text())
            self.assertIn("kilo", state["cooldown"])
            self.assertEqual(state["events"][0]["status"], "provider-response-error")

    def test_local_only_never_calls_cloud(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "candidates").mkdir()
            (root / "backlog.json").write_text(json.dumps([{"id":"IAI-001","spec":"synthetic"}]))
            (root / "checkpoint.json").write_text("{}")
            def fake(url, key=None, payload=None):
                self.assertEqual(url, "http://127.0.0.1:17991/v1/chat/completions")
                self.assertIsNone(key)
                self.assertEqual(payload["max_tokens"], 1024)
                return {"choices":[{"finish_reason":"stop","message":{"content":"def f():\n    return 1"}}]}
            engine.run(root, {"ATLAS_AI_LIVE":"1","ATLAS_LOCAL_ONLY":"1"}, fake, lambda *a:True)
            state = json.loads((root / "checkpoint.json").read_text())
            self.assertEqual(state["accepted"]["IAI-001"]["provider"],"local")
            self.assertEqual(list(state["calls"]), ["local"])

    def test_extract_single_fence(self):
        self.assertEqual(engine.validate("Here is code:\n```python\ndef f():\n    return 1\n```"), "def f():\n    return 1\n")
        with self.assertRaises(engine.Stop):
            engine.validate("```python\nx=1\n```\n```python\ny=2\n```")

if __name__ == "__main__": unittest.main()
