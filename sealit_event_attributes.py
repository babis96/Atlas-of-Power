"""Extract factual attributes of the already published maritime assertion endpoints."""
import io,json,zipfile
import rdflib
from rdflib import Dataset,URIRef,Literal
from pathlib import Path
from sealit_ontology_match import read
from sealit_archive_inspect import URL,MD5,MAX_DOWNLOAD,inspect
from sealit_ship_counts import EXPECTED_SHA256,MAX_MEMBER
CRM="http://www.cidoc-crm.org/cidoc-crm/"
LEG="http://www.sealit.gr/ontology/sealit#"
LINKS={CRM+x for x in ("P1_is_identified_by","P4_has_time-span","P7_took_place_at","P14_carried_out_by")}|{LEG+"under_name"}
ATTR={CRM+x for x in ("P82_at_some_time_within","P82a_begin_of_the_begin","P82b_end_of_the_end")}|{"http://www.w3.org/2000/01/rdf-schema#label"}
def main():
    seed=json.loads(Path("docs/sealit-relations/data.json").read_text())
    assert seed["count"]==8036 and seed["archive_sha256"]==EXPECTED_SHA256
    ids={r[k] for r in seed["relations"] for k in ("subject","object")}
    raw=read(URL,MAX_DOWNLOAD,MD5,EXPECTED_SHA256);inspect(raw)
    rdflib.NORMALIZE_LITERALS=False
    links=set();attrs=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for m in z.infolist():
            if m.is_dir() or not m.filename.endswith(".trig"):continue
            if m.file_size>MAX_MEMBER:raise ValueError("member bound")
            g=Dataset();g.parse(data=z.read(m).decode("utf-8-sig"),format="trig")
            for p in LINKS|ATTR:
                for s,_,o,ctx in g.quads((None,URIRef(p),None,None)):
                    if not isinstance(s,URIRef):continue
                    if p in LINKS and isinstance(o,URIRef) and str(s) in ids:
                        links.add((m.filename,str(ctx),str(s),p,str(o),"uri","",""))
                    elif p in ATTR and isinstance(o,Literal):
                        attrs.add((m.filename,str(ctx),str(s),p,str(o),"literal",str(o.datatype or ""),o.language or ""))
    expanded=ids|{r[4] for r in links}
    rows=sorted(links|{r for r in attrs if r[2] in expanded})
    assert rows
    fields=("member","graph","subject","predicate","value","kind","datatype","lang")
    print(json.dumps({"source":seed["source"],"archive_sha256":EXPECTED_SHA256,"license":"CC BY 4.0","license_url":"https://creativecommons.org/licenses/by/4.0/","attribution":seed["attribution"],"scope":"Explicit one-hop event links and labels/time literals; no inferred ownership or historical location; original lexical dates may be invalid. Selected RDF converted to JSON.","count":len(rows),"records":[dict(zip(fields,r)) for r in rows]},ensure_ascii=False))
if __name__=="__main__":main()
