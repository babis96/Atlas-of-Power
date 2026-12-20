"""Replay the three worker-authored candidates on pinned Git snapshots."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
TASKS = ("IAI-036", "IAI-037", "IAI-038")


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args])


def snapshot(profile, repo):
    rev, path = profile["revision"], profile["input"]
    payload = json.loads(git(repo, "show", f"{rev}:{path}"))
    files = git(repo, "ls-tree", "-rz", "--name-only", rev).decode().split("\0")[:-1]
    return dict(repository=profile["repository"], revision=rev, path=path,
                payload=payload, files=files)


DRIVER = """import json, sys
from core import run_project
from atlas_check import audit_sources
from qa_check import audit_node_entries
profiles, key, snap = json.load(sys.stdin)
checks = {'source-references': audit_sources, 'node-entrypoints': audit_node_entries}
result = run_project(profiles, key, {'project': key, 'revision': snap['revision']}, snap, checks)
print(json.dumps(result))
"""


def replay(qa_repo):
    receipts = json.loads((ROOT / "checkpoint.json").read_text())["accepted"]
    profiles = json.loads((ROOT / "project_profiles.json").read_text())
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        folder.chmod(0o755)
        for task, module in zip(TASKS, ("core", "atlas_check", "qa_check")):
            receipt = receipts[task]
            source = (ROOT / "candidates" / (task + ".py.txt")).read_bytes()
            if receipt["qa"] != "isolated-pass" or hashlib.sha256(source).hexdigest() != receipt["sha256"]:
                raise ValueError(f"Unverified candidate {task}")
            (folder / (module + ".py")).write_bytes(source)
        (folder / "driver.py").write_text(DRIVER)
        for path in folder.iterdir():
            path.chmod(0o444)
        for key, repo in (("atlas", ROOT.parent), ("qa", qa_repo)):
            snap = snapshot(profiles[key], repo)
            expected = []
            for control in ("original", "missing-reference"):
                if control == "missing-reference":
                    if key == "qa":
                        snap["files"].remove("scripts/client-report.mjs")
                        expected = [["client-report", "scripts/client-report.mjs"]]
                    else:
                        del snap["payload"]["sources"]["gak"]
                        expected = sorted([row["id"], "gak"] for row in snap["payload"]["records"]
                                          if "gak" in row["source_refs"])
                    if not expected:
                        raise ValueError("Empty negative control")
                cmd = ["docker", "run", "--rm", "-i", "--network", "none", "--read-only",
                       "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                       "--user", "65534:65534", "--pids-limit", "64", "--memory", "128m",
                       "--cpus", "0.5", "--mount", f"type=bind,src={folder},dst=/work,readonly",
                       "-w", "/work", "python:3.12-slim", "python", "-B", "driver.py"]
                output = subprocess.check_output(cmd, input=json.dumps([profiles, key, snap]).encode(), timeout=45)
                if json.loads(output) != expected:
                    raise ValueError(f"{key} {control} result did not match {expected!r}")
                print(json.dumps(dict(project=key, revision=snap["revision"], control=control,
                                      findings=expected, core=receipts[TASKS[0]]["sha256"], qa="pass")))


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
