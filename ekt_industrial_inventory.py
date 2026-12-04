"""Read-only aggregate inventory check for the published CC0 EKT OAI set."""
import hashlib, json, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET
BASE="https://aggregator.ekt.gr/aggregator-oai/request"
SET="pandektis_industrial"
NS={"o":"http://www.openarchives.org/OAI/2.0/"}
MAX_PAGE=16*1024*1024
MAX_PAGES=50

def parse_page(raw):
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("DTD not allowed")
    root=ET.fromstring(raw)
    if root.tag!="{"+NS["o"]+"}OAI-PMH":
        raise ValueError("unexpected envelope")
    if root.find("o:error",NS) is not None:
        raise ValueError("OAI error")
    listing=root.find("o:ListRecords",NS)
    if listing is None: raise ValueError("no records")
    ids=[]; deleted=0
    for r in listing.findall("o:record",NS):
        header=r.find("o:header",NS)
        if header is None: raise ValueError("missing header")
        ident=header.findtext("o:identifier",namespaces=NS)
        if not ident: raise ValueError("missing identifier")
        if header.get("status")=="deleted":
            deleted+=1; continue
        if r.find("o:metadata",NS) is None: raise ValueError("missing metadata")
        ids.append(ident)
    token=listing.find("o:resumptionToken",NS)
    return ids,deleted,(token.text or "").strip() if token is not None else "",int(token.get("completeListSize")) if token is not None and token.get("completeListSize") is not None else None

def collect(fetch, pause=lambda:time.sleep(1)):
    args={"verb":"ListRecords","metadataPrefix":"edm","set":SET}
    seen=set(); tokens=set(); deleted=0; hashes=[]; expected=None
    for _ in range(MAX_PAGES):
        raw=fetch(args); ids,n,token,total=parse_page(raw)
        if len(set(ids))!=len(ids) or seen.intersection(ids): raise ValueError("duplicate live record")
        seen.update(ids); deleted+=n; hashes.append(hashlib.sha256(raw).hexdigest())
        if total is not None:
            if expected is not None and expected!=total: raise ValueError("list size changed")
            expected=total
        if not token:
            if expected is not None and len(seen)+deleted!=expected: raise ValueError("incomplete inventory")
            return {"schema":1,"collection":SET,"live_records":len(seen),"deleted_headers":deleted,"pages":len(hashes),"page_sha256":hashes,"server_reported_total":expected,"catalog_reported_total":1644,"metadata_license":"CC0 1.0","source":"https://data-admin.ekt.gr/dataset/pandektis-industrial","coverage_note":"Counts of cultural-object metadata records, not businesses or people"}
        if token in tokens: raise ValueError("repeated token")
        tokens.add(token);args={"verb":"ListRecords","resumptionToken":token};pause()
    raise ValueError("page budget reached; no complete inventory")

def fetch(args):
    req=urllib.request.Request(BASE+"?"+urllib.parse.urlencode(args),headers={"User-Agent":"Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req,timeout=45) as r:
        if not r.geturl().startswith(BASE+"?"): raise ValueError("unexpected destination")
        raw=r.read(MAX_PAGE+1)
    if len(raw)>MAX_PAGE: raise ValueError("page exceeds budget")
    return raw
if __name__=="__main__":
    print(json.dumps(collect(fetch),indent=2))
