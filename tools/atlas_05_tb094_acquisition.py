#!/usr/bin/env python3
"""TB094 bounded acquisition, public sources only. No raw text or images published."""
import concurrent.futures as cf, hashlib, json, pathlib, re, time, urllib.request, urllib.error, urllib.parse, xml.etree.ElementTree as ET, collections
OUT=pathlib.Path("tb094-results"); OUT.mkdir(exist_ok=True)
TMP=pathlib.Path("/tmp/atlas-tb094"); TMP.mkdir(exist_ok=True)
BASE="b6e289f017ac7dfb854c77ca1b99e0c0ec3ec65a"
def get(name,url,cap=8_000_000,accept="*/*"):
    report={"name":name,"url":url}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Atlas-of-Power academic research / bounded public-source acquisition","Accept":accept})
        with urllib.request.urlopen(req,timeout=22) as r:
            report.update(http=r.status,final_url=r.url,content_type=r.headers.get("Content-Type",""))
            data=r.read(cap+1)
        if len(data)>cap: raise ValueError("response exceeds cap")
        report.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        return report,data
    except Exception as e:
        report.update(error=str(e));return report,None
def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n")
def oai(name,url):
    rep,data=get(name,url,2_000_000)
    if data:
        try:
            root=ET.fromstring(data); ns={"o":"http://www.openarchives.org/OAI/2.0/"}
            assert root.tag=="{http://www.openarchives.org/OAI/2.0/}OAI-PMH"
            rep["oai_sets"]=[{"spec":x.findtext("o:setSpec",namespaces=ns),"name":x.findtext("o:setName",namespaces=ns)} for x in root.findall(".//o:set",ns)]
            rep["oai_errors"]=[x.text for x in root.findall("o:error",ns)]
        except Exception as e:rep["parse_error"]=str(e)
    return rep
def parquet(decade):
    import pyarrow.parquet as pq
    url="https://huggingface.co/datasets/biglam/europeana_newspapers/resolve/main/data/el-"+str(decade)+".parquet"
    rep,data=get("el-"+str(decade),url,32_000_000)
    if data is None:return rep,[]
    try:
        assert data[:4]==data[-4:]==b"PAR1"
        p=TMP/("el-"+str(decade)+".parquet");p.write_bytes(data)
        f=pq.ParquetFile(p);cols=["id","issue_uri","title","date","language","item_iiif_url","text","mean_ocr"]
        assert set(cols)<=set(f.schema_arrow.names)
        seen=set();rows=[]; nonempty=0; invalid=0
        for batch in f.iter_batches(columns=cols,batch_size=256):
            for x in batch.to_pylist():
                key=x["id"];txt=x["text"]
                if not isinstance(key,str) or not key or key in seen:invalid+=1;continue
                seen.add(key)
                if isinstance(txt,str) and txt.strip():nonempty+=1
                conf=x["mean_ocr"]
                if conf is not None and not 0<=conf<=1:conf=None
                rows.append(dict(id=key,issue_uri=x["issue_uri"],title=x["title"],date=str(x["date"]) if x["date"] is not None else None,language=x["language"],item_iiif_url=x["item_iiif_url"],ocr_sha256=hashlib.sha256(txt.encode()).hexdigest() if isinstance(txt,str) and txt.strip() else None,ocr_characters=len(txt) if isinstance(txt,str) else 0,mean_ocr=conf,decade=decade))
        rep.update(parquet_rows=f.metadata.num_rows,unique_ids=len(seen),invalid_or_duplicate=invalid,nonempty_ocr=nonempty,titles=dict(collections.Counter(str(x["title"]) for x in rows)),dataset_ids=dict(collections.Counter(str(x["issue_uri"]).split("/")[3] if str(x["issue_uri"]).startswith("http") and len(str(x["issue_uri"]).split("/"))>3 else "unknown" for x in rows)))
        assert f.metadata.num_rows==len(rows)+invalid
        return rep,rows
    except Exception as e:rep["parse_error"]=str(e);return rep,[]
