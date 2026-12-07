#!/usr/bin/env python3
"""Stage public catalogue page references from exact audited press snapshot.
No network reads of images, no OCR, no inference of issue dates or page ordering."""
import hashlib,json,pathlib,re,subprocess,sys
from urllib.parse import urlparse
P=pathlib.Path
REF="906b7733a9c76114e1c9f7ce08bf33e80acf2cde"
BASE="research/greek_press/"
D=P("docs/atlas-05");R=P("docs/atlas-02")
TERMS="https://www.searchculture.gr/aggregator/portal/termsOfUse"
RIGHTS="SearchCulture catalogue metadata CC0 1.0; linked digital objects retain item rights; no images or OCR copied"
def git(*a):return subprocess.check_output(["git",*a])
def read(p):return json.loads(p.read_bytes())
def upstream(p):return git("show",REF+":"+p)
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def safe(u,host):
    p=urlparse(u);return p.scheme=="https" and p.netloc==host and not p.username and not p.password
def prepare():
    reg=read(R/"collections.json")
    assert sum(c["count"] for c in reg["collections"])==493909
    assert not (D/"press-pages-manifest.json").exists()
    items={}
    for c in reg["collections"]:
        if c["adapter"]=="press":
            for item in read(P("docs")/c["path"])["items"]:
                assert item["item"] not in items;items[item["item"]]=item
    assert len(items)==53
    paths=[x for x in git("ls-tree","-r","--name-only",REF,BASE).decode().splitlines() if x.endswith("manifest.jsonl") and ("/iiif_013/" in x or "/iiif_014/" in x)]
    seen=set();output=[]
    for path in sorted(paths):
        item=items[P(path).stem];manifest=item["manifest_url"]
        assert safe(manifest,"medusa.libver.gr") and safe(item["source_url"],"www.searchculture.gr")
        rights=item["rights"]
        assert rights and all(x in ("CC BY 4.0","http://creativecommons.org/licenses/by/4.0/","https://creativecommons.org/licenses/by/4.0/") for x in rights)
        raw=upstream(path);rows=[]
        for line in raw.splitlines():
            if not line.strip():continue
            rec=json.loads(line);u=rec["resource_url"]
            assert rec["kind"]=="declared_page_resource" and rec["whole_issue_verified"] is False
            assert manifest in rec["manifest_urls"] and safe(u,"medusa.libver.gr") and u not in seen
            seen.add(u);rows.append([hashlib.sha256(u.encode()).hexdigest(),u])
        assert len(rows)==item["canvas_count"] and 0<len(rows)<=6000
        # Stable identifier is a digest of the exact source URL, not a guessed page number.
        cid="press_pages_"+re.search(r"3_(\d+)manifest$",item["item"])[1]
        dest=D/"press-pages"/(cid+".json")
        d={"schema":1,"kind":"declared_page_resource","item":item["item"],"title":item["title"],"container_dates":item["dates"],"manifest_url":manifest,"catalogue_url":item["source_url"],"item_rights":rights,"metadata_rights":"CC0-1.0","terms":TERMS,"attribution":"Δημόσια Κεντρική Βιβλιοθήκη Βέροιας / Μέδουσα / SearchCulture.gr; Atlas metadata adaptation","whole_issue_count":None,"ocr":None,"date_scope":"container catalogue dates only; exact page date unknown","source_commit":REF,"source_path":path,"source_sha256":hashlib.sha256(raw).hexdigest(),"fields":["resource_sha256","resource_url"],"rows":rows}
        write(dest,d)
        output.append({"id":cid,"path":str(dest),"rows":len(rows),"sha256":hashlib.sha256(dest.read_bytes()).hexdigest(),"source_path":path,"source_sha256":d["source_sha256"],"item":item["item"],"manifest_url":manifest})
    assert len(seen)==23400 and len(output)==53
    write(D/"press-pages-manifest.json",{"schema":1,"state":"metadata_only","upstream_commit":REF,"rights":RIGHTS,"terms":TERMS,"readiness_run":47796920818,"readiness_artifact":16049960292,"rows":23400,"collections":output,"unique_resource_urls":len(seen),"whole_issue_count":None,"ocr_rows":0,"page_order_verified":False})
    print("TB021_STAGE_PASS",len(seen),len(output))
def register():
    ref=git("rev-parse","HEAD").decode().strip();m=read(D/"press-pages-manifest.json")
    cp=R/"collections.json";sp=R/"sources.json";ip=R/"research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert sum(v["count"] for v in c["collections"])==493909 and len(c["collections"])==180
    ids={v["id"] for v in c["collections"]}
    for x in m["collections"]:
        cid=x["id"];p=x["path"];d=read(P(p));assert cid not in ids and hashlib.sha256(P(p).read_bytes()).hexdigest()==x["sha256"]
        c["collections"].append({"id":cid,"label":"Μέδουσα — αναφορές σελίδων: "+ " / ".join(d["title"])+" ("+ ", ".join(d["container_dates"])+") · "+d["item"],"path":p.removeprefix("docs/"),"adapter":"press_page_compact","domain":"press","commit":ref,"blob":git("rev-parse",ref+":"+p).decode().strip(),"rights":RIGHTS,"count":x["rows"],"unit":"declared page resource references; not issues","origin_path":p})
        s["entries"].append({"id":cid+":"+d["item"],"collection":cid,"url":d["catalogue_url"],"rights":RIGHTS,"terms":TERMS,"kind":"catalogue_page_reference_batch","item_rights":d["item_rights"],"manifest_url":d["manifest_url"]})
        s["counts"][cid]=1
    i["entries"].append({"id":"medusa-press-page-references-tb021","title":"Μέδουσα / SearchCulture — 23,400 declared page references","url":"https://www.searchculture.gr/aggregator/portal/collections/medusa","domain":"press","coverage":"Catalogue container dates; exact page dates unknown","scope":"Metadata links only; not issues, OCR or image copies; 53 manifests","status":"integrated","rights":RIGHTS,"collection":m["collections"][0]["id"],"collections":[x["id"] for x in m["collections"]],"provenance":{"type":"pinned_public_catalogue_metadata","batch":"ATLAS-MASTER-TB-021"},"retrieval":"Exact audited upstream JSONL, parent catalogue metadata and item rights; no digital file retrieval","evidence":{"rows":23400,"data_commit":ref,"upstream":REF,"rights_terms":TERMS}})
    assert sum(v["count"] for v in c["collections"])==517309 and len(c["collections"])==233
    assert len({v["id"] for v in s["entries"]})==len(s["entries"])
    write(cp,c);write(sp,s);write(ip,i)
    print("TB021_REGISTRY_PASS",len(c["collections"]),len(s["entries"]),len(i["entries"]))
if __name__=="__main__":
    assert sys.argv[1] in ("prepare","register")
    (prepare if sys.argv[1]=="prepare" else register)()
