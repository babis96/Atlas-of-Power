"""Verify the reviewed Qwen-to-Codex interval repair against the worker's own QA."""
import hashlib
import json
from engine import ROOT, diagnose, save, validate


def main():
    task = "IAI-004"
    path = ROOT / "checkpoint.json"
    state = json.loads(path.read_text())
    if task in state.get("accepted", {}):
        return
    original = state["repairs"][task]["source"]
    author = "qwen2.5-coder-7b-instruct-q4_k_m"
    history = [e for e in state["events"] if e.get("task") == task and e.get("status") == "candidate-failed-isolated-qa"]
    if not history or history[-1].get("model") != author:
        raise ValueError("Original model could not be verified")
    code = validate((ROOT / "handoffs" / (task + ".py.txt")).read_text())
    if original.replace("isinstance(i, int)", "type(i) is int").strip() != code.strip():
        raise ValueError("Original source has changed")
    diagnose(code, task)
    digest = hashlib.sha256(code.encode()).hexdigest()
    (ROOT / "candidates" / (task + ".py.txt")).write_text(code)
    state.setdefault("accepted", {})[task] = dict(model="Codex", provider="interactive-session",
        repaired_from_model=author, qa="isolated-pass", sha256=digest)
    del state["repairs"][task]
    state.setdefault("feedback", {})[task] = "candidate-pass"
    save(path, state)
    print(task, author, "-> Codex isolated-pass", digest)


if __name__ == "__main__":
    main()
