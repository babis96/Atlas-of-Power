#!/usr/bin/env python3
"""Read-only overlap audit of historical staged observations against registered collections.
A clean exact-key result is not independent visual review or proof of alias resolution.
Reports overlaps rather than failing merely because a stage has subsequently been published.
"""
import argparse
import collections
import json
import re
import unicodedata
from pathlib import Path

def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def fold(x):
    return "".join(c for c in unicodedata.normalize("NFD", str(x if x is not None else "").casefold()) if unicodedata.category(c) != "Mn").strip()

def aliases(name):
    """Candidate forms only; no automatic identity merge."""
    name = fold(name)
    parts = re.split(r"[()]|\s+η\s+|[/]", name)
    return {re.sub(r"[^\w]", "", p) for p in parts if p.strip()}

def ckey(prefecture, province, settlement, column):
    return tuple(map(fold, (prefecture, province, settlement, column)))

def mkey(d, year):
    return tuple(map(fold, (d.get("entity"), d.get("measure"), year, d.get("ore"), d.get("destination"), d.get("seller"), d.get("period_start"), d.get("period_end"), d.get("location"), d.get("concession_location"))))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stages", nargs="+", type=Path)
    args = parser.parse_args()
    registry = read("docs/atlas-02/collections.json")["collections"]
    published = {"census": {}, "mining": {}}
    file_counts = collections.Counter()
    observation_counts = collections.Counter()
    missing = collections.Counter()
    pref_prov_pages = set()
    census_names = set()
    missing_rows = []
    for c in registry:
        origin = Path(c["origin_path"] if c.get("origin_path") else "docs/" + c["path"])
        name = origin.name
        kind = "census" if name.startswith("elstat_refugees_1923_table_iv_") else "mining" if name.startswith("gounaris_mining") else None
        if not kind:
            continue
        if not origin.is_file():
            raise ValueError(f"Registered collection missing: {origin}")
        file_counts[kind] += 1
        data = read(origin)
        for s in data["series"]:
            d = s.get("dimensions", {})
            for ordinal, o in enumerate(s["observations"], 1):
                observation_counts[kind] += 1
                if kind == "census":
                    fields = [d.get(k) for k in ("prefecture", "province", "settlement", "column")]
                    if any(v is None or v == "" for v in fields):
                        missing[kind] += 1
                        continue
                    key = ckey(*fields)
                    pref_prov_pages.add((fold(fields[0]), fold(fields[1]), str(d.get("pdf_page", ""))))
                    census_names.add((str(fields[0]), str(fields[1]), str(fields[2]), str(d.get("pdf_page", "")), str(origin)))
                else:
                    if not d.get("entity") or not d.get("measure"):
                        missing[kind] += 1
                        missing_rows.append({"file": str(origin), "series_id": s.get("id"), "observation_id": o.get("id"), "observation_ordinal": ordinal, "year": o.get("year"), "value": o.get("value"), "missing_fields": [k for k in ("entity", "measure") if not d.get(k)], "dimensions": d})
                        continue
                    key = mkey(d, o.get("year"))
                published[kind].setdefault(key, []).append(str(origin))
    if not file_counts["census"] or not file_counts["mining"]:
        raise ValueError("No matching registered historical collections")
    print(json.dumps({"registered_files": dict(file_counts), "published_observations": dict(observation_counts), "missing_key_dimensions": dict(missing)}, ensure_ascii=False))
    assert len(missing_rows) == missing["mining"]
    for row in missing_rows:
        print(json.dumps({"missing_mining_key_detail": row}, ensure_ascii=False))
    for stage in args.stages:
        data = read(stage)
        keys = []
        related_pages = set()
        alias_hits = []
        same_prefecture_provinces = set()
        if "groups" in data:
            kind = "census"
            totals = collections.defaultdict(lambda: [0, 0, 0])
            settlements = 0
            dashes = 0
            for g in data["groups"]:
                province = g["province"]
                if g["printed_subtotal"] is not None:
                    assert [sum((r[i] or 0) for r in g["rows"]) for i in (1, 2, 3)] == g["printed_subtotal"]
                for name, male, female, total in g["rows"]:
                    settlements += 1
                    assert (male or 0) + (female or 0) == total
                    for col, value in enumerate((male, female, total), 1):
                        if value is None:
                            dashes += 1
                            continue
                        assert type(value) is int and value >= 0
                        keys.append(ckey(data["prefecture"], province, name, col))
                        totals[province][col-1] += value
                related_pages.add((fold(data["prefecture"]), fold(province), str(g["pdf_page"])))
            assert dict(totals) == data["province_totals"]
            assert settlements == data["settlements"] and len(keys) == data["observations"] and dashes == data["excluded_cells"]
            staged_names = {(g["province"], r[0]) for g in data["groups"] for r in g["rows"]}
            for prefecture, province, name, page, origin in sorted(census_names):
                if fold(prefecture) != fold(data["prefecture"]):
                    continue
                same_prefecture_provinces.add(province)
                for staged_province, staged_name in sorted(staged_names):
                    if aliases(staged_name) & aliases(name):
                        alias_hits.append({"staged_province": staged_province, "staged_name": staged_name, "published_province": province, "published_name": name, "published_page": page, "file": origin})
            held = 0
        else:
            kind = "mining"
            for row in data["rows"]:
                assert row["value"] is not None
                keys.append(mkey(row, row.get("year")))
            held = sum(bool(x.get("reconciliation_pending")) for x in data["rows"])
        counts = collections.Counter(keys)
        duplicates = [list(k) for k, n in counts.items() if n > 1]
        hits = [{"key": list(k), "files": published[kind][k]} for k in counts if k in published[kind]]
        page_hits = sorted(related_pages.intersection(pref_prov_pages))
        print(json.dumps({"stage": str(stage), "kind": kind, "observations": len(keys), "internal_duplicate_keys": duplicates, "published_exact_key_hits": hits, "same_province_source_page_hits": page_hits, "reconciliation_withheld": held, "exact_overlap_gate_clear": not (duplicates or hits or page_hits or missing[kind]), "same_prefecture_alias_candidates": alias_hits, "published_provinces_in_same_prefecture": sorted(same_prefecture_provinces), "visual_and_alias_review_still_required": True, "publication": False}, ensure_ascii=False))

if __name__ == "__main__":
    main()
