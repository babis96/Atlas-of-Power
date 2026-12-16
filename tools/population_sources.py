"""Bounded public historical sources; metadata never counted as entity evidence."""
import argparse, csv, hashlib, json, pathlib, re, time, urllib.error, urllib.parse, urllib.request, xml.etree.ElementTree as ET

SRU = "https://gallica.bnf.fr/SRU"
OAI = "https://oai.bnf.fr/oai2/OAIHandler"
WD = "https://query.wikidata.org/sparql"
DC = "{http://purl.org/dc/elements/1.1/}"
SR = "{http://www.loc.gov/zing/srw/}"
OA = "{http://www.openarchives.org/OAI/2.0/}"
ARK = re.compile(r"ark:/12148/[a-zA-Z0-9]+")
QID = re.compile(r"Q[1-9][0-9]*")

def fetch(base, params=None, limit=8_000_000, accept="*/*"):
    url=base+("?" + urllib.parse.urlencode(params) if params else "")
    for attempt in range(3):
        try:
            time.sleep(1)
            req=urllib.request.Request(url,headers={"User-Agent":"AtlasHistoricalResearch/1.0 (github.com/babis96/Atlas-of-Power)","Accept":accept})
            with urllib.request.urlopen(req,timeout=25) as r:
                body=r.read(limit+1)
            if len(body)>limit: raise ValueError("response too large")
            return body,url
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==2: raise
            delay=e.headers.get("Retry-After","")
            if delay.isdigit() and int(delay)>30: raise
            time.sleep(int(delay) if delay.isdigit() else 2**attempt)
        except (urllib.error.URLError,TimeoutError):
            if attempt==2: raise
            time.sleep(2**attempt)

def sru_page(raw):
    root=ET.fromstring(raw)
    if root.findall(".//{*}diagnostic"): raise ValueError("SRU diagnostic")
    rows=[]
    for rec in root.findall(".//"+SR+"record"):
        ids=[e.text or "" for e in rec.iter(DC+"identifier")]
        ark=next((m.group() for v in ids if (m:=ARK.search(v))),None)
        if ark:
            rows.append({"id":ark,"kind":"document_metadata","title":next((e.text for e in rec.iter(DC+"title")),None),"rights":[e.text for e in rec.iter(DC+"rights")],"source":"https://gallica.bnf.fr/"+ark})
    total=int(root.findtext(SR+"numberOfRecords","0"))
    nextpos=root.findtext(SR+"nextRecordPosition")
    return rows,total,int(nextpos) if nextpos else None

def oai_page(raw):
    root=ET.fromstring(raw)
    error=root.find(OA+"error")
    if error is not None:
        if error.get("code")=="noRecordsMatch": return [],None
        raise ValueError("OAI error: "+str(error.get("code")))
    rows=[]
    for rec in root.findall(".//"+OA+"record"):
        hdr=rec.find(OA+"header")
        if hdr is None or hdr.get("status")=="deleted": continue
        ident=hdr.findtext(OA+"identifier")
        if ident:
            rows.append({"id":ident,"kind":"document_metadata","title":next((e.text for e in rec.iter(DC+"title")),None),"rights":[e.text for e in rec.iter(DC+"rights")]})
    return rows,root.findtext(".//"+OA+"resumptionToken") or None

def iiif_pages(raw):
    m=json.loads(raw)
    canvases=m.get("items") or [c for seq in m.get("sequences",[]) for c in seq.get("canvases",[])]
    return [{"id":c.get("id") or c.get("@id"),"kind":"canvas_metadata","rights":m.get("rights") or m.get("license"),"source":m.get("id") or m.get("@id")} for c in canvases if c.get("id") or c.get("@id")]

def wd_query(kind, offset, size):
    if kind=="person":
        pattern='?item wdt:P31 wd:Q5; wdt:P27 wd:Q41; wdt:P570 ?date. FILTER(?date >= "1800-01-01T00:00:00Z"^^xsd:dateTime && ?date < "1983-01-01T00:00:00Z"^^xsd:dateTime)'
    else:
        pattern='VALUES ?type { wd:Q4830453 wd:Q783794 wd:Q43229 wd:Q3918 wd:Q167037 } ?item wdt:P31 ?type; wdt:P17 wd:Q41; wdt:P571 ?date. FILTER(?date < "1983-01-01T00:00:00Z"^^xsd:dateTime)'
    return 'SELECT DISTINCT ?item ?itemLabel WHERE { { SELECT DISTINCT ?item WHERE { '+pattern+' } ORDER BY ?item LIMIT '+str(size)+' OFFSET '+str(offset)+' } SERVICE wikibase:label { bd:serviceParam wikibase:language "el,en". } } ORDER BY ?item'

def wd_page(raw,kind):
    rows=[]
    for b in json.loads(raw)["results"]["bindings"]:
        q=b["item"]["value"].rsplit("/",1)[-1]
        name=b.get("itemLabel",{}).get("value","")
        if QID.fullmatch(q) and name and name!=q:
            rows.append({"id":q,"kind":kind,"name":name,"source":"https://www.wikidata.org/wiki/"+q,"license":"CC0","status":"external_candidate"})
    return rows

