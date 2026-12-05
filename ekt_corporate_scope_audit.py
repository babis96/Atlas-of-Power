"""Audit explicitly available temporal/geographic corporate metadata."""
import json,hashlib,urllib.request
from urllib.parse import urlparse
from collections import Counter
from rdflib import Graph,RDF,URIRef,Literal,BNode
from ekt_corporate_extract import URL,SHA,M
def main():
    with urllib.request.urlopen(URL,timeout=90) as response:
        if urlparse(response.geturl()).hostname not in ("www.semantics.gr","semantics.gr"):raise ValueError("host")
        raw=response.read(64*1024*1024+1)
    if len(raw)>64*1024*1024 or hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("source version")
    g=Graph().parse(data=raw,format="xml")
    ids=set(g.subjects(RDF.type,URIRef(M+"CorporateName")))
    fields=Counter();nested=Counter();coverage=Counter()
    for s in ids:
        found=set()
        for p,o in g.predicate_objects(s):
            name=str(p).split("#")[-1].split("/")[-1].lower()
            if any(k in name for k in ("date","year","period","temporal","establish","terminate","place","country","address","geograph","location")):
                fields[str(p)]+=1;found.add(str(p))
                if isinstance(o,(URIRef,BNode)):
                    for q,v in g.predicate_objects(o):nested[(str(p),str(q))]+=1
        coverage.update(found)
    print(json.dumps({"source":URL,"source_sha256":SHA,"organizations":len(ids),"predicate_occurrences":dict(fields),"organization_coverage":dict(coverage),"nested_predicates":[{"parent":p,"predicate":q,"count":n} for (p,q),n in sorted(nested.items())],"note":"Schema audit only: no address publication or inferred country/date."},indent=2))
if __name__=="__main__":main()
