#!/usr/bin/env python3
"""TB094: preserve verified source-local issue catalogue; do not redistribute OCR text."""
import collections, hashlib, json, pathlib, re, sys, urllib.parse
from atlas_05_tb047_publication import read,write,git,digest,A,R
P=A/"press_europeana_greek_issues_094.json"
Q=A/"tb094-acquisition-certified.json"
CORE=R/"search-core.js"
ART=pathlib.Path("/tmp/tb094-evidence")
BASE="b6e289f017ac7dfb854c77ca1b99e0c0ec3ec65a"
CID=P.stem
TERMS="https://europeana.atlassian.net/wiki/spaces/EF/pages/2324463617"
RIGHTS="Europeana metadata CC0; source-attributed factual OCR measurements only; no OCR text or images copied."
def regs():return [read(R/x) for x in ("collections.json","sources.json","research-intake.json")]
def baseline(c,s,i):
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(340,532565,21217,251)
def normalize():
    c,s,i=regs();baseline(c,s,i)
    assert not P.exists() and not Q.exists()
    r=read(ART/"acquisition-report.json");rows=read(ART/"europeana-ocr-inventory.json")
    assert r["base"]==BASE and len(rows)==17133 and len({x["id"] for x in rows})==17133
    assert [x["sha256"] for x in r["parquet"]]==["b3273370ea8ec7d751b88a476f2af8bc79dc4bf1fab19a85c4124cd06ef60e8d","14b27961f53e393dafc1b953e4fa288c55667f7cbf27f50cd88f74e2d94a1ff5","42fe323ac52df14f11adbb58ec2cc88637d68bc6ee1f8afb09a8c6f95cab0b14","af62ee44642aa4a238f32c8c2be65d034b543b3b759775c7b3e3ef93406c844e"]
    assert sum(x["bytes"] for x in r["parquet"])==48646265
    g=collections.defaultdict(list)
    for x in rows:
        u=x["issue_uri"];assert re.fullmatch(r"https://www\.europeana\.eu/item/9200300/BibliographicResource_\d+",u)
        assert x["id"].startswith(u+"/") and urllib.parse.urlparse(x["item_iiif_url"]).hostname=="iiif.onb.ac.at"
        assert x["language"]==["el"] and re.fullmatch(r"17\d\d-\d\d-\d\d|18\d\d-\d\d-\d\d",x["date"])
        assert "text" not in x and x["ocr_characters"]>=0
        if x["ocr_sha256"] is not None:assert re.fullmatch("[a-f0-9]{64}",x["ocr_sha256"])
        g[u].append(x)
    assert len(g)==2582 and len({x["ocr_sha256"] for x in rows if x["ocr_sha256"]})==17126
    existing={x["url"] for x in s["entries"]};items=[]
    names={"Ephemeris":"Εφημερίς","Hermes ho logios":"Ερμής ο Λόγιος","Eideseis dia ta anatolika mere":"Ειδήσεις διά τα Ανατολικά Μέρη","Philologikos telegraphos":"Φιλολογικός Τηλέγραφος","Ellēnikos tēlegraphos: ētoi eidēseis dia ta anatolika mere. Politikē, philologikē te emporikē ephēmeris":"Ελληνικός Τηλέγραφος"}
    for u,group in sorted(g.items()):
        assert u not in existing and len({(x["title"],x["date"]) for x in group})==1
        x=group[0];assert x["title"] in names
        pages=[dict(id=v["id"],ocr_sha256=v["ocr_sha256"],ocr_characters=v["ocr_characters"],mean_ocr=v["mean_ocr"]) for v in group]
        items.append(dict(id=u.split("/")[-1],url=u,title_as_catalogued=x["title"],title_el=names[x["title"]],date_as_catalogued=x["date"],source_iiif_links=sorted({v["item_iiif_url"] for v in group}),page_records=len(group),nonempty_ocr=sum(v["ocr_sha256"] is not None for v in group),pages=pages,whole_issue_verified=False,fulltext_stored=False,identity_status="source_local_not_canonical"))
    assert len({(x["title_as_catalogued"],x["date_as_catalogued"]) for x in items})==2582
    assert sum(x["page_records"] for x in items)==17133 and sum(x["nonempty_ocr"] for x in items)==17126
    write(P,dict(schema=1,kind="europeana_greek_issue_catalogue",metadata_license="CC0-1.0",terms=TERMS,rights=RIGHTS,artifact_id=16490266594,inventory_sha256=digest(ART/"europeana-ocr-inventory.json"),whole_issue_count=None,items=items))
    # Never publish ephemeral signed redirect URLs.
    for p in r["parquet"]:p.pop("final_url",None)
    r["artifact_id"]=16490266594;r["artifact_zip_sha256"]="4cccb3202f4c066923dd6ae664ffa1cd0f51e4f0392c49e9a934260d38be62ff"
    r["verified_factual_counts"]=dict(issues=2582,page_records=17133,nonempty_ocr=17126,unique_iiif_links=len({x["item_iiif_url"] for x in rows}),characters=sum(x["ocr_characters"] for x in rows))
    r["publication"]="Issue-level catalogue metadata and page-level OCR hashes/measurements only. No raw text, images, independent visual reference or gold truth."
    write(Q,r)
    core=CORE.read_text();marker=' case "press_legacy_catalogue":{'
    assert core.count(marker)==1 and 'case "press_europeana_greek_issues"' not in core
    adapter=r''' case "press_europeana_greek_issues":{
  if(d.schema!==1||d.kind!=="europeana_greek_issue_catalogue"||d.metadata_license!=="CC0-1.0"||d.whole_issue_count!==null||!Array.isArray(d.items)||d.items.length!==c.count)throw Error("Invalid Europeana issue catalogue");
  const seen=new Set(),pages=new Set();
  for(const x of d.items){
   if(!/^BibliographicResource_\d+$/.test(x.id)||seen.has(x.id)||x.url!=="https://www.europeana.eu/item/9200300/"+x.id||!/^\d{4}-\d{2}-\d{2}$/.test(x.date_as_catalogued)||!x.title_el||!x.title_as_catalogued||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||!Array.isArray(x.pages)||x.pages.length!==x.page_records||x.page_records<1)throw Error("Invalid Europeana issue");
   seen.add(x.id);let n=0;
   for(const p of x.pages){
    if(!p.id.startsWith(x.url+"/")||pages.has(p.id)||!Number.isInteger(p.ocr_characters)||p.ocr_characters<0||!(p.ocr_sha256===null||/^[a-f0-9]{64}$/.test(p.ocr_sha256))||(p.mean_ocr!==null&&(!(typeof p.mean_ocr==="number")||p.mean_ocr<0||p.mean_ocr>1)))throw Error("Invalid Europeana page evidence");
    pages.add(p.id);if(p.ocr_sha256!==null)n++;
   }
   if(n!==x.nonempty_ocr)throw Error("OCR count mismatch");
   add(x.id,x.title_el+" — "+x.date_as_catalogued,"Καταλογογραφική εγγραφή · "+x.page_records+" εγγραφές σελίδων · "+n+" μη κενά OCR στην πηγή · Κείμενο μη αποθηκευμένο · Πλήρες φύλλο μη πιστοποιημένο",x.url,{year:x.date_as_catalogued,rights:c.rights,terms:d.terms,attribution:"Europeana / Österreichische Nationalbibliothek / BigLAM",status:"europeana_issue_catalogue_attestation",keywords:[x.title_as_catalogued,"εφημερίδα περιοδικό τύπος",x.id]});
  }
 }break;
'''
    CORE.write_text(core.replace(marker,adapter+marker))
    print("TB094_NORMALIZE_PASS",len(items),len(rows))