def main():
    report={"schema":1,"batch":"ATLAS-MASTER-TB-094","base":BASE,"rights":{"upstream":"https://europeana.atlassian.net/wiki/spaces/EF/pages/2324463617","upstream_metadata":"CC0","upstream_fulltext":"Public Domain Mark","derivative_card":"https://huggingface.co/datasets/biglam/europeana_newspapers/blob/main/README.md","derivative_license":"not specified; retain only metadata, hashes and OCR measurements until object-level provenance and terms checked"},"publication":"no production changes; no raw OCR text or scans uploaded; no holdout hashes added"}
    # Four public, small, explicitly listed Greek shards, no credentials.
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(parquet,[1790,1810,1820,1830]))
    rows=[x for _,rs in results for x in rs];ids=[x["id"] for x in rows]
    report["parquet"]=[r for r,_ in results]
    report["ocr_inventory"]={"rows":len(rows),"unique_page_ids":len(set(ids)),"unique_issue_uris":len({x["issue_uri"] for x in rows if x["issue_uri"]}),"nonempty_ocr_pages":sum(x["ocr_sha256"] is not None for x in rows),"unique_nonempty_text_hashes":len({x["ocr_sha256"] for x in rows if x["ocr_sha256"]}),"distinct_titles":sorted({str(x["title"]) for x in rows})}
    assert len(ids)==len(set(ids)), "cross-shard duplicate page IDs"
    save("europeana-ocr-inventory.json",rows)
    endpoints=[
        ("lekythos-old","https://lekythos.library.ucy.ac.cy/oai/request?verb=ListSets"),
        ("lekythos-server","https://lekythos.library.ucy.ac.cy/server/oai/request?verb=ListSets"),
        ("amorgos-oai","https://amorgoslib.repository.gr/oai?verb=ListSets"),
        ("searchculture-oai","https://www.searchculture.gr/aggregator/oai?verb=Identify"),
        ("openarchives-oai","https://www.openarchives.gr/aggregator-openarchives/oai?verb=Identify")]
    with cf.ThreadPoolExecutor(max_workers=3) as pool:report["oai_probes"]=list(pool.map(lambda x:oai(*x),endpoints))
    gazette_url="https://www.et.gr/api/DownloadFeksApi/?fek_pdf=19230100302"
    rep,data=get("gazette-1923-A-302",gazette_url,40_000_000)
    if data and data.startswith(b"%PDF-"):
        (TMP/"gazette-1923-A-302.pdf").write_bytes(data)
        rep["pdf_signature"]=True
        import subprocess
        info=subprocess.run(["pdfinfo",str(TMP/"gazette-1923-A-302.pdf")],capture_output=True,text=True,timeout=15)
        rep["pdfinfo"]=info.stdout[:3000];rep["pdfinfo_exit"]=info.returncode
        # Header and page content identity must be independently reviewed before reuse.
        (OUT/"gazette-1923-A-302.pdf").write_bytes(data)
    else:rep["pdf_signature"]=False
    report["gazette"]=rep
    # Public item landing page; no invented file paths or login bypass.
    am=[]
    for n in (10032,9895,10020,9992,9452):
        u="https://www.searchculture.gr/aggregator/edm/amorgos_rep/000159-"+str(n)
        rep,data=get("amorgos-"+str(n),u,3_000_000,"text/html")
        if data:
            t=data.decode("utf-8","replace")
            rep["cc0_marker"]=bool(re.search(r"creativecommons.org/publicdomain/zero/1.0|Public Domain CC0",t,re.I))
            rep["provider_links"]=sorted(set(re.findall(r'https?://amorgoslib\.repository\.gr/[^"\s<>]+',t)))[:20]
        am.append(rep);time.sleep(.5)
    report["amorgos"]=am
    save("acquisition-report.json",report)
    print("TB094_ACQUISITION",json.dumps({k:report[k] for k in ("ocr_inventory","gazette")},ensure_ascii=False))
if __name__=="__main__":main()
