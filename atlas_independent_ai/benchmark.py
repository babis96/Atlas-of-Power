"""Fixed, non-executing local inference benchmark; no cloud requests."""
import json
import time
import urllib.request

TASKS = (
    ("arithmetic", "Return only the integer: 17 * 23", "391"),
    ("interval", "Return only YES or NO: do inclusive intervals [1900,1910] and [1910,1920] overlap?", "YES"),
    ("dedup", "Return only a JSON array of unique integers in ascending order: [3,1,3,2,1]", [1,2,3]),
)

def score(answer, expected):
    if isinstance(expected, list):
        try:
            return json.loads(answer) == expected
        except ValueError:
            return False
    return answer.strip() == expected

def benchmark(model, root=None):
    from engine import ROOT, eligible, now, save
    root = ROOT if root is None else root
    path = root / "checkpoint.json"
    state = json.loads(path.read_text())
    env = {"ATLAS_LOCAL_ONLY":"1"}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for task, prompt, expected in TASKS:
        if any(r["model"] == model and r["task"] == task and r["suite"] == "atlas-fixed-v1" for r in state.get("benchmarks", [])):
            continue
        instant = now()
        if not eligible("local", state, env, instant):
            break
        state.setdefault("calls", {}).setdefault("local", []).append(instant.timestamp())
        save(path, state)
        start = time.monotonic()
        row = {"suite":"atlas-fixed-v1","model":model,"task":task}
        try:
            body = json.dumps({"model":model,"messages":[{"role":"user","content":prompt}],"temperature":0,"seed":42,"max_tokens":64}).encode()
            req = urllib.request.Request("http://127.0.0.1:17991/v1/chat/completions",data=body,headers={"Content-Type":"application/json"})
            with opener.open(req,timeout=90) as response:
                data = json.loads(response.read(1000000))
            row["pass"] = score(data["choices"][0]["message"]["content"],expected)
            row["tokens"] = data.get("usage",{}).get("completion_tokens")
            row["tokens_per_second"] = data.get("timings",{}).get("predicted_per_second")
        except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
            row.update({"pass":False,"error":type(exc).__name__})
        row["seconds"] = round(time.monotonic()-start,3)
        row["at"] = instant.isoformat()
        state.setdefault("benchmarks", []).append(row)
        save(path, state)
        print("ATLAS_BENCHMARK "+json.dumps(row,sort_keys=True),flush=True)
