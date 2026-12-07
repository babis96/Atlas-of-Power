#!/usr/bin/env python3
"""Import only audited CC0 catalogue metadata; never download protected content."""
import collections,hashlib,json,pathlib,subprocess,sys
P=pathlib.Path;D=P("docs/atlas-05");R=P("docs/atlas-02")
REF="906b7733a9c76114e1c9f7ce08bf33e80acf2cde"
BASE="research/greek_press/"
TERMS="https://www.searchculture.gr/aggregator/portal/help"
RIGHTS="SearchCulture catalogue metadata CC0 1.0; linked objects retain item-specific rights; no content copied"
EXPECTED={"periodical":1608,"clipping":58,"newspaper_part":57,"newspaper_candidate":11,"official_publication_review":1445}
def git(*a):return subprocess.check_output(["git",*a])
def read(p):return json.loads(p.read_bytes())
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def prepare(upstream):
    upstream=P(upstream)
    raw=(upstream/"qa_008/press_candidates.jsonl").read_bytes()
    candidates=[json.loads(l) for l in raw.splitlines() if l.strip()]
    summary=read(upstream/"qa_008/summary.json")
    assert collections.Counter(x["category"] for x in candidates)==EXPECTED
    assert len({x["provider_key"] for x in candidates})==3179
    source={}
    for p in (upstream/"ekt_metadata").glob("*/*.jsonl"):
        for l in p.read_bytes().splitlines():
            if not l.strip():continue
            x=json.loads(l);k=x["canonical_provider_key"]
            assert k not in source and x["metadata_license"]=="CC0-1.0" and not x["deleted"] and not x["fulltext_stored"]
            source[k]=x
    assert len(source)==18843
    overlaps=collections.defaultdict(list)
    for x in summary["legacy_exact_overlaps"]:overlaps[x["key"]].append(x["legacy_id"])
    grouped=collections.defaultdict(list)
    for x in candidates:
        k=x["provider_key"];s=source[k]
        for field in ("dataset","titles","dates","types","item_rights","source_links"):assert x[field]==s[field]
        assert x["whole_issue_verified"] is False
        assert s["id"]=="oai:searchculture.gr:/"+k
        grouped[x["category"]].append(dict(x,metadata_license=s["metadata_license"],oai_id=s["id"],legacy_exact_overlaps=overlaps[k]))
    output=[]
    for category,items in sorted(grouped.items()):
        cid="press_ekt_"+category+"_022";p=D/(cid+".json")
        assert not p.exists()
        write(p,{"schema":1,"kind":"ekt_press_catalogue","category":category,"source_commit":REF,"source_path":BASE+"qa_008/press_candidates.jsonl","source_sha256":hashlib.sha256(raw).hexdigest(),"terms":TERMS,"rights":RIGHTS,"items":items,"whole_issue_count":None,"ocr":None})
        output.append({"id":cid,"path":str(p),"count":len(items),"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"category":category})
    write(D/"tb022-ekt-manifest.json",{"schema":1,"source_commit":REF,"source_sha256":hashlib.sha256(raw).hexdigest(),"source_rows":18843,"candidate_rows":3179,"collections":output,"legacy_overlaps":summary["legacy_exact_overlaps"],"whole_issue_count":None,"ocr_rows":0,"rights":RIGHTS})
def register():
    ref=git("rev-parse","HEAD").decode().strip()
    cp=R/"collections.json";sp=R/"sources.json";ip=R/"research-intake.json";c,s,i=read(cp),read(sp),read(ip)
    m=read(D/"tb022-ekt-manifest.json")
    labels={"periodical":"Περιοδικά","clipping":"Αποκόμματα","newspaper_part":"Τμήματα εφημερίδων","newspaper_candidate":"Υποψήφια τεκμήρια εφημερίδων","official_publication_review":"Επίσημες εκδόσεις προς εξέταση"}
    assert sum(x["count"] for x in c["collections"])==518118
    for v in m["collections"]:
        cid=v["id"];p=v["path"];d=read(P(p))
        assert cid not in {x["id"] for x in c["collections"]}
        c["collections"].append({"id":cid,"label":"ΕΚΤ — "+labels[v["category"]],"path":p.removeprefix("docs/"),"adapter":"press_ekt_compact","domain":"press","commit":ref,"blob":git("rev-parse",ref+":"+p).decode().strip(),"rights":RIGHTS,"count":v["count"],"unit":"catalogue objects, not issues","origin_path":p})
        s["entries"].extend({"id":cid+":"+x["provider_key"],"collection":cid,"url":"https://www.searchculture.gr/aggregator/edm/"+x["provider_key"],"rights":RIGHTS,"terms":TERMS,"kind":v["category"]} for x in d["items"])
        s["counts"][cid]=v["count"]
        i["entries"].append({"id":cid.replace("_","-"),"title":"ΕΚΤ — "+labels[v["category"]],"url":"https://www.searchculture.gr/aggregator/portal","domain":"press","coverage":"Dates as catalogued","scope":"Source-local catalogue metadata; not verified issues; overlaps retained","status":"integrated","rights":RIGHTS,"collection":cid,"provenance":{"type":"pinned_oai_metadata","batch":"ATLAS-MASTER-TB-022"},"retrieval":"Exact match to original CC0 OAI rows; category and item rights preserved","evidence":{"rows":v["count"],"source_commit":REF,"data_commit":ref}})
    assert sum(x["count"] for x in c["collections"])==521297
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(sys.argv[2])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("mode")