def save(out,raw,url):
    digest=hashlib.sha256(raw).hexdigest()
    p=out/"raw"/digest
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists(): p.write_bytes(raw)
    return {"url":url,"sha256":digest,"bytes":len(raw)}

def collect(a):
    a.out.mkdir(parents=True,exist_ok=True)
    rows={}; report={"requests":[],"errors":[]}
    def read(base,params=None,accept="*/*"):
        raw,url=fetch(base,params,accept=accept)
        report["requests"].append(save(a.out,raw,url))
        return raw
    def add(items):
        for row in items: rows[(row["kind"],row["id"])]=row
    for source in a.source:
        try:
            if source=="sru":
                pos=1
                for _ in range(a.pages):
                    items,total,nxt=sru_page(read(SRU,{"operation":"searchRetrieve","version":"1.2","query":a.query,"startRecord":pos,"maximumRecords":a.size}))
                    add(items)
                    if not nxt or nxt<=pos: break
                    pos=nxt
            elif source=="oai":
                token=None; seen=set()
                for _ in range(a.pages):
                    params={"verb":"ListRecords","resumptionToken":token} if token else {"verb":"ListRecords","metadataPrefix":"oai_dc","set":a.oai_set}
                    items,token=oai_page(read(OAI,params));add(items)
                    if not token or token in seen: break
                    seen.add(token)
            elif source=="iiif":
                if not a.ark or not ARK.fullmatch(a.ark): raise ValueError("valid --ark required")
                add(iiif_pages(read("https://gallica.bnf.fr/iiif/"+a.ark+"/manifest.json")))
            elif source=="wikidata":
                for kind in ("person","organization"):
                    for page in range(a.pages):
                        raw=read(WD,{"query":wd_query(kind,page*a.size,a.size),"format":"json"},"application/sparql-results+json")
                        items=wd_page(raw,kind);add(items)
                        if len(json.loads(raw)["results"]["bindings"])<a.size: break
        except Exception as e:
            report["errors"].append({"source":source,"error":str(e)})
    with (a.out/"rows.jsonl").open("w",encoding="utf-8") as f:
        for key,row in sorted(rows.items()): f.write(json.dumps(row,ensure_ascii=False)+"\n")
    report["counts"]={k:sum(r["kind"]==k for r in rows.values()) for k in sorted({r["kind"] for r in rows.values()})}
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"counts":report["counts"],"requests":len(report["requests"]),"errors":report["errors"]},ensure_ascii=False))
    return not report["errors"]

def self_test():
    sample=b'<srw:searchRetrieveResponse xmlns:srw="http://www.loc.gov/zing/srw/" xmlns:dc="http://purl.org/dc/elements/1.1/"><srw:numberOfRecords>2</srw:numberOfRecords><srw:nextRecordPosition>2</srw:nextRecordPosition><srw:record><dc:identifier>https://gallica.bnf.fr/ark:/12148/test1</dc:identifier><dc:title>Fixture</dc:title></srw:record></srw:searchRetrieveResponse>'
    rows,total,nxt=sru_page(sample)
    assert total==2 and nxt==2 and rows[0]["id"]=="ark:/12148/test1"
    sample=b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords><record><header><identifier>x</identifier></header></record><record><header status="deleted"><identifier>y</identifier></header></record><resumptionToken>next</resumptionToken></ListRecords></OAI-PMH>'
    rows,token=oai_page(sample)
    assert len(rows)==1 and token=="next"
    assert iiif_pages(b'{"id":"fixture","items":[{"id":"canvas1"}]}')[0]["id"]=="canvas1"
    assert iiif_pages(b'{"sequences":[{"canvases":[{"@id":"canvas2"}]}]}')[0]["id"]=="canvas2"
    assert wd_page(b'{"results":{"bindings":[{"item":{"value":"http://www.wikidata.org/entity/Q1"},"itemLabel":{"value":"Fixture"}}]}}',"person")[0]["status"]=="external_candidate"
    assert "LIMIT 10 OFFSET 20" in wd_query("person",20,10)
    print("PASS: six offline parser/query assertions; fixture data only")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--out",type=pathlib.Path)
    p.add_argument("--source",action="append",choices=["sru","oai","iiif","wikidata"],default=[])
    p.add_argument("--pages",type=int,default=2)
    p.add_argument("--size",type=int,default=50)
    p.add_argument("--query",default='dc.title all "annuaire" and dc.title all "Grèce"')
    p.add_argument("--oai-set",default="gallica:typedoc:livres")
    p.add_argument("--ark")
    a=p.parse_args()
    if a.self_test: self_test()
    else:
        if not a.out or not a.source or not 1<=a.pages<=20 or not 1<=a.size<=200: p.error("require out, source, pages 1-20, size 1-200")
        raise SystemExit(0 if collect(a) else 1)
