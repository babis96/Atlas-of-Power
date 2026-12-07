#!/usr/bin/env python3
"""Validate and merge explicitly supplied research metadata; no network or publication."""
import argparse, json, pathlib, re
from urllib.parse import urlparse
STATES={"candidate","reference_only","retrieved","verified","integrated","blocked"}
FIELDS=("id","title","url","domain","coverage","status","rights","scope","provenance","retrieval")
def validate(doc):
    if doc.get("schema")!=1 or not isinstance(doc.get("entries"),list): raise ValueError("schema")
    ids=set()
    for r in doc["entries"]:
        if any(not r.get(k) for k in FIELDS): raise ValueError("missing field")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*",r["id"]) or r["id"] in ids: raise ValueError("invalid or duplicate id")
        ids.add(r["id"])
        u=urlparse(r["url"])
        if u.scheme!="https" or not u.netloc: raise ValueError("https required")
        if r["status"] not in STATES: raise ValueError("status")
        if not isinstance(r["provenance"],dict) or not r["provenance"].get("type"): raise ValueError("provenance")
        if r["status"]=="integrated" and not r.get("collection"): raise ValueError("collection required")
        if r["status"] in {"retrieved","verified"} and not r.get("evidence"): raise ValueError("evidence required")
    return doc
def merge(a,b):
    validate(a);validate(b)
    result={r["id"]:r for r in a["entries"]}
    for r in b["entries"]:
        if r["id"] in result and result[r["id"]]!=r: raise ValueError("conflicting entry: "+r["id"])
        result[r["id"]]=r
    return validate({**a,"entries":list(result.values())})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry",type=pathlib.Path,default=pathlib.Path("docs/atlas-02/research-intake.json"))
    p.add_argument("--input",type=pathlib.Path)
    p.add_argument("--out",type=pathlib.Path)
    a=p.parse_args()
    doc=validate(json.loads(a.registry.read_text()))
    if a.input:
        if not a.out or a.out.resolve()==a.registry.resolve(): p.error("separate --out required")
        doc=merge(doc,json.loads(a.input.read_text()))
        a.out.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"valid":True,"entries":len(doc["entries"])}))
if __name__=="__main__": main()
