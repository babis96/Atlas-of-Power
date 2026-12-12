// DICT-TB005: dependency-free evidence navigation, not identity resolution.
export function buildAtlas(documents) {
  const edges=[], nodes=new Map(), ids=new Set(), excluded=[], counts={};
  function node(label){if(typeof label!=="string"||!label.trim())throw Error("missing label");const key=label.normalize("NFC").trim();if(!nodes.has(key))nodes.set(key,{id:key,label:key});return key;}
  for(const doc of documents) {
    if(!Array.isArray(doc.rows))throw Error("missing rows");
    for(const row of doc.rows) {
      if(typeof row.id!=="string"||!row.id||ids.has(row.id))throw Error("duplicate or missing ID: "+row.id);
      ids.add(row.id);
      if(typeof row.source!=="string"||!/^https:\/\//.test(row.source))throw Error("invalid source: "+row.id);
      let subject,predicate,object;
      if(row.subject&&row.predicate&&row.object){({subject,predicate,object}=row);}
      else if(row.person&&row.office){subject=row.person;predicate=row.event==="resigned"?"resigned_from":row.event==="appointed"?"appointed_to":"office_recorded";object=row.office;}
      else {excluded.push({id:row.id,reason:"non-edge evidence",source:row.source});continue;}
      if(typeof row.grade!=="string"||!row.grade)throw Error("missing evidence grade: "+row.id);
      const edge={id:row.id,from:node(subject),to:node(object),predicate,grade:row.grade,source:row.source,date:row.date??null,start:row.start??null,end:row.end??null,date_range:row.date_range??null,government:row.government??null,limit:row.limit??row.note??null,evidence:row.evidence??null};
      edges.push(edge);counts[row.grade]=(counts[row.grade]||0)+1;
    }
  }
  return {schema:"atlas-dictatorship-label-graph-v1",warning:"Nodes are exact labels, not resolved individuals; links are evidence observations, not endorsements or inferred affiliations. No transitive inference.",nodes:[...nodes.values()].sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0),edges,excluded,counts};
}

export function neighbors(graph,label,{grades=[],predicates=[]}={}) {
  const q=label.normalize("NFC").trim();
  return graph.edges.filter(e=>(e.from===q||e.to===q)&&(!grades.length||grades.includes(e.grade))&&(!predicates.length||predicates.includes(e.predicate)));
}

export function sourceInventory(graph) {
  const m=new Map();for(const e of graph.edges){if(!m.has(e.source))m.set(e.source,{source:e.source,edge_ids:[]});m.get(e.source).edge_ids.push(e.id);}
  return [...m.values()].sort((a,b)=>a.source<b.source?-1:a.source>b.source?1:0);
}
