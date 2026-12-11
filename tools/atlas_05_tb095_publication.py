#!/usr/bin/env python3
"""TB095 continuation: exact ONB identifier crosswalk, catalogue-only publication."""
import collections,re,json,hashlib,sys
from pathlib import Path
from atlas_05_tb047_publication import read,write,git,digest,A,R
P=A/"press_onb_greek_supplement_095.json"
Q=A/"tb095-source-reconciliation.json"
OLD=A/"press_europeana_greek_issues_094.json"
CORE=R/"search-core.js"
ART=Path("/tmp/tb095-evidence")
CID=P.stem
RIGHTS="ÖNB Labs / Österreichische Nationalbibliothek; metadata CC0, dataset objects Public Domain Mark; no copied fulltext or images."
TERMS="https://labs.onb.ac.at/en/terms/"
def regs():return [read(R/x) for x in ("collections.json","sources.json","research-intake.json")]
def baseline(c,s,i):
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(341,535147,23799,252)
def normalize():
    c,s,i=regs();baseline(c,s,i)
    assert not P.exists() and not Q.exists()
    r=read(ART/"source-report.json")
    rows=read(ART/"onb-issues-selected.json")
    assert r["base"]=="84e14f1bf9653180b1e7e16e524b73e7dbcda191"
    assert len(rows)==len({x["manifest_id"] for x in rows})==2648
    assert [x["sha256"] for x in r["metadata"]]==["199ecb0558a3ec51ad4bd039a5c8ce68a370a009e6670c32ba5e0488c79cb7be","9dab84a133e117bda1565f77649cbbb33d7c78bdf9a5da882ae715fad19e2325"]
    assert digest(ART/"gazette-A-302-1923.pdf")=="80423cd20b76f9e2c57f07393cb0787ee349b5d41b7f33532e7b7870602c3ec7"
    existing=set()
    for x in read(OLD)["items"]:
        assert len(x["source_iiif_links"])==1
        match=re.search(r"/images/ANNO/([a-z]+\d{8})/",x["source_iiif_links"][0]);assert match
        existing.add(match[1])
    assert len(existing)==2582 and existing<={x["manifest_id"] for x in rows}
    names={"eph":"Εφημερίς","lgh":"Ερμής ο Λόγιος","etg":"Ελληνικός Τηλέγραφος","ptg":"Φιλολογικός Τηλέγραφος","eam":"Ειδήσεις διά τα Ανατολικά Μέρη"}
    fresh=[]
    for x in rows:
        k=x["manifest_id"]
        if k in existing:continue
        aid=x["aid"];assert aid in names and k.startswith(aid) and re.fullmatch(r"[a-z]{3}\d{4}(?:\d{4}|bl\d{2})",k)
        assert x["languages"]=="el" and x["has_ocr"] in ("0","1")
        assert x["dc_title_additional"] in ("","Inhaltsverzeichnis")
        u="https://api.onb.ac.at/iiif/presentation/v3/manifest/ANNO_"+k
        assert not any(v["url"]==u or k in v["id"] for v in s["entries"])
        fresh.append(dict(id=k,url=u,title_el=names[aid],title_as_catalogued=x["dc_title"],date_as_catalogued=x["dc_date"],kind="index" if x["dc_title_additional"] else "issue_catalogue",page_count=int(x["page_count"]),provider_ocr_flag=x["has_ocr"]=="1",catalogue_url=x["link_old"],pdf_link_as_catalogued=x["link_pdf"],whole_issue_verified=False,fulltext_stored=False,identity_status="source_local_not_canonical"))
    assert len(fresh)==66 and sum(x["page_count"] for x in fresh)==904
    assert collections.Counter(x["kind"] for x in fresh)=={"index":60,"issue_catalogue":6}
    assert sum(x["provider_ocr_flag"] for x in fresh)==6
    write(P,dict(schema=1,kind="onb_greek_supplement_catalogue",metadata_license="CC0-1.0",terms=TERMS,rights=RIGHTS,artifact_id=16490247712,items=fresh,whole_issue_count=None))
    write(Q,dict(schema=1,batch="ATLAS-MASTER-TB-095",artifact=16490247712,artifact_zip_sha256="349e225bf4771f7b669d929ada52ca67bf5b94a5fe6e3881c364b44a803b9477",provider_rows=2648,matched_europeana_ids=2582,unmatched=66,unmatched_indexes=60,unmatched_issue_catalogue=6,unmatched_catalogue_pages=904,gazette=dict(url=r["gazette"]["url"],sha256=r["gazette"]["sha256"],bytes=121084,pdf_pages=2,visual_review="Page 1 printed 2167, 22 October 1923, issue 302, decree dated 18 October; footnote announces statistical tables with separate pagination. Page 2 blank. Tables absent from API response; seek separately paginated supplement."),manifest_samples=r["samples"],policy="Metadata only; no OCR or reference hashes added. No assumed whole-issue identity or complete tables."))
    core=CORE.read_text();marker=' case "press_legacy_catalogue":{';assert core.count(marker)==1
    adapter=r''' case "press_onb_greek_supplement":{
  if(d.schema!==1||d.kind!=="onb_greek_supplement_catalogue"||d.metadata_license!=="CC0-1.0"||d.whole_issue_count!==null||!Array.isArray(d.items)||d.items.length!==c.count)throw Error("Invalid ONB catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^[a-z]{3}\d{4}(?:\d{4}|bl\d{2})$/.test(x.id)||seen.has(x.id)||x.url!=="https://api.onb.ac.at/iiif/presentation/v3/manifest/ANNO_"+x.id||!["index","issue_catalogue"].includes(x.kind)||!Number.isInteger(x.page_count)||x.page_count<1||typeof x.provider_ocr_flag!=="boolean"||x.fulltext_stored!==false||x.whole_issue_verified!==false||x.identity_status!=="source_local_not_canonical")throw Error("Invalid ONB item");
   seen.add(x.id);const kind=x.kind==="index"?"Ευρετήριο":"Καταλογογραφική εγγραφή τεύχους";
   add(x.id,x.title_el+" — "+x.date_as_catalogued,kind+" · "+x.page_count+" καταλογογραφημένες σελίδες · "+(x.provider_ocr_flag?"OCR δηλωμένο από τον πάροχο":"OCR μη δηλωμένο")+" · Κείμενο μη αποθηκευμένο",x.url,{year:x.date_as_catalogued,rights:c.rights,terms:d.terms,attribution:"ÖNB Labs / Österreichische Nationalbibliothek",status:"onb_supplement_catalogue_attestation",keywords:[x.title_as_catalogued,x.id,kind]});
  }
 }break;
'''
    CORE.write_text(core.replace(marker,adapter+marker))
    print("TB095_CROSSWALK_PASS",2582,66,904)
