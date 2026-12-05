"""Use the exact published SeaLiT v1.0 ontology to check class compatibility.
Output schema-level counts only. No person data, vessel identifiers or ownership records.
"""
import collections, hashlib, io, json, urllib.request, zipfile
import rdflib
from rdflib import Dataset, Graph, RDF, RDFS, OWL, URIRef
from sealit_archive_inspect import URL, MD5, MAX_DOWNLOAD, inspect
from sealit_ship_counts import EXPECTED_SHA256, MAX_MEMBER
ONTO="https://zenodo.org/records/5964240/files/SeaLiT_Ontology_v1.0_RDFS.ttl?download=1"
ONTO_MD5="cb2c90fd0fd27449cc9cb14b479b9a48"
SHIP=URIRef("http://www.sealitproject.eu/ontology/Ship")
def read(url,limit,md5,sha=None):
    req=urllib.request.Request(url,headers={"User-Agent":"Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req,timeout=60) as r:
        if not r.geturl().startswith("https://zenodo.org/"):raise ValueError("unexpected host")
        raw=r.read(limit+1)
    if len(raw)>limit or hashlib.md5(raw).hexdigest()!=md5 or (sha and hashlib.sha256(raw).hexdigest()!=sha):
        raise ValueError("source version mismatch")
    return raw
def schema(raw):
    g=Graph()
    g.parse(data=raw.decode("utf-8-sig"),format="turtle")
    classes={s for typ in (RDFS.Class,OWL.Class) for s in g.subjects(RDF.type,typ) if isinstance(s,URIRef)}
    if SHIP not in classes:raise ValueError("published ontology does not define expected Ship class")
    subclasses={SHIP}
    while True:
        expanded=subclasses|{s for s,p,o in g.triples((None,RDFS.subClassOf,None)) if o in subclasses and s in classes}
        if expanded==subclasses:break
        subclasses=expanded
    return classes,subclasses
def summarize(raw,ontology):
    inspect(raw)
    classes,ships=schema(ontology)
    results={}
    # Preserve invalid date literals lexically, without asserting a repaired value.
    rdflib.NORMALIZE_LITERALS=False
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for kind in ("ships.trig","records.trig"):
            known=collections.Counter(); matched=set(); other=0; occurrence=0; n=0
            for m in z.infolist():
                if m.is_dir() or m.filename.rsplit("/",1)[-1]!=kind:continue
                if m.file_size>MAX_MEMBER:raise ValueError("member bound")
                d=Dataset()
                d.parse(data=z.read(m).decode("utf-8-sig"),format="trig")
                pairs={(s,o) for s,_,o,_ in d.quads((None,RDF.type,None,None)) if isinstance(o,URIRef)}
                known.update(str(o) for s,o in pairs if o in classes)
                ids={s for s,o in pairs if o in ships and isinstance(s,URIRef)}
                matched.update(ids);occurrence+=len(ids);other+=sum(o not in classes for s,o in pairs);n+=1
            if n!=71:raise ValueError("incomplete archive")
            results[kind]={"files":n,"known_ontology_class_occurrences":dict(sorted(known.items())),"other_class_occurrences":other,"ship_class_or_subclass_distinct_uris":len(matched),"ship_occurrences":occurrence}
    return {"ontology_classes":len(classes),"ship_class_and_subclasses":sorted(map(str,ships)),"files":results}
def main():
    ontology=read(ONTO,1024*1024,ONTO_MD5)
    raw=read(URL,MAX_DOWNLOAD,MD5,EXPECTED_SHA256)
    print(json.dumps({"schema":1,"ontology_source":"https://doi.org/10.5281/zenodo.5964240","ontology_sha256":hashlib.sha256(ontology).hexdigest(),"archive_sha256":EXPECTED_SHA256,"results":summarize(raw,ontology),"note":"Explicit type and declared RDFS subclass matches only; counts not Greek-only and not verified unique vessels. Zero matches means mapping unresolved, not no ships."},indent=2))
if __name__=="__main__":main()
