"""Extract source-declared corporate authority links, without identity merges."""
import hashlib,json,urllib.request
from urllib.parse import urlparse
from rdflib import Graph,RDF,URIRef,Literal
from collections import Counter
URL="https://www.semantics.gr/authorities/vocabularies/organizations/xml"
SHA="067cdda322974c4b71737d244a717a0fb61ac58fedd20a7a744bb04d41975545"
M="http://www.loc.gov/mads/rdf/v1#"
E="https://www.semantics.gr/authorities/schemanamespaces/ekt#"
REL={M+x for x in ("hasCorporateSubsidiaryAuthority","hasCorporateParentAuthority","hasLaterEstablishedForm","hasEarlierEstablishedForm","hasRelatedAuthority")}|{E+x for x in ("hadCorporateParentAuthority","hadCorporateSubsidiaryAuthority","productOfSplit","splitInto","absordedBy","absorded","productOfMerger","componentΟfΜerger")}
def extract(raw):
    g=Graph().parse(data=raw,format="xml")
    ids={s for s in g.subjects(RDF.type,URIRef(M+"CorporateName")) if isinstance(s,URIRef)}
    rows=[]
    for s in sorted(ids,key=str):
        labels=[{"value":str(o),"lang":o.language} for o in g.objects(s,URIRef(M+"authoritativeLabel")) if isinstance(o,Literal)]
        rows.append({"uri":str(s),"labels":sorted(labels,key=lambda x:(x["lang"] or "",x["value"])),"types":sorted(str(o) for o in g.objects(s,URIRef(E+"corporateType")) if isinstance(o,URIRef)),"scope":"geography and historical dates unverified"})
    edges=sorted({(str(s),str(p),str(o)) for s,p,o in g if s in ids and str(p) in REL and isinstance(o,URIRef)})
    return {"source":URL,"source_sha256":hashlib.sha256(raw).hexdigest(),"attribution":"National Documentation Centre (EKT), Corporate Bodies / Συλλογικά Όργανα, Semantics.gr","license":"CC BY-SA 4.0","license_url":"https://creativecommons.org/licenses/by-sa/4.0/","license_evidence":"https://www.semantics.gr/authorities/vocabularies/organizations/vocabulary-entries?language=en","changes":"Selected authoritative labels, types and explicit URI relationships; JSON conversion; no inferred ownership, dates, geography or identity merges. Derived collection CC BY-SA 4.0.","records":rows,"relations":[{"subject":s,"predicate":p,"object":o,"internal_target":URIRef(o) in ids} for s,p,o in edges],"counts":{"records":len(rows),"relations":len(edges),"predicates":dict(Counter(p for s,p,o in edges))}}
def main():
    with urllib.request.urlopen(URL,timeout=90) as r:
        if urlparse(r.geturl()).hostname not in ("www.semantics.gr","semantics.gr"):raise ValueError("unexpected host")
        raw=r.read(64*1024*1024+1)
    if len(raw)>64*1024*1024 or hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("source version mismatch")
    d=extract(raw)
    if d["counts"]["records"]!=4156 or not d["relations"]:raise ValueError("unexpected count")
    print(json.dumps(d,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