def register():
    c,s,i=regs();baseline(c,s,i);p=read(P);ref=git("rev-parse","HEAD")
    label="ÖNB Labs — συμπληρωματικός ελληνικός ιστορικός Τύπος (ευρετήρια και τεύχη)"
    c["collections"].append(dict(id=CID,label=label,path=str(P).removeprefix("docs/"),adapter="press_onb_greek_supplement",domain="press",commit=ref,blob=git("rev-parse",ref+":"+str(P)),rights=RIGHTS,count=66,unit="source-local catalogue objects, not all issues",origin_path=str(P)))
    for x in p["items"]:s["entries"].append(dict(id=CID+":"+x["id"],collection=CID,url=x["url"],rights=RIGHTS,terms=TERMS,kind="catalogue_attestation"))
    s["counts"][CID]=66
    i["entries"].append(dict(id="onb-greek-supplement-tb095",title=label,url="https://labs.onb.ac.at/en/datasets/anno/",domain="press",coverage="1791–1832",status="integrated",rights=RIGHTS,scope="66 source-local objects: 60 indexes, 6 issue catalogue records; no OCR text copied; deduplicated against 2582 Europeana ONB IDs",collection=CID,provenance=dict(type="bulk_provider_csv_acquisition",batch="ATLAS-MASTER-TB-095"),retrieval="Official ONB metadata CSV, artifact 16490247712",evidence=dict(rows=66,data_commit=ref,artifact_id=16490247712)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len({x["id"] for x in s["entries"]}),len(i["entries"]))==(342,535213,23865,23865,253)
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
    print("TB095_REGISTRY_PASS",535213,342,23865,253)
if __name__=="__main__":{"normalize":normalize,"register":register}[sys.argv[1]]()
