#!/usr/bin/env python3
"""Stage disjoint Medusa periodicals and exact HTML catalogue references."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path;D=P("docs/atlas-05");R=P("docs/atlas-02")
REF="906b7733a9c76114e1c9f7ce08bf33e80acf2cde"
BASE="research/greek_press/"
TERMS="https://www.searchculture.gr/aggregator/portal/help"
RIGHTS="SearchCulture catalogue metadata CC0 1.0; linked objects retain item rights; no digital content copied"
def git(*a):return subprocess.check_output(["git",*a])
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def prepare():
    keys=set()
    for c in read(D/"tb022-ekt-manifest.json")["collections"]:
        keys.update(x["provider_key"] for x in read(P(c["path"]))["items"])
    assert len(keys)==3179
    medusa_keys={"medusa/"+x["item"] for x in read(D/"press-pages-manifest.json")["collections"]}
    medusa_keys.update("medusa/"+x["id"] for x in read(D/"press_medusa_candidates_021.json")["items"])
    keys.update(medusa_keys)
    src=BASE+"targeted_probe_009/medusa_metadata.json";raw=git("show",REF+":"+src);d=json.loads(raw)
    items=[]
    for x in d["records"]:
        if x["press_class"]!="periodical":continue
        key=x["id"].removeprefix("oai:searchculture.gr:/")
        assert key not in keys and x["metadata_license"]=="CC0-1.0" and not x["deleted"] and not x["fulltext_stored"] and not x["whole_issue_verified"]
        assert x["source_url"]=="https://www.searchculture.gr/aggregator/edm/"+key
        keys.add(key)
        items.append({"provider_key":key,"dataset":x["dataset"],"category":"periodical","titles":x["titles"],"dates":x["dates"],"types":x["types"],"item_rights":x["item_rights"],"source_links":x["source_links"],"whole_issue_verified":False,"metadata_license":x["metadata_license"],"oai_id":x["id"],"legacy_exact_overlaps":[]})
    assert len(items)==51
    p=D/"press_medusa_periodicals_022.json"
    assert not p.exists()
    write(p,{"schema":1,"kind":"ekt_press_catalogue","category":"periodical","source_commit":REF,"source_path":src,"source_sha256":hashlib.sha256(raw).hexdigest(),"terms":TERMS,"rights":RIGHTS,"items":items,"whole_issue_count":None,"ocr":None})
    src=BASE+"searchculture_verified_objects_005.json";raw=git("show",REF+":"+src);d=json.loads(raw)
    items=[];excluded=[]
    for x in d["records"]:
        key=x["dataset"]+"/"+x["provider_identifier"]
        assert x["metadata_license"]=="CC0-1.0" and not x["fulltext_stored"] and not x["whole_issue_verified"]
        assert x["source_url"]=="https://www.searchculture.gr/aggregator/edm/"+key
        if key in keys:excluded.append(key);continue
        keys.add(key);items.append(x)
    assert len(items)==10 and len(excluded)==1
    p=D/"press_legacy_catalogue_022.json"
    assert not p.exists()
    write(p,{"schema":1,"kind":"legacy_catalogue_attestation","source_commit":REF,"source_path":src,"source_sha256":hashlib.sha256(raw).hexdigest(),"terms":TERMS,"rights":RIGHTS,"items":items,"excluded_exact_keys":excluded,"whole_issue_count":None,"ocr":None})
def register():
    ref=git("rev-parse","HEAD").decode().strip()
    cp=R/"collections.json";sp=R/"sources.json";ip=R/"research-intake.json";c,s,i=read(cp),read(sp),read(ip)
    assert sum(x["count"] for x in c["collections"])==521522
    for cid,adapter,label,n in [("press_medusa_periodicals_022","press_ekt_compact","Μέδουσα — περιοδικά καταλόγου",51),("press_legacy_catalogue_022","press_legacy_catalogue","ΕΚΤ — προγενέστερες καταλογογραφικές εγγραφές",10)]:
        p=D/(cid+".json");d=read(p);assert cid not in {x["id"] for x in c["collections"]} and len(d["items"])==n
        c["collections"].append({"id":cid,"label":label,"path":str(p).removeprefix("docs/"),"adapter":adapter,"domain":"press","commit":ref,"blob":git("rev-parse",ref+":"+str(p)).decode().strip(),"rights":RIGHTS,"count":n,"unit":"catalogue objects, not issues","origin_path":str(p)})
        for x in d["items"]:
            key=x.get("provider_key") or x["dataset"]+"/"+x["provider_identifier"]
            s["entries"].append({"id":cid+":"+key,"collection":cid,"url":"https://www.searchculture.gr/aggregator/edm/"+key,"rights":RIGHTS,"terms":TERMS,"kind":d["kind"]})
        s["counts"][cid]=n
        i["entries"].append({"id":cid.replace("_","-"),"title":label,"url":"https://www.searchculture.gr/aggregator/portal","domain":"press","coverage":"Dates as catalogued","scope":"Disjoint exact provider keys; not certified issues, no fulltext or OCR","status":"integrated","rights":RIGHTS,"collection":cid,"provenance":{"type":"pinned_public_catalogue_metadata","batch":"ATLAS-MASTER-TB-022"},"retrieval":"Exact CC0 catalogue records; previous exact keys excluded","evidence":{"rows":n,"source_commit":REF,"data_commit":ref}})
    assert sum(x["count"] for x in c["collections"])==521583
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    assert sys.argv[1] in ("prepare","register")
    (prepare if sys.argv[1]=="prepare" else register)()
