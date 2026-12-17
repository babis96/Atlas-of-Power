"""Start the pinned local inference runtime for incomplete synthetic tasks."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request
from engine import ROOT, BRANCH, run, eligible, now


class ModelStartupFailure(RuntimeError):
    """Model server failed before any inference reservation."""


def has_pending(root=ROOT):
    from backlog_registry import reconcile
    backlog = reconcile(root, json.loads((root / "backlog.json").read_text()))
    state = json.loads((root / "checkpoint.json").read_text())
    return (any(t["id"] not in state.get("accepted", {}) for t in backlog)
            and eligible("local", state, {"ATLAS_LOCAL_ONLY":"1", "ATLAS_HANDOFF":os.getenv("ATLAS_HANDOFF")}, now()))


def main():
    if os.environ.get("GITHUB_REF") != "refs/heads/" + BRANCH or os.environ.get("GITHUB_REPOSITORY") != "babis96/Atlas-of-Power":
        raise SystemExit("ref/repository rejected")
    if not has_pending():
        from productivity import report
        print(json.dumps(report(), sort_keys=True))
        return
    directory = Path(sys.argv[1]).resolve()
    server = directory / "llama-server"
    model = Path(sys.argv[2]).resolve()
    if not server.is_file() or not model.is_file():
        raise SystemExit("local runtime/model missing")
    variant = os.environ.get("ATLAS_LOCAL_MODEL", "7b")
    if variant not in ("3b", "7b", "deepseek", "granite"):
        raise ValueError("unknown local model")
    model_id = {"3b":"qwen2.5-coder-3b-instruct-q4_k_m","7b":"qwen2.5-coder-7b-instruct-q4_k_m","deepseek":"deepseek-coder-1.3b-instruct-q4_k_m","granite":"granite-3.3-2b-instruct-q4_k_m"}[variant]
    # Explicit, minimal environment. No provider keys or repository token.
    child_env = {"PATH": os.defpath, "LD_LIBRARY_PATH": str(directory)}
    with subprocess.Popen([str(server), "--model", str(model), "--host", "127.0.0.1",
                           "--port", "17991", "--ctx-size", "4096", "--threads", "4",
                           "--n-gpu-layers", "0", "--alias", model_id],
                          env=child_env, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL) as proc:
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(60):
                if proc.poll() is not None:
                    raise ModelStartupFailure("local inference server exited")
                try:
                    with opener.open("http://127.0.0.1:17991/health", timeout=2) as response:
                        if response.status == 200:
                            break
                except (OSError, urllib.error.URLError):
                    time.sleep(2)
            else:
                raise ModelStartupFailure("local inference server readiness timeout")
            from benchmark import benchmark
            if os.getenv("ATLAS_HANDOFF") != "1":
                benchmark(model_id)
            outcome = run(env={"ATLAS_AI_LIVE":"1", "ATLAS_LOCAL_ONLY":"1", "ATLAS_LOCAL_MODEL":variant, "ATLAS_HANDOFF":os.getenv("ATLAS_HANDOFF"), "ATLAS_REMAINING":os.getenv("ATLAS_REMAINING", "3")})
            print(outcome, flush=True)
            if outcome.startswith("rotate:"):
                raise SystemExit(70 + int(outcome.split(":")[1]))
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


def entrypoint():
    try:
        main()
    except ModelStartupFailure as exc:
        if os.getenv("ATLAS_HANDOFF") != "1":
            raise
        print(f"Skipping unavailable model before inference: {exc}", file=sys.stderr)
        raise SystemExit(74) from exc


if __name__ == "__main__":
    entrypoint()
