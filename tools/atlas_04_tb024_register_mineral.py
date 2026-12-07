#!/usr/bin/env python3
"""Register visually reviewed historical federal statistics; preserve source-local series."""
import json,pathlib,subprocess
P=pathlib.Path;R=P("docs/atlas-02");path=P("docs/atlas-04/usbm-bauxite-1927-1931.json");cid="usbm_bauxite_1927_1931"
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
ref=git("rev-parse","HEAD");d=read(path);v=d["series"][0];o=v["observations"]
assert [(x["year"],x["value"]) for x in o]==[(1927,4300),(1928,300),(1929,6280),(1930,1317)]
assert d["excluded"]==[{"year":1931,"raw":"(1)","reason":"Data not available; no zero imputed"}] and v["unit"]=="metric tons"
c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
assert sum(x["count"] for x in c["collections"])==521938 and cid not in {x["id"] for x in c["collections"]}
c["collections"].append({"id":cid,"label":"US Bureau of Mines — ελληνικός βωξίτης 1927–1930","path":str(path).removeprefix("docs/"),"adapter":"external_economics","domain":"economic","commit":ref,"blob":git("rev-parse",ref+":"+str(path)),"rights":v["rights"],"count":4,"unit":"observations","origin_path":str(path)})
s["entries"].append({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":v["rights"],"terms":v["terms"],"kind":"official_statistical_source"});s["counts"][cid]=1
i["entries"].append({"id":cid.replace("_","-"),"title":"US Bureau of Mines — Greek bauxite production, 1927–1930","url":v["source"],"domain":"economic","coverage":"1927–1931; 1931 unavailable","scope":v["scope"],"status":"integrated","rights":v["rights"],"collection":cid,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-024"},"retrieval":"PDF SHA-256 verified; actual printed page 18 visually transcribed; cross-checked against indexed web table","evidence":{"rows":4,"data_commit":ref,**d["acquisition"]}})
assert len({x["id"] for x in s["entries"]})==len(s["entries"])
for name,data in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/name,data)
