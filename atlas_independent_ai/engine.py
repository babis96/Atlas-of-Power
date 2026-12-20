"""Bounded free-only Atlas candidate worker. No model-controlled commands."""
import ast
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent
BRANCH = "atlas-independent-ai-engine"
PROVIDERS = {
    "kilo": ("https://ai-gateway.kilo.ai/api/v1", None, 6),
    "openrouter": ("https://openrouter.ai/api/v1", "ATLAS_OPENROUTER_KEY", 6),
    "groq": ("https://api.groq.com/openai/v1", "ATLAS_GROQ_KEY", 6),
    "zai": ("https://api.z.ai/api/paas/v4", "ATLAS_ZAI_KEY", 3),
    "local": ("http://127.0.0.1:17991/v1", None, 24),
}
FAMILIES = ("qwen/", "deepseek/", "minimax/", "z-ai/", "moonshotai/", "mistralai/", "google/", "meta-llama/", "nvidia/", "allenai/",
            "ibm-granite/", "nousresearch/", "arcee-ai/", "cohere/", "tiiuae/", "stepfun/")
MAX_SOURCE = 12000
REPAIR_SOURCE_CHARS = 3000
MAX_RUN = 3
MAX_OUTPUT_TOKENS = 4096

class Stop(Exception):
    def __init__(self, status, model=None):
        super().__init__(status)
        self.model = model

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def request(url, key=None, payload=None):
    headers = {"Accept": "application/json", "User-Agent": "AtlasIndependentAI/0.1"}
    if key:
        headers["Authorization"] = "Bearer " + key
    data = None
    if payload is not None:
        data = json.dumps(payload).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    handlers = [NoRedirect()]
    if url.startswith("http://127.0.0.1:17991/"):
        handlers.append(urllib.request.ProxyHandler({}))
    with urllib.request.build_opener(*handlers).open(req, timeout=240 if url.startswith("http://127.0.0.1:17991/") else 100) as response:
        raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise Stop("response-too-large")
        return json.loads(raw)

def select_free(catalog):
    """Only explicit free variants with published zero monetary prices."""
    identities = []
    for item in catalog.get("data", []):
        model = item.get("id", "")
        p = item.get("pricing", {})
        if not isinstance(model, str) or not model.endswith(":free") or not model.startswith(FAMILIES):
            continue
        if not isinstance(p, dict) or not {"prompt", "completion"} <= p.keys():
            continue
        try:
            if all(float(v) == 0 for v in p.values()):
                identities.append(model)
        except (ValueError, TypeError):
            continue
    return sorted(identities, key=lambda x: ("qwen" not in x, "code" not in x, x))

def now():
    return dt.datetime.now(dt.timezone.utc)

def eligible(name, state, env, instant):
    _, keyname, cap = PROVIDERS[name]
    local_only = env.get("ATLAS_LOCAL_ONLY") == "1"
    if (name == "local") != local_only:
        return False
    if keyname and not env.get(keyname):
        return False
    if name in ("groq", "zai"):
        # Billing tier cannot be independently read by these API keys.
        # Require time-limited owner confirmation of a free, unfunded account.
        try:
            expiry = dt.date.fromisoformat(env.get("ATLAS_" + name.upper() + "_FREE_UNTIL", ""))
        except ValueError:
            return False
        if not instant.date() <= expiry <= instant.date() + dt.timedelta(days=30):
            return False
    if name == "local":
        return instant.timestamp() >= state.get("cooldown", {}).get(name, 0)
    calls = state.get("calls", {}).get(name, [])
    recent = [t for t in calls if instant.timestamp() - t < 86400]
    return len(recent) < cap and instant.timestamp() >= state.get("cooldown", {}).get(name, 0)

def save(path, state):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)

