"""Diagnose candidate spelling/namespace variations of public ontology class Ship.
No source entity identifiers, personal data or relationship payloads are exported.
Candidate matches are not asserted as semantically equivalent.
"""
import collections, json, io, zipfile
from urllib.parse import urlsplit
from rdflib import Dataset, RDF, URIRef
from sealit_ontology_match import read, ONTO, ONTO_MD5, schema
from sealit_archive_inspect import URL, MD5, MAX_DOWNLOAD, inspect
from sealit_ship_counts import EXPECTED_SHA256, MAX_MEMBER
HOSTS={"sealitproject.eu","www.sealitproject.eu","ics.forth.gr","www.ics.forth.gr","users.ics.forth.gr"}
def candidate(uri):
    if not isinstance(uri,URIRef):return False
    p=urlsplit(str(uri))
    local=p.fragment or p.path.rsplit("/",1)[-1]
    return p.scheme in ("http","https") and p.hostname in HOSTS and local.casefold()=="ship" and not p.query
def count(raw):
    d=Dataset()
    d.parse(data=raw.decode("utf-8-sig"),format="trig")
    pairs={(s,o) for s,_,o,_ in d.quads((None,RDF.type,None,None)) if candidate(o)}
    return collections.Counter(str(o) for s,o in pairs)
def run(raw,ontology):
    inspect(raw);classes,shipclasses=schema(ontology)
    results={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for kind in ("ships.trig","records.trig"):
            counts=collections.Counter();n=0
            for m in z.infolist():
                if m.is_dir() or m.filename.rsplit("/",1)[-1]!=kind:continue
                if m.file_size>MAX_MEMBER:raise ValueError("member bound")
                counts.update(count(z.read(m)));n+=1
            if n!=71:raise ValueError("incomplete")
            results[kind]={"files":n,"candidate_class_occurrences":dict(counts)}
    return results
if __name__=="__main__":
    ontology=read(ONTO,1024*1024,ONTO_MD5)
    raw=read(URL,MAX_DOWNLOAD,MD5,EXPECTED_SHA256)
    print(json.dumps({"schema":1,"source":"https://doi.org/10.5281/zenodo.6460841","archive_sha256":EXPECTED_SHA256,"candidates":run(raw,ontology),"note":"Candidate public schema IRIs ending in Ship only. Not a vessel count or declared equivalence. Counts summed per file."},indent=2))
