"""Inspect actual ontology and RDF graphs without guessing identities."""
import argparse,json
from collections import Counter
from pathlib import Path
from rdflib import Dataset,Graph,RDF,RDFS,OWL,URIRef
def inspect(ontology,files):
    ont=Graph().parse(ontology)
    classes=set(ont.subjects(RDF.type,OWL.Class))|set(ont.subjects(RDF.type,RDFS.Class))
    properties=set().union(*(set(ont.subjects(RDF.type,t)) for t in (RDF.Property,OWL.ObjectProperty,OWL.DatatypeProperty,OWL.AnnotationProperty)))
    def links(s,p):return sorted(str(x) for x in ont.objects(s,p) if isinstance(x,URIRef))
    def closure(s):
        visited=set(); pending=[s]
        while pending:
            x=pending.pop()
            for y in ont.objects(x,RDFS.subClassOf):
                if isinstance(y,URIRef) and y not in visited:
                    visited.add(y);pending.append(y)
        return sorted(map(str,visited))
    reports=[]
    for path in files:
        graph=Dataset() if Path(path).suffix.lower()=='.trig' else Graph()
        graph.parse(path)
        statements=graph.quads((None,None,None,None)) if isinstance(graph,Dataset) else ((*t,None) for t in graph)
        types=Counter(); predicates=Counter(); count=0
        for s,p,o,context in statements:
            count+=1
            predicates[str(p)]+=1
            if p==RDF.type and isinstance(o,URIRef):types[str(o)]+=1
        reports.append({"file":str(path),"statements":count,"direct_types":dict(sorted(types.items())),"predicates":dict(sorted(predicates.items())),"ontology_types":{k:v for k,v in types.items() if URIRef(k) in classes},"unknown_types":{k:v for k,v in types.items() if URIRef(k) not in classes}})
    return {"classes":{str(x):{"subclass_of":links(x,RDFS.subClassOf),"named_ancestors":closure(x)} for x in sorted(classes,key=str) if isinstance(x,URIRef)},"properties":{str(x):{"domain":links(x,RDFS.domain),"range":links(x,RDFS.range),"subproperty_of":links(x,RDFS.subPropertyOf)} for x in sorted(properties,key=str) if isinstance(x,URIRef)},"rdf_files":reports,"limitations":"Named URI axioms only; no OWL reasoning or identity merging. Counts are statements, not distinct ships."}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--ontology",required=True,type=Path)
    p.add_argument("rdf",nargs="+",type=Path)
    a=p.parse_args()
    print(json.dumps(inspect(a.ontology,a.rdf),ensure_ascii=False,indent=2))
if __name__=="__main__":main()
