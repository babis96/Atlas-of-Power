#!/usr/bin/env python3
"""Stage remaining Medusa catalogue candidates; not verified issues or page extents."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path;D=P("docs/atlas-05");R=P("docs/atlas-02")
REF="906b7733a9c76114e1c9f7ce08bf33e80acf2cde"
SOURCE="research/greek_press/targeted_probe_009/medusa_metadata.json"
CID="press_medusa_candidates_021";PATH=D/(CID+".json")
TERMS="https://www.searchculture.gr/aggregator/portal/termsOfUse"
RIGHTS="SearchCulture metadata CC0 1.0; digital objects retain separate CC BY 4.0; catalogue candidates only"
def git(*a):return subprocess.check_output(["git",*a])
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def prepare():
    raw=git("show",REF+":"+SOURCE);d=json.loads(raw)
    assert len(d["records"])==2300 and len({x["id"] for x in d["records"]})==2300
    existing={x["item"] for x in read(D/"press-pages-manifest.json")["collections"]}
    candidates=[x for x in d["records"] if x["press_class"]=="newspaper_candidate"]
    assert len(candidates)==808
    rows=[]
    for x in candidates:
        key=x["id"].split("/")[-1]
        if key in existing:continue
        assert x["metadata_license"]=="CC0-1.0" and x["item_rights"]==["http://creativecommons.org/licenses/by/4.0/"]
        assert x["titles"] and x["dates"] and x["whole_issue_verified"] is False and x["fulltext_stored"] is False
        assert x["source_url"]=="https://www.searchculture.gr/aggregator/edm/medusa/"+key
        rows.append({"id":key,"oai_id":x["id"],"title":x["titles"],"dates":x["dates"],"types":x["types"],"source_url":x["source_url"],"item_rights":x["item_rights"],"metadata_license":x["metadata_license"],"whole_issue_verified":False,"fulltext_stored":False})
    assert len(rows)==756 and len({x["id"] for x in rows})==756
    assert not PATH.exists()
    write(PATH,{"schema":1,"kind":"newspaper_catalogue_candidate","source_commit":REF,"source_path":SOURCE,"source_sha256":hashlib.sha256(raw).hexdigest(),"terms":TERMS,"rights":RIGHTS,"items":rows,"whole_issue_count":None,"ocr":None})
def register():
    ref=git("rev-parse","HEAD").decode().strip();d=read(PATH)
    cp=R/"collections.json";sp=R/"sources.json";ip=R/"research-intake.json";c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    assert sum(x["count"] for x in c["collections"])==517362
    c["collections"].append({"id":CID,"label":"Μέδουσα — υποψήφια τεκμήρια καταλόγου εφημερίδων","path":str(PATH).removeprefix("docs/"),"adapter":"press_candidate_compact","domain":"press","commit":ref,"blob":git("rev-parse",ref+":"+str(PATH)).decode().strip(),"rights":RIGHTS,"count":756,"unit":"catalogue candidates, not verified issues","origin_path":str(PATH)})
    s["entries"].extend({"id":CID+":"+x["id"],"collection":CID,"url":x["source_url"],"rights":RIGHTS,"terms":TERMS,"kind":"newspaper_catalogue_candidate"} for x in d["items"])
    s["counts"][CID]=756
    i["entries"].append({"id":"medusa-oai-candidates-tb021","title":"Μέδουσα — 756 additional newspaper catalogue candidates","url":"https://www.searchculture.gr/aggregator/portal/collections/medusa","domain":"press","coverage":"Dates as declared by catalogue","scope":"Candidate catalogue records only; no confirmed issue counts, page extent, OCR, or title deduplication","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"pinned_oai_metadata","batch":"ATLAS-MASTER-TB-021"},"retrieval":"Exact provider IDs, CC0 metadata, exclusion of already indexed manifests","evidence":{"rows":756,"source_commit":REF,"data_commit":ref}})
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    assert sys.argv[1] in ("prepare","register")
    (prepare if sys.argv[1]=="prepare" else register)()