def register():
    c,s,i=regs();baseline(c,s,i);p=read(P);ref=git("rev-parse","HEAD")
    label="Europeana — Ελληνόγλωσσος Τύπος 1790–1836 (καταλογογραφικές εγγραφές τευχών)"
    c["collections"].append(dict(id=CID,label=label,path=str(P).removeprefix("docs/"),adapter="press_europeana_greek_issues",domain="press",commit=ref,blob=git("rev-parse",ref+":"+str(P)),rights=RIGHTS,count=2582,unit="source-local catalogue issues, completeness not verified",origin_path=str(P)))
    for x in p["items"]:s["entries"].append(dict(id=CID+":"+x["id"],collection=CID,url=x["url"],rights=RIGHTS,terms=TERMS,kind="catalogue_attestation"))
    s["counts"][CID]=2582
    i["entries"].append(dict(id="europeana-greek-press-tb094",title=label,url="https://huggingface.co/datasets/biglam/europeana_newspapers",domain="press",coverage="1790-12-31 – 1836-12-31",status="integrated",rights=RIGHTS,scope="2582 source-local issue identifiers and 17133 page-level OCR measurement records; no copied fulltext or independent page images",collection=CID,provenance=dict(type="bulk_parquet_acquisition",batch="ATLAS-MASTER-TB-094"),retrieval="Four verified parquet shards, artifact 16490266594",evidence=dict(rows=2582,page_records=17133,nonempty_ocr=17126,data_commit=ref,artifact_id=16490266594)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len({x["id"] for x in s["entries"]}),len(i["entries"]))==(341,535147,23799,23799,252)
    for name,value in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/name,value)
    print("TB094_REGISTRY_PASS",535147,341,23799,252)
if __name__=="__main__":{"normalize":normalize,"register":register}[sys.argv[1]]()
