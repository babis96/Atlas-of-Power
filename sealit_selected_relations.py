"""Extract explicitly declared maritime links with graph and member provenance."""
import hashlib,io,json,zipfile
from rdflib import Dataset,URIRef
from sealit_ontology_match import read
from sealit_archive_inspect import URL,MD5,MAX_DOWNLOAD,inspect
from sealit_ship_counts import EXPECTED_SHA256,MAX_MEMBER
PREFIX="http://www.sealit.gr/ontology/sealit#"
PRED={PREFIX+x for x in ("was_constructed_by","is_registered_by","has_ownership_phase","ownership_under_name")}
def main():
    raw=read(URL,MAX_DOWNLOAD,MD5,EXPECTED_SHA256)
    inspect(raw)
    edges=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for m in z.infolist():
            if m.is_dir() or not m.filename.endswith(".trig"):continue
            if m.file_size>MAX_MEMBER:raise ValueError("member bound")
            g=Dataset()
            g.parse(data=z.read(m).decode("utf-8-sig"),format="trig")
            for p in PRED:
                for s,_,o,ctx in g.quads((None,URIRef(p),None,None)):
                    if isinstance(s,URIRef) and isinstance(o,URIRef):
                        edges.add((m.filename,str(ctx),str(s),p,str(o)))
    rows=[dict(zip(("member","graph","subject","predicate","object"),e)) for e in sorted(edges)]
    assert rows
    print(json.dumps({"source":"https://doi.org/10.5281/zenodo.6460841","archive_sha256":EXPECTED_SHA256,"license":"CC BY 4.0","attribution":"Athina Kritsotaki, Yannis Marketakis, Pavlos Fafalios (2022), SeaLiT Knowledge Graphs","scope":"Source-declared URI links only. Geography and dates unresolved; no identity or direct ownership inference.","count":len(rows),"relations":rows},ensure_ascii=False))
if __name__=="__main__":main()
