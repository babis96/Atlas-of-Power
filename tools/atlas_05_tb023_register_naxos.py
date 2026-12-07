#!/usr/bin/env python3
"""Register individually reviewed ELIA public catalogue references, not verified issues."""
import json,pathlib,subprocess
P=pathlib.Path;D=P("docs/atlas-05");R=P("docs/atlas-02");CID="press_elia_naxos_023";path=D/(CID+".json")
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
ref=git("rev-parse","HEAD")
d=read(path);c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
assert sum(x["count"] for x in c["collections"])==521699
assert CID not in {x["id"] for x in c["collections"]}
keys=set()
for v in c["collections"]:
    if v["adapter"] in ("press_ekt_compact","press_legacy_catalogue"):
        for x in read(P("docs")/v["path"])["items"]:
            key=x.get("provider_key") or x["dataset"]+"/"+x["provider_identifier"]
            keys.add(key)
assert len(d["items"])==5 and d["ocr"] is None and d["whole_issue_count"] is None
for x in d["items"]:
    key=x["dataset"]+"/"+x["provider_identifier"]
    assert key not in keys and x["source_url"]=="https://www.searchculture.gr/aggregator/edm/"+key
    assert x["metadata_license"]=="CC0-1.0" and x["item_rights"]=="CC BY 4.0" and not x["whole_issue_verified"] and not x["fulltext_stored"]
    keys.add(key)
    s["entries"].append({"id":CID+":"+key,"collection":CID,"url":x["source_url"],"rights":d["rights"],"terms":d["terms"],"kind":"catalogue_attestation"})
s["counts"][CID]=5
c["collections"].append({"id":CID,"label":"ΕΛΙΑ — τοπικός Τύπος Νάξου (καταλογογραφικές μαρτυρίες)","path":str(path).removeprefix("docs/"),"adapter":"press_legacy_catalogue","domain":"press","commit":ref,"blob":git("rev-parse",ref+":"+str(path)),"rights":d["rights"],"count":5,"unit":"catalogue objects, not issues","origin_path":str(path)})
i["entries"].append({"id":"elia-naxos-press-tb023","title":"ΕΛΙΑ — τοπικός Τύπος Νάξου","url":"https://www.searchculture.gr/aggregator/edm/ELIA/000100-33_348894","domain":"press","coverage":"Open-ended dates as catalogued, not issue dates","scope":"Five independently reviewed public HTML catalogue references; geographic coverage not publication place; no verified issues","status":"integrated","rights":d["rights"],"collection":CID,"provenance":{"type":"public_catalogue_metadata","batch":"ATLAS-MASTER-TB-023"},"retrieval":"Public item HTML reviewed; exact provider IDs checked against indexed EKT and legacy records","evidence":{"rows":5,"data_commit":ref}})
assert len({x["id"] for x in s["entries"]})==len(s["entries"])
for name,data in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/name,data)