def infer(name, task, feedback, state, state_path, env=os.environ, transport=request, *, diversify=False):
    base, keyname, _ = PROVIDERS[name]
    key = env.get(keyname) if keyname else None
    if name in ("kilo", "openrouter"):
        options = select_free(transport(base + "/models", key))
        if not options:
            raise Stop("no-zero-price-variant")
        # Prefer available models that have not repeatedly exhausted their
        # response budgets on recent tasks. This does not reset provider quotas.
        recent_failures = {}
        for event in state.get("events", []):
            if event.get("provider") != name or event.get("status") != "finish-length":
                continue
            try:
                age = (now() - dt.datetime.fromisoformat(event["at"])).total_seconds()
            except (KeyError, ValueError, TypeError):
                continue
            if 0 <= age < 86400:
                failed_model = event.get("model")
                recent_failures[failed_model] = recent_failures.get(failed_model, 0) + 1
        options = [option for option in options if recent_failures.get(option, 0) < 2]
        if not options:
            raise Stop("all-free-models-repeatedly-truncated")
        from model_router import rank_for_task
        model = rank_for_task(options, state, task["id"])[0]
    else:
        model = {"groq": "qwen/qwen3.8-27b", "zai": "glm-4.5-flash",
                 "local": {"3b":"qwen2.5-coder-3b-instruct-q4_k_m","7b":"qwen2.5-coder-7b-instruct-q4_k_m","deepseek":"deepseek-coder-1.3b-instruct-q4_k_m","granite":"granite-3.3-2b-instruct-q4_k_m"}[env.get("ATLAS_LOCAL_MODEL", "7b")]}[name]
    # Account-scoped rolling reservation; each failure consumes a slot.
    instant = now().timestamp()
    calls = state.setdefault("calls", {}).setdefault(name, [])
    calls[:] = [t for t in calls if instant - t < 86400]
    calls.append(instant)
    save(state_path, state)
    payload = {
        "model": model, "messages": [
            {"role": "system", "content": "Write one standalone standard-library Python module. Return ONLY Python source, no markdown. No network, files, shell, dynamic execution, or third-party imports. Use synthetic data only. Do not edit tests. Atlas: separate people and organizations; source claims are not canonical facts; preserve provenance and uncertainty."},
            {"role": "user", "content": task["spec"] + "\nPrevious result: " + feedback},
        ], "max_tokens": MAX_OUTPUT_TOKENS, "temperature": 0.1, "stream": False,
    }
    if name == "local":
        payload["max_tokens"] = 1024
        payload["messages"][0]["content"] += (
            " Allowed imports only: " + ", ".join(sorted(ALLOWED_IMPORTS)) + "."
        )
        if diversify:
            payload["temperature"] = 0.35
        # These are owner-authored synthetic fixtures, never historical records.
        acceptance = state_path.parent / "acceptance" / (task["id"] + ".py")
        if acceptance.is_file():
            payload["messages"][1]["content"] += "\nReturn only the implementation, not explanations or tests. Keep it short. Your module must satisfy these fixed tests:\n" + acceptance.read_text(encoding="utf-8")[:5000]
    if name == "openrouter":
        payload["provider"] = {"allow_fallbacks": False, "max_price": {"prompt": 0, "completion": 0, "request": 0}}
    response = transport(base + "/chat/completions", key, payload)
    if not isinstance(response, dict) or response.get("error"):
        raise Stop("provider-response-error", model)
    choice = response["choices"][0]
    finish = choice.get("finish_reason")
    if finish != "stop":
        known = {"length", "content_filter", "tool_calls", "error", "cancelled"}
        status = "finish-" + finish if isinstance(finish, str) and finish in known else "finish-unknown"
        raise Stop(status, model)
    content = choice["message"]["content"]
    if not isinstance(content, str) or not content.strip():
        raise Stop("invalid-content", model)
    return model, content

ALLOWED_IMPORTS = {"hashlib", "json", "unicodedata", "re", "datetime", "collections", "typing", "dataclasses", "math"}
FORBIDDEN = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "getattr", "setattr", "delattr", "breakpoint", "input", "vars", "dir", "SystemExit", "exit", "quit"}

def validate(code):
    if not isinstance(code, str) or len(code.encode()) > MAX_SOURCE:
        raise Stop("invalid-size")
    code = code.strip()
    if "```" in code:
        blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", code, flags=re.DOTALL | re.IGNORECASE)
        if len(blocks) != 1:
            raise Stop("invalid-python")
        code = blocks[0].strip()
    try:
        tree = ast.parse(code)
    except SyntaxError:
        raise Stop("invalid-python") from None
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if any(a.name not in ALLOWED_IMPORTS for a in node.names):
                raise Stop("unapproved-import")
        if isinstance(node, ast.ImportFrom) and (node.level or node.module not in ALLOWED_IMPORTS):
            raise Stop("unapproved-import")
        if isinstance(node, ast.Name) and (node.id in FORBIDDEN or node.id.startswith("__")):
            raise Stop("forbidden-name")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise Stop("private-attribute")
    return code + "\n"

