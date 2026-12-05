"""Download licensed EKT authority exports and preserve selected source assertions."""
import hashlib,json,urllib.request
from urllib.parse import urlparse
from collections import Counter
from rdflib import Graph,RDF,URIRef,Literal
BASE="https://www.semantics.gr/authorities/vocabularies/"
SKOS="http://www.w3.org/2004/02/skos/core#"
EDM="http://www.europeana.eu/schemas/edm/"
def read(slug):
    url=BASE+slug+"/xml"
    with urllib.request.urlopen(url,timeout=120) as r:
        if urlparse(r.geturl()).hostname not in ("www.semantics.gr","semantics.gr"):raise ValueError("host")
        raw=r.read(128*1024*1024+1)
    if len(raw)>128*1024*1024 or b"<!DOCTYPE" in raw.upper():raise ValueError("input bounds")
    return url,hashlib.sha256(raw).hexdigest(),Graph().parse(data=raw,format="xml")
def main():
    exports={}
    for slug,cls in [("searchculture-persons",EDM+"Agent"),("professions-occupations",SKOS+"Concept")]:
        url,sha,g=read(slug)
        ids={s for s in g.subjects(RDF.type,URIRef(cls)) if isinstance(s,URIRef)}
        assert ids
        rows=[]
        allow={"prefLabel","altLabel","label","name","dateOfBirth","dateOfDeath","professionOrOccupation","placeOfBirth","placeOfDeath","sameAs","broader","narrower","exactMatch","closeMatch","definition","hasAffiliation","affiliation","hasOccupation","occupation"}
        for s in sorted(ids,key=str):
            values=[]
            for p,o in g.predicate_objects(s):
                if str(p).split("#")[-1].split("/")[-1] in allow and isinstance(o,(URIRef,Literal)):
                    values.append({"predicate":str(p),"value":str(o),"kind":"uri" if isinstance(o,URIRef) else "literal","lang":getattr(o,"language",None),"datatype":str(getattr(o,"datatype",None) or "")})
            rows.append({"uri":str(s),"assertions":sorted(values,key=lambda x:json.dumps(x,sort_keys=True))})
        exports[slug]={"source":url,"catalog":"https://data-admin.ekt.gr/dataset/"+slug,"source_sha256":sha,"license":"CC BY 4.0","license_url":"https://creativecommons.org/licenses/by/4.0/","attribution":"National Documentation Centre (EKT), Semantics.gr","scope":"Selected direct RDF assertions; no inferred identity, employment or historical period. Source-declared external identifiers retained as claims.","count":len(rows),"predicates":dict(Counter(a["predicate"] for row in rows for a in row["assertions"])),"records":rows}
    print(json.dumps(exports,ensure_ascii=False))
if __name__=="__main__":main()
