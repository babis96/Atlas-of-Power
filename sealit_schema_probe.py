"""Diagnose explicit RDF classes in verified maritime files; schema counts only."""
import collections, hashlib, io, json, urllib.request, zipfile
from rdflib import Dataset, RDF, URIRef
from sealit_archive_inspect import URL, MD5, MAX_DOWNLOAD, inspect
from sealit_ship_counts import EXPECTED_SHA256, MAX_MEMBER
KINDS={"ships.trig","records.trig"}
SCHEMA_PREFIXES=("http://www.sealitproject.eu/ontology/","https://www.sealitproject.eu/ontology/","http://www.cidoc-crm.org/cidoc-crm/","http://www.w3.org/2000/01/rdf-schema#","http://www.w3.org/2002/07/owl#")
def class_counts(raw):
    dataset=Dataset()
    dataset.parse(data=raw.decode("utf-8-sig"),format="trig")
    known=set();other=set()
    for s,_,o,_ in dataset.quads((None,RDF.type,None,None)):
        if not isinstance(o,URIRef):continue
        name=str(o)
        if name.startswith(SCHEMA_PREFIXES):known.add((s,name))
        else:other.add((s,o))
    counts=collections.Counter(o for _,o in known)
    return dict(counts),len(other)
def summarize(raw):
    inspect(raw)
    out={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for kind in sorted(KINDS):
            members=[m for m in z.infolist() if not m.is_dir() and m.filename.rsplit("/",1)[-1]==kind]
            counts=collections.Counter();other=0
            for m in members:
                if m.file_size>MAX_MEMBER:raise ValueError("member bound")
                c,n=class_counts(z.read(m));counts.update(c);other+=n
            out[kind]={"files":len(members),"schema_class_occurrences":dict(sorted(counts.items())),"other_class_occurrences":other}
    return out
def main():
    req=urllib.request.Request(URL,headers={"User-Agent":"Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response:
        if not response.geturl().startswith("https://zenodo.org/"):raise ValueError("unexpected host")
        raw=response.read(MAX_DOWNLOAD+1)
    if len(raw)>MAX_DOWNLOAD or hashlib.md5(raw).hexdigest()!=MD5 or hashlib.sha256(raw).hexdigest()!=EXPECTED_SHA256:raise ValueError("archive version")
    print(json.dumps({"schema_counts":summarize(raw),"source":"https://doi.org/10.5281/zenodo.6460841","archive_sha256":EXPECTED_SHA256,"note":"Within-file subject-class pairs summed, not global distinct entities. Only known ontology class URIs and counts are reported."},indent=2))
if __name__=="__main__":main()
