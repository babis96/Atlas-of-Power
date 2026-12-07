#!/usr/bin/env python3
"""Register a reviewed SEEMHN subset after the data file has a committed Git origin."""
import argparse, json, pathlib, re, subprocess
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,x):(ROOT/p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
def main(ref):
    p="docs/atlas-03/seemhn-fiscal-trade.json"
    d=read(p)
    if not re.fullmatch(r"[a-f0-9]{40}",ref) or git("rev-parse","HEAD")!=ref:raise ValueError("exact data commit required")
    blob=git("rev-parse",ref+":"+p)
    if git("hash-object",p)!=blob:raise ValueError("local data differs from pinned blob")
    counts=Counter(x["state"] for s in d["series"] for x in s["observations"])
    if counts!={"reported_value":2009,"missing_value":12,"numeric_zero":28,"qualified_text":24}:raise ValueError("state counts differ")
    if len(d["series"])!=18 or d["counts"]["rows"]!=2073 or d["counts"]["non_null"]!=2037:raise ValueError("unexpected data coverage")
    by={s["indicator"]:s for s in d["series"]}
    if len(by)!=18:raise ValueError("duplicate series")
    for s in by.values():
        rows=s["observations"]
        if len({x["period"] for x in rows})!=len(rows):raise ValueError("duplicate period")
        if not s["unit"] or not s["rights"] or not s["source_sheet"]:raise ValueError("metadata missing")
        for x in rows:
            if x["state"] in {"missing_value","qualified_text"} and x["value"] is not None:raise ValueError("missing converted to value")
            if x["state"]=="numeric_zero" and x["value"]!=0:raise ValueError("zero changed")
    if by["GR4A_A"]["observations"][0]["value"]!=7118.6 or by["GR4A_A"]["observations"][0]["source_cell"]!="CN5":raise ValueError("fiscal sample mismatch")
    if by["GR6E_M"]["observations"][0]["period"]!="1928-01" or by["GR6E_M"]["observations"][0]["value"]!=1124576:raise ValueError("monthly sample mismatch")
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip);cid="seemhn_fiscal_trade"
    if any(x["id"]==cid for x in c["collections"]) or any(x["collection"]==cid for x in s["entries"]):raise ValueError("already integrated")
    c["collections"].append({"id":cid,"label":"SEEMHN — ιστορικά δημόσια οικονομικά, ΑΕΠ και εμπόριο","path":"atlas-03/seemhn-fiscal-trade.json","adapter":"external_economics","domain":"economic","commit":ref,"blob":blob,"rights":"Non-commercial educational and scientific reproduction with acknowledgement","count":2073,"unit":"observations","origin_path":p})
    s["entries"].extend({"id":cid+":"+x["indicator"],"collection":cid,"url":x["source"],"rights":x["rights"],"kind":"official_historical_workbook_series","terms":x["terms"],"source_sheet":x["source_sheet"],"index_row":x["index_row"]} for x in by.values())
    s["counts"][cid]=18
    for x in i["entries"]:
        if x["id"] in {"seemhn-nbs","seemhn-albania"}:
            x["status"]="integrated";x["collection"]=cid;x["retrieval"]="identical official workbook; 18 reviewed fiscal, accounts and trade series integrated; remaining series not yet normalized"
            x["evidence"].update({"rows":2073,"numeric_rows":2037,"data_commit":ref})
    write(cp,c);write(sp,s);write(ip,i)
    print(json.dumps({"collection":cid,"rows":2073,"non_null":2037,"series":18,"data_commit":ref,"blob":blob}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data-commit",required=True);a=p.parse_args();main(a.data_commit)
