"""Resumable metadata-only retrieval of EIE catalogue entries; no graph claims."""
import argparse
import hashlib
import datetime
import json
import time
import urllib.error
import urllib.robotparser
from pathlib import Path
from eie_catalogue import ROOT, TERMS, AGENT, EXPECTED, get, normalize_url

def save(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)

def pending(catalogue, state):
    seen = set(state["entries"])
    for entry in catalogue["entries"]:
        url = entry["url"]
        if normalize_url(url) != url or entry.get("graph_source_key") or entry.get("review_status") != "not_reviewed" or url in seen:
            continue
        seen.add(url)
        yield entry

def process(catalogue, state, path, robots, fetch=get, sleep=time.sleep, limit=10, delay=3):
    if not 1 <= limit <= 50 or delay < 3:
        raise ValueError("batch or rate outside safe bounds")
    if len(catalogue["entries"]) != EXPECTED:
        raise ValueError("unexpected catalogue size")
    for entry in list(pending(catalogue, state))[:limit]:
        url = entry["url"]
        if not robots.can_fetch(AGENT, url):
            continue
        sleep(max(delay, robots.crawl_delay(AGENT) or 0))
        try:
            raw = fetch(url)
        except urllib.error.HTTPError as error:
            if error.code in (403, 429, 503):
                break
            raise
        if not raw or len(raw) > 12_000_000:
            raise ValueError("invalid response size")
        state["entries"][url] = {"title": entry["title"], "sha256": hashlib.sha256(raw).hexdigest(), "status": "retrieved_unreviewed", "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
        save(path, state)
    return state

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--catalogue", type=Path, default=Path("docs/eie-catalogue.json"))
    p.add_argument("--state", type=Path, default=Path("docs/eie-batch-state.json"))
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--delay", type=float, default=3)
    args = p.parse_args()
    catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
    state = json.loads(args.state.read_text(encoding="utf-8")) if args.state.exists() else {"schema": 1, "attribution": catalogue["attribution"], "terms": TERMS, "entries": {}}
    robots = urllib.robotparser.RobotFileParser()
    try:
        robots.parse(get(ROOT+"robots.txt").decode("utf-8").splitlines())
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        robots.parse([])
    if not robots.can_fetch(AGENT, TERMS):
        raise SystemExit("terms access disallowed")
    time.sleep(max(3, robots.crawl_delay(AGENT) or 0))
    if "Μη εμπορική χρήση" not in get(TERMS).decode("utf-8"):
        raise SystemExit("terms require renewed review")
    process(catalogue, state, args.state, robots, limit=args.limit, delay=args.delay)
    print(json.dumps({"retrieved_unreviewed": len(state["entries"]), "remaining": sum(1 for _ in pending(catalogue, state))}))

if __name__ == "__main__":
    main()
