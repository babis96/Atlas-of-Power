"""Atlas 0.6 pilot: source-local, date-bounded historical evidence queries.
No inference of identities, continuous service, influence or wrongdoing.
"""
import argparse
import calendar
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[1] / "docs/military-political-1941-1974.json"


def bounds(raw):
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", raw):
        return None
    parts = [int(x) for x in raw.split("-")]
    try:
        if len(parts) == 1:
            return date(parts[0], 1, 1), date(parts[0], 12, 31)
        if len(parts) == 2:
            y, m = parts
            return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
        d = date(*parts)
        return d, d
    except ValueError:
        return None


def evidence_window(claim):
    if claim.get("event_date") is not None:
        b = bounds(claim["event_date"])
        return ("dated_event", b) if b else ("unresolved_date", None)
    a, b = bounds(claim.get("start")), bounds(claim.get("end"))
    if a and b and a[0] <= b[1]:
        return "bounded_source_interval", (a[0], b[1])
    if a and claim.get("end") is None:
        return "start_date_only", a
    if b and claim.get("start") is None:
        return "end_date_only", b
    return "unresolved_date", None


def query(doc, node_id, first_year, last_year, include_reported=False, predicate=None):
    if type(first_year) is not int or type(last_year) is not int or not 1 <= first_year <= last_year <= 9999:
        raise ValueError("Invalid year window")
    nodes = {n["id"]: n for n in doc["nodes"]}
    if len(nodes) != len(doc["nodes"]) or node_id not in nodes:
        raise ValueError("Unknown or duplicate source-local node")
    lo, hi = date(first_year, 1, 1), date(last_year, 12, 31)
    out, excluded = [], Counter()
    for i, c in enumerate(doc["claims"]):
        if c["subject"] not in nodes or c["object"] not in nodes or c["source"] not in doc["sources"]:
            raise ValueError("Broken evidence reference")
        if node_id not in (c["subject"], c["object"]) or (predicate and c["predicate"] != predicate):
            continue
        if c["status"] != "documented" and not (include_reported and c["status"] == "reported"):
            excluded["status"] += 1
            continue
        kind, b = evidence_window(c)
        if b is None:
            excluded["unresolved_date"] += 1
            continue
        if b[1] < lo or b[0] > hi:
            excluded["outside_window"] += 1
            continue
        source = doc["sources"][c["source"]]
        out.append({
            "claim_index": i, "subject": c["subject"], "subject_label": nodes[c["subject"]]["label"],
            "predicate": c["predicate"], "object": c["object"], "object_label": nodes[c["object"]]["label"],
            "start": c.get("start"), "end": c.get("end"), "event_date": c.get("event_date"),
            "temporal_basis": kind, "status": c["status"], "source_id": c["source"],
            "source_url": source["url"], "rights": source.get("rights"), "source_locator": c.get("source_locator"),
            "source_row": c.get("source_row")
        })
    return {"node_id": node_id, "years": [first_year, last_year], "claims": out,
            "excluded": dict(sorted(excluded.items())), "counts_by_basis": dict(Counter(x["temporal_basis"] for x in out)),
            "policy": "Direct source claims only; date envelopes indicate possible overlap, not continuous service or verified influence. Unknown endpoints are never extended. No inferred identity links."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("node_id")
    p.add_argument("first_year", type=int)
    p.add_argument("last_year", type=int)
    p.add_argument("--include-reported", action="store_true")
    p.add_argument("--predicate")
    args = p.parse_args()
    raw = DEFAULT.read_bytes()
    result = query(json.loads(raw), args.node_id, args.first_year, args.last_year, args.include_reported, args.predicate)
    result["source_snapshot_sha256"] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