def qa(code, task_id, root=ROOT, method=None, *, strict=False, probe=None):
    # No source repo, credentials, Docker socket or network inside the container.
    if not re.fullmatch(r"IAI-[0-9]{3}", task_id):
        raise Stop("invalid-task")
    test = root / "acceptance" / (task_id + ".py")
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        folder.chmod(0o755)
        (folder / "candidate.py").write_text(code, encoding="utf-8")
        (folder / "acceptance.py").write_bytes(test.read_bytes() if probe is None else probe)
        container = "atlas-qa-" + uuid.uuid4().hex
        cmd = ["docker", "run", "--rm", "--name", container, "--network", "none", "--read-only",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
               "--pids-limit", "64", "--memory", "128m", "--cpus", "0.5",
               "--user", "65534:65534", "--mount", f"type=bind,src={td},dst=/work,readonly",
               "--workdir", "/work", "python:3.12-slim", "python", "-B", "acceptance.py"]
        if method is not None:
            cmd.append(method)
        try:
            result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45 if probe is None else 10)
        except subprocess.TimeoutExpired:
            try:
                subprocess.run(["docker", "rm", "-f", container],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            except (OSError, subprocess.TimeoutExpired):
                pass
            if strict:
                raise Stop("qa-timeout") from None
            return False
        except OSError:
            if strict:
                raise Stop("qa-infrastructure-error") from None
            return False
        if strict and result.returncode in (125, 126, 127):
            raise Stop("qa-infrastructure-error")
        return result.returncode == (0 if probe is None else 7)

class AcceptanceFailure(Stop):
    def __init__(self, checks, case_hint=None):
        super().__init__("candidate-failed-isolated-qa")
        self.checks = checks
        self.case_hint = case_hint


# One existing fixture input per stalled synthetic contract. Verify the frozen
# fixture digest before attributing anything; probes can never accept a candidate.
CONTRACT_PROBES = {
    "IAI-006": ("949ca73ef62f308b5320d9384a44cc85ad9f3c284d0c54ba94facbbd96833e8e",
                "year_bucket", (True,), "year_bucket(True) must raise ValueError."),
    "IAI-007": ("dbd63d4d7f462b1dabd9179acc41a4a5726f267a3de0f0713df92209de20b75e",
                "source_coverage", ("A",), "source_coverage with a bare string must raise ValueError."),
    "IAI-014": ("3f4292d1a38620566b5c9000d2bdc73b3165c9758e37e2234c2cdfeb2c65274b",
                "coverage_ratio", (True, 4), "coverage_ratio with a boolean count must raise ValueError."),
}


def current_repair_hint(task_id, root, repair):
    """Reuse a recorded probe only while the matching trusted fixture is current."""
    spec = CONTRACT_PROBES.get(task_id)
    if not spec or repair.get("failed_case_hint") != spec[3]:
        return None
    if "Tests.test_contract" not in repair.get("checks", ()):
        return None
    try:
        source = (root / "acceptance" / (task_id + ".py")).read_bytes()
    except OSError:
        return None
    return spec[3] if hashlib.sha256(source).hexdigest() == spec[0] else None


def contract_case_hint(code, task_id, root, source, checks):
    spec = CONTRACT_PROBES.get(task_id)
    if not spec or "Tests.test_contract" not in checks:
        return None
    digest, function, args, hint = spec
    if hashlib.sha256(source).hexdigest() != digest:
        return None
    # Import failure is inconclusive, not evidence about the input. For a
    # loaded function, exit 7 means the expected exception did not occur.
    probe = (
        f"from candidate import {function}\n"
        f"try:\n    {function}(*{args!r})\n"
        "except ValueError:\n    raise SystemExit(0)\n"
        "except Exception:\n    raise SystemExit(7)\n"
        "else:\n    raise SystemExit(7)\n"
    ).encode("utf-8")
    try:
        if qa(code, task_id, root, strict=True, probe=probe):
            return hint
    except Stop:
        # A supplemental timeout or runtime failure does not revise the
        # result already obtained from the full, untouched acceptance suite.
        pass
    return None

def diagnose(code, task_id, root=ROOT):
    if qa(code, task_id, root, strict=True):
        return True
    # Derive selectors exclusively from trusted tests, never candidate output.
    source = (root / "acceptance" / (task_id + ".py")).read_bytes()
    checks = [f"{cls.name}.{method.name}" for cls in ast.parse(source).body
              if isinstance(cls, ast.ClassDef) for method in cls.body
              if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")]
    failed = [check for check in checks[:6] if not qa(code, task_id, root, method=check, strict=True)]
    raise AcceptanceFailure(failed, contract_case_hint(code, task_id, root, source, failed))

def stalled_local_repair(events, task_id, checks):
    """Distinguish a recurring contract failure from identical output."""
    if not checks:
        return False
    recent = sorted(
        (e for e in events if e.get("task") == task_id and e.get("provider") == "local"),
        key=lambda e: e.get("at", ""), reverse=True,
    )[:6]
    return (
        len(recent) == 6
        and all(e.get("status") == "candidate-failed-isolated-qa"
                and e.get("failed_checks") == checks
                and e.get("candidate_sha256") and e.get("model") for e in recent)
        and len({e["candidate_sha256"] for e in recent}) >= 3
        and len({e["model"] for e in recent}) >= 2
    )


def run(root=ROOT, env=os.environ, transport=request, tester=diagnose):
    state_path = root / "checkpoint.json"
    state = json.loads(state_path.read_text())
    from backlog_registry import reconcile
    backlog = reconcile(root, json.loads((root / "backlog.json").read_text()))
    if not env.get("ATLAS_AI_LIVE") == "1":
        return "disabled"
    executed = 0
    from task_planner import plan
    run_limit = MAX_RUN
    ordered = plan(backlog, state)
    if env.get("ATLAS_HANDOFF") == "1":
        from autonomous_repair import available_models, choices, MODELS
        run_limit = max(0, min(MAX_RUN, int(env.get("ATLAS_REMAINING", MAX_RUN))))
        targets = {tid: author for tid, author in choices(state) if author != MODELS[env["ATLAS_LOCAL_MODEL"]]}
        ordered = [t for t in ordered if t["id"] in targets]
        for tid, author in targets.items():
            state["repairs"][tid]["model"] = author
    scheduled = {task["id"] for task in ordered}
    staged = any(task.get("depends_on") for task in backlog)
    for task in ordered:
        tid = task["id"]
        if not re.fullmatch(r"IAI-[0-9]{3}", tid):
            raise Stop("invalid-task")
        feedback = state.setdefault("feedback", {}).get(tid, "none")
        for provider in PROVIDERS:
            if executed >= run_limit:
                return "run-budget"
            if not eligible(provider, state, env, now()):
                continue
            if env.get("ATLAS_HANDOFF") == "1" and MODELS[env["ATLAS_LOCAL_MODEL"]] not in available_models(state, targets[tid], now()):
                return f"rotate:{run_limit - executed}"
            executed += 1
            event = {"task": tid, "provider": provider, "at": now().isoformat()}
            code = None
            try:
                prompt_feedback = feedback
                diversify = False
                prior = state.get("repairs", {}).get(tid)
                if prior:
                    event["role"] = "repair"
                    if prior.get("model"):
                        event["previous_model"] = prior["model"]
                    digest = prior.get("candidate_sha256")
                    saved_source = prior["source"]
                    saved_digest = hashlib.sha256(saved_source.encode("utf-8")).hexdigest()
                    source_complete = (saved_digest == digest if digest else
                                       len(saved_source) < REPAIR_SOURCE_CHARS)
                    if not digest and source_complete:
                        # A short legacy checkpoint contains the full source.
                        digest = saved_digest
                    ledger = state.get("event_ledger", {}).values()
                    same_failures = sum(
                        digest is not None and e.get("task") == tid
                        and e.get("status") == "candidate-failed-isolated-qa"
                        and e.get("candidate_sha256") == digest
                        for e in ledger
                    )
                    hint = current_repair_hint(tid, root, prior) if provider == "local" else None
                    if hint:
                        prompt_feedback += "\nVerified failing input: " + hint
                    stalled = provider == "local" and stalled_local_repair(ledger, tid, prior["checks"])
                    if same_failures >= 2:
                        diversify = provider == "local"
                        prompt_feedback += ("\nThe same candidate failed isolated QA more than once. "
                                            "Make a substantive change; do not resubmit it unchanged.")
                    if not source_complete or (provider == "local" and (same_failures >= 4 or stalled)):
                        event["repair_context"] = "contract-only"
                        if not source_complete:
                            prompt_feedback += "\nThe previous source is incomplete and is not included."
                        prompt_feedback += ("\nWrite a fresh implementation from the task contract and fixed tests. "
                                            "Failed or errored checks: " + ", ".join(prior["checks"]))
                        if stalled:
                            event["repair_strategy"] = "validate-contract-cases"
                            prompt_feedback += (
                                "\nDifferent implementations failed the same checks. Before writing code, "
                                "match each fixed-test input to its expected value or exception. "
                                "Enforce input type and range before empty or zero shortcuts. "
                                "An exact integer excludes bool. Prefer simple built-ins and avoid "
                                "custom exceptions unless the contract asks for them. Return Python only."
                            )
                    else:
                        prompt_feedback += ("\nRepair the previous implementation. Failed or errored checks: "
                                            + ", ".join(prior["checks"]) + "\nPrevious source:\n" + saved_source)
                if diversify:
                    event["sampling"] = "local-repeat-diversity"
                model, raw = infer(provider, task, prompt_feedback, state, state_path, env, transport,
                                   diversify=diversify)
                event["model"] = model
                code = validate(raw)
                if not tester(code, tid, root):
                    raise Stop("candidate-failed-isolated-qa")
                path = root / "candidates" / (tid + ".py.txt")
                path.write_text(code, encoding="utf-8")
                state.setdefault("accepted", {})[tid] = {"model": model, "provider": provider,
                    "sha256": hashlib.sha256(code.encode()).hexdigest(), "qa": "isolated-pass"}
                if prior and prior.get("model"):
                    state["accepted"][tid]["repaired_from_model"] = prior["model"]
                state.get("repairs", {}).pop(tid, None)
                event["status"] = "candidate-pass"
            except urllib.error.HTTPError as error:
                # A limit or authentication failure opens a full rolling-day circuit.
                state.setdefault("cooldown", {})[provider] = now().timestamp() + 86400
                event["status"] = "http-" + str(error.code)
            except (OSError, ValueError, KeyError, IndexError, TypeError, Stop) as error:
                event["status"] = str(error) if isinstance(error, Stop) else type(error).__name__
                if code is not None and event["status"] == "candidate-failed-isolated-qa":
                    event["candidate_sha256"] = hashlib.sha256(code.encode("utf-8")).hexdigest()
                if isinstance(error, AcceptanceFailure):
                    event["failed_checks"] = error.checks
                    state.setdefault("repairs", {})[tid] = {
                        "checks": error.checks, "source": code[:REPAIR_SOURCE_CHARS], "model": model,
                        "candidate_sha256": event["candidate_sha256"],
                    }
                    if error.case_hint:
                        event["failed_case_hint"] = error.case_hint
                        state["repairs"][tid]["failed_case_hint"] = error.case_hint
                if isinstance(error, Stop) and error.model:
                    event["model"] = error.model
                # A length stop or rejected candidate is a generation failure,
                # not a rate-limit signal. Keep the reservation but continue
                # to other backlog entries within the same daily budget.
                candidate_failures = {
                    "finish-length", "invalid-size", "invalid-python",
                    "unapproved-import", "forbidden-name", "private-attribute",
                    "candidate-failed-isolated-qa", "invalid-content",
                }
                if event["status"] not in candidate_failures | {"qa-timeout", "qa-infrastructure-error"}:
                    state.setdefault("cooldown", {})[provider] = now().timestamp() + 86400
            feedback = event["status"]
            state["feedback"][tid] = feedback
            from event_ledger import migrate, append_event
            migrate(state)
            append_event(state,event)
            from model_router import rebuild_stats
            rebuild_stats(state)
            state.setdefault("events", []).append(event)
            state["events"] = state["events"][-100:]
            save(state_path, state)
            print(tid, provider, event["status"], flush=True)
            if event["status"] in {"qa-timeout", "qa-infrastructure-error"}:
                return event["status"]
            if event["status"] == "candidate-pass":
                if env.get("ATLAS_HANDOFF") == "1":
                    return "handoff-pass"
                if staged and executed < run_limit:
                    # Append newly released work only after the receipt is saved.
                    for ready in plan(backlog, state):
                        if ready["id"] not in scheduled:
                            scheduled.add(ready["id"])
                            ordered.append(ready)
                break
    return "batch-ended"

if __name__ == "__main__":
    if os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH or os.environ.get("GITHUB_REPOSITORY") != "babis96/Atlas-of-Power":
        raise SystemExit("Ref/repository guard rejected execution")
    print(run())
