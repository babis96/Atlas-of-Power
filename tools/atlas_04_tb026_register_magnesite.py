#!/usr/bin/env python3
"""Register source-local magnesite series, preserving units and nested trade totals."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
R=P("docs/atlas-02")
path=P("docs/atlas-04/usbm-magnesite-1926-1931.json")
cid="usbm_magnesite_1926_1931"
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
ref=git("rev-parse","HEAD");d=read(path);vs=d["series"]
assert hashlib.sha256(P(sys.argv[1]).read_bytes()).hexdigest()==d["acquisition"]["sha256"]=="7570b0302d5c93f12f8eb9bccfdb37745d4e6bf20436e3b7c48d15bb449125b7"
assert len(vs)==7 and sum(len(v["observations"]) for v in vs)==11
assert [(x["year"],x["value"]) for x in vs[0]["observations"]]==[(1926,95638),(1927,84484),(1928,104421),(1929,84023),(1930,77310)]
assert [v["observations"][0]["value"] for v in vs[1:]]==[8149,4103,1529,1306,13258,16305]
assert [v["unit"] for v in vs]==["metric tons"]*5+["long tons"]*2
assert sum(v["observations"][0]["value"] for v in vs[2:5])<=vs[1]["observations"][0]["value"]
assert all(v["dimensions"]["pdf_page"] in (270,272) and v["dimensions"]["printed_page"]==v["dimensions"]["pdf_page"]-2 for v in vs)
assert len({v["indicator"] for v in vs})==7
c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
assert cid not in {x["id"] for x in c["collections"]}
assert not any(x["collection"]==cid for x in s["entries"] if "collection" in x)
blob=git("rev-parse",ref+":"+str(path));assert git("hash-object",str(path))==blob
v=vs[0]
c["collections"].append({"id":cid,"label":"US Bureau of Mines — ελληνικός μαγνησίτης 1926–1931","path":str(path).removeprefix("docs/"),"adapter":"external_economics","domain":"economic","commit":ref,"blob":blob,"rights":v["rights"],"count":11,"unit":"observations","origin_path":str(path)})
s["entries"].extend({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":v["rights"],"terms":v["terms"],"kind":"official_statistical_source"} for v in vs)
s["counts"][cid]=7
i["entries"].append({"id":cid.replace("_","-"),"title":"US Bureau of Mines — Greek magnesite production and exports, 1926–1931","url":v["source"],"domain":"economic","coverage":"1926–1931","scope":v["scope"],"status":"integrated","rights":v["rights"],"collection":cid,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-026"},"retrieval":"PDF checksum and original printed pages 268 and 270 visually inspected; model transcription","evidence":{"rows":11,"data_commit":ref,**d["acquisition"]}})
assert len({x["id"] for x in s["entries"]})==len(s["entries"])
for name,data in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/name,data)
