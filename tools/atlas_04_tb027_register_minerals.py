#!/usr/bin/env python3
"""Register source-local 1928 chromite and iron ore observations after PDF checksum verification."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
R=P("docs/atlas-02")
path=P("docs/atlas-04/usbm-chromite-1924-1928.json")
cid="usbm_chromite_iron_1924_1928"
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
ref=git("rev-parse","HEAD");d=read(path);vs=d["series"]
assert hashlib.sha256(P(sys.argv[1]).read_bytes()).hexdigest()==d["acquisition"]["sha256"]=="b7c0a718fef430b2716f57cf58657bdcca27414a829d2a8ff56d5b2e29d74810"
assert len(vs)==15 and sum(len(v["observations"]) for v in vs)==23
assert [(x["year"],x["value"]) for x in vs[0]["observations"]]==[(1924,14651),(1925,8079),(1926,20049),(1927,17314),(1928,20953)]
assert [(x["year"],x["value"]) for x in vs[9]["observations"]]==[(1924,102221),(1925,88216),(1926,126624),(1927,123865),(1928,166868)]
companies=[v for v in vs if v["dimensions"]["level"]=="company_district"]
production=[v["observations"][0]["value"] for v in companies if v["dimensions"]["measure"]=="mine production"]
stock=[v["observations"][0]["value"] for v in companies if v["dimensions"]["measure"]=="ore in stock"]
assert production==[5616,100,1465,9630,250,253] and stock==[635,428]
assert sum(production)==17314 and sum(stock)==1063
assert all(v["unit"]=="metric tons" and v["dimensions"]["pdf_page"] in (182,208,210,374) and v["dimensions"]["printed_page"]==v["dimensions"]["pdf_page"]-130 for v in vs)
assert len({v["indicator"] for v in vs})==15
assert [v["observations"][0]["value"] for v in vs[10:]]==[6695,148,1200,200,40]
c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
assert cid not in {x["id"] for x in c["collections"]}
assert not any(x.get("collection")==cid for x in s["entries"])
blob=git("rev-parse",ref+":"+str(path));assert git("hash-object",str(path))==blob
v=vs[0]
c["collections"].append({"id":cid,"label":"US Bureau of Mines — ελληνικός χρωμίτης, σιδηρομετάλλευμα και μαγγάνιο 1924–1928","path":str(path).removeprefix("docs/"),"adapter":"external_economics","domain":"economic","commit":ref,"blob":blob,"rights":v["rights"],"count":23,"unit":"observations","origin_path":str(path)})
s["entries"].extend({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":v["rights"],"terms":v["terms"],"kind":"official_statistical_source"} for v in vs)
s["counts"][cid]=15
i["entries"].append({"id":cid.replace("_","-"),"title":"US Bureau of Mines — Greek chromite, iron ore and manganese, 1924–1928","url":v["source"],"domain":"economic","coverage":"1924–1928","scope":v["scope"],"status":"integrated","rights":v["rights"],"collection":cid,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-027"},"retrieval":"PDF checksum verified; original printed pages 52, 78, 80, 244 visually inspected; model transcription; company totals reconciled","evidence":{"rows":23,"data_commit":ref,**d["acquisition"]}})
assert len({x["id"] for x in s["entries"]})==len(s["entries"])
for name,data in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/name,data)
