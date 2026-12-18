"""Read-only self-improvement proposal based on bounded worker telemetry."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

GATE_FAILURE = "candidate-failed-isolated-qa"
ISSUE = "duplicate-isolated-qa"
SHA = re.compile(r"[a-f0-9]{64}")


def fingerprint(value):
    return isinstance(value, str) and SHA.fullmatch(value) is not None


def replay(events):
    """Shadow benchmark; never used to decide acceptance or run code."""
    failed = set()
    counts = Counter({"baseline_qa": 0, "shadow_qa": 0, "shadow_reused_negative": 0})
    for event in events:
        status = event["status"]
        if status not in {GATE_FAILURE, "candidate-pass", "qa-timeout", "qa-infrastructure-error"}:
            continue
        key = tuple(event.get(k) for k in ("run_id", "task", "candidate_sha256", "fixture_sha256", "qa_revision_sha256"))
        scoped = all(isinstance(x, str) and x for x in key[:2]) and all(fingerprint(x) for x in key[2:])
        counts["baseline_qa"] += 1
        if status == GATE_FAILURE and scoped and key in failed:
            counts["shadow_reused_negative"] += 1
        else:
            counts["shadow_qa"] += 1
        if status == GATE_FAILURE and scoped:
            failed.add(key)
        elif scoped:
            failed.discard(key)
    return dict(counts)


def propose(checkpoint):
    events = checkpoint.get("event_ledger", {}).values()
    failures = [e for e in events if e.get("status") == GATE_FAILURE]
    fingerprinted = [e for e in failures if fingerprint(e.get("candidate_sha256"))]
    pairs = Counter((e.get("task"), e["candidate_sha256"]) for e in fingerprinted)
    repeats = sum(count - 1 for count in pairs.values())
    if repeats < 3:
        return None
    return {
        "id": ISSUE,
        "mode": "proposal-only",
        "activation": "owner-approval-required",
        "headline": "Avoid repeating identical isolated QA failures",
        "historical_fingerprinted_failures": len(fingerprinted),
        "historical_exact_repeats_upper_bound": repeats,
        "historical_unknown_fingerprints": len(failures) - len(fingerprinted),
        "within_scope_shadow_replay": replay(sorted(events, key=lambda x: x.get("at", ""))),
        "evidence_limit": "Older events lack fixture and QA revision fingerprints; repeats are not proven savings.",
        "proposed_change": (
            "Cache only deterministic isolated failures within one run. Key by task, exact candidate SHA-256, "
            "exact fixture SHA-256 and pinned QA runtime revision. Missing scope, passes and infrastructure "
            "errors always go through full QA. Preserve the model attempt count, original acceptance gate "
            "and audit trail; never create a pass from cache."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    args = parser.parse_args()
    print(json.dumps(propose(json.loads(args.checkpoint.read_bytes())), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
