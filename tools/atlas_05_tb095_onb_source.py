#!/usr/bin/env python3
"""TB095: bounded public-domain ONB source verification and official gazette acquisition."""
import bz2,csv,io,json,hashlib,collections,re,urllib.request,urllib.parse,concurrent.futures,xml.etree.ElementTree as ET
from pathlib import Path
from atlas_05_tb094_acquisition import get
OUT=Path("tb095-results");OUT.mkdir(exist_ok=True)
BASE="84e14f1bf9653180b1e7e16e524b73e7dbcda191"
CODES={"etg","ptg","eph","lgh","eam"}
LABS="https://labs.onb.ac.at/en/datasets/anno/"
def clean(r):
    r.pop("final_url",None)
    return r
def save(p,x):
    (OUT/p).write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
def csv_source(kind):
    url="https://labs.onb.ac.at/gitlab/labs-team/raw-metadata/raw/master/anno_labs_"+kind+".csv.bz2?inline=false"
    r,b=get(kind,url,32_000_000);clean(r)
    if not b:return r,[]
    try:
        # Bounded decompression, no unbounded allocation.
        d=bz2.BZ2Decompressor();data=d.decompress(b,max_length=150_000_001)
        assert d.eof and len(data)<=150_000_000
        t=data.decode("utf-8-sig");dialect=csv.Sniffer().sniff(t[:16384],delimiters=",;\t")
        reader=csv.DictReader(io.StringIO(t),dialect=dialect);r["fields"]=reader.fieldnames
        selected=[];n=0
        for row in reader:
            n+=1
            if any(isinstance(v,str) and (v in CODES or re.search(r"(?:^|[/_])(?:etg|ptg|eph|lgh|eam)\d{8}(?:$|[/_])",v)) for v in row.values()):
                selected.append(row)
        r.update(rows=n,selected=len(selected))
        return r,selected
    except Exception as e:r["parse_error"]=str(e);return r,[]
def declared_rights(m):
    return [str(m.get(k,"")) for k in ("rights","license") if m.get(k)]
def sample(x):
    url=x["source_iiif_links"][0]
    m=re.search(r"/images/ANNO/([a-z]+\d{8})/",url)
    if not m:return {"issue":x["id"],"error":"unsupported identifier"}
    aid=m.group(1);ie="ANNO_"+aid
    rep={"issue":x["id"],"aid":aid,"title":x["title_el"],"europeana_page_records":x["page_records"]}
    r,b=get(aid+"-manifest","https://api.onb.ac.at/iiif/presentation/v3/manifest/"+ie,4_000_000)
    rep["manifest"]=clean(r)
    if not b:return rep
    try:
        j=json.loads(b);assert j.get("type")=="Manifest" and isinstance(j.get("items"),list)
        rights=declared_rights(j)
        pd=any(re.search(r"https?://creativecommons.org/publicdomain/(?:mark|zero)/1.0",v) for v in rights)
        rep.update(rights=rights,manifest_canvases=len(j["items"]),public_domain_explicit=pd)
        if not pd:return rep
        # The provider's manifest supplies the object-level rights gate.
        (OUT/(aid+"-manifest.json")).write_bytes(b)
        rr,xml=get(aid+"-alto1","https://api.onb.ac.at/rest/v1/ie/"+ie+"/alto/1",3_000_000)
        rep["alto"]=clean(rr)
        if xml:
            root=ET.fromstring(xml);assert root.tag.split("}")[-1].lower()=="alto"
            strings=[e.get("CONTENT") for e in root.iter() if e.tag.split("}")[-1]=="String" and e.get("CONTENT")]
            rep["alto_words"]=len(strings);rep["alto_chars"]=sum(map(len,strings))
            (OUT/(aid+"-page1.alto.xml")).write_bytes(xml)
    except Exception as e:rep["parse_error"]=str(e)
    return rep
def main():
    report={"schema":1,"batch":"ATLAS-MASTER-TB-095","base":BASE,"rights_sources":[LABS,"https://labs.onb.ac.at/en/terms/","https://api.onb.ac.at/"],"policy":"Metadata CC0; raw manifest and ALTO retained only for explicit item-level public domain mark/CC0. No automatic production publication."}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as p:
        results=list(p.map(csv_source,["titles","issues"]))
    report["metadata"]=[r for r,_ in results]
    for k,(_,rows) in zip(["titles","issues"],results):save("onb-"+k+"-selected.json",rows)
    catalog=json.loads(Path("docs/atlas-05/press_europeana_greek_issues_094.json").read_text())
    assert len(catalog["items"])==2582
    g=collections.defaultdict(list)
    for x in catalog["items"]:g[x["title_as_catalogued"]].append(x)
    picks=[x for title,items in sorted(g.items()) for x in [sorted(items,key=lambda q:q["date_as_catalogued"])[0],sorted(items,key=lambda q:q["date_as_catalogued"])[-1]]]
    assert len(picks)==10 and len({x["id"] for x in picks})==10
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as p:report["samples"]=list(p.map(sample,picks))
    url="https://api.et.gr/apiFEK/1/1923/302/pdf"
    r,b=get("gazette-A-302-1923",url,45_000_000,"application/pdf")
    report["gazette"]=clean(r);report["gazette"]["pdf_signature"]=bool(b and b.startswith(b"%PDF-"))
    if report["gazette"]["pdf_signature"]:(OUT/"gazette-A-302-1923.pdf").write_bytes(b)
    report["counts"]={"selected_metadata_rows":sum(len(rs) for _,rs in results),"manifest_success":sum("manifest_canvases" in x for x in report["samples"]),"explicit_pd":sum(x.get("public_domain_explicit",False) for x in report["samples"]),"alto_success":sum("alto_words" in x for x in report["samples"])}
    save("source-report.json",report)
    print("TB095_SOURCE_RESULTS",json.dumps(report["counts"]),json.dumps(report["gazette"],ensure_ascii=False))
if __name__=="__main__":main()
