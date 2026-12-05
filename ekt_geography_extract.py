"""Extract only country/city affiliations from the pinned EKT source."""
import hashlib,json,urllib.request
from urllib.parse import urlparse
from rdflib import Graph,RDF,URIRef,Literal
from ekt_corporate_extract import URL,SHA,M
def main():
    with urllib.request.urlopen(URL,timeout=90) as response:
        if urlparse(response.geturl()).hostname not in ("www.semantics.gr","semantics.gr"):raise ValueError("host")
        raw=response.read(64*1024*1024+1)
    if len(raw)>64*1024*1024 or hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("source version")
    g=Graph().parse(data=raw,format="xml")
    ids=set(g.subjects(RDF.type,URIRef(M+"CorporateName")))
    rows=[]
    for s in sorted(ids,key=str):
        for a in g.objects(s,URIRef(M+"hasAffiliationAddress")):
            for field in ("city","country"):
                for o in g.objects(a,URIRef(M+field)):
                    if isinstance(o,(Literal,URIRef)):
                        rows.append({"uri":str(s),"path":[M+"hasAffiliationAddress",M+field],"value":str(o),"kind":"uri" if isinstance(o,URIRef) else "literal","lang":getattr(o,"language",None)})
    assert len(ids)==4156
    unique={json.dumps(r,sort_keys=True,ensure_ascii=False):r for r in rows}
    print(json.dumps({"source":URL,"source_sha256":SHA,"license":"CC BY-SA 4.0","license_url":"https://creativecommons.org/licenses/by-sa/4.0/","attribution":"National Documentation Centre (EKT), Corporate Bodies, Semantics.gr","scope":"Affiliation geography only; not historical headquarters or founding location. Dates unresolved. Selected fields converted to JSON.","count":len(unique),"records":[unique[k] for k in sorted(unique)]},ensure_ascii=False))
if __name__=="__main__":main()
