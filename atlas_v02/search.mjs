export function normalize(v){return String(v??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/ς/g,"σ");}

export function parseData(text, path){return JSON.parse(path.endsWith(".js")?text.slice(text.indexOf("{"),text.lastIndexOf("}")+1):text);}

export function buildRows(id,d){
  const row=(local,label,detail,source=null,rights=null)=>({id:id+":"+String(local),collection:id,label:String(label??local),detail:String(detail??""),source,rights});
  const list=x=>Array.isArray(x)?x.join(" · "):String(x??"");
  if(id==="history"||id==="institutions"){
    const labels=new Map(d.nodes.map(x=>[x.id,x.label]));
    const out=d.nodes.map(x=>row("node:"+x.id,x.label,x.kind??x.dataset??""));
    const edges=id==="history"?d.claims:d.edges;
    return out.concat(edges.map((x,i)=>row("relation:"+(x.id??i),`${labels.get(x.subject)??x.subject} — ${labels.get(x.object)??x.object}`,[x.predicate,x.start??x.year,x.end,x.status].filter(v=>v!=null).join(" · "),id==="history"?d.sources[x.source]?.url??null:x.sources?.[0]??null,id==="history"?d.sources[x.source]?.rights??null:null)));
  }
  if(id==="ekt")return d.records.map(x=>row(x.uri,x.labels.find(l=>l.lang==="el")?.value??x.labels[0]?.value??x.uri,x.labels.map(l=>l.value).join(" · "),x.uri,d.license));
  if(id==="sealit")return d.relations.map((x,i)=>row(i,`${x.predicate.split("#").pop()} — ${x.subject}`,`${x.object} · ${x.member} · ${x.graph}`,d.source,d.license));
  if(id==="economy")return d.records.map(x=>row(x.year,`Ελλάδα · ΑΕΠ · πληθυσμός · ${x.year}`,`GDP per capita: ${x.gdppc??"unknown"} · Population (thousands): ${x.population_thousands??"unknown"}`,null,d.license));
  if(id==="context")return d.observations.map(x=>row(x.year,`Ελλάδα · πολιτεία · δημοκρατία · ${x.year}`,`${d.indicator}: ${x.value??"unknown"}`,null,d.license));
  if(id==="press")return d.items.map(x=>row(x.id,list(x.title),`${list(x.dates)} · ${x.canvas_count??"?"} σελίδες ευρετηρίου · ${x.status}`,x.source_url,list(x.rights)));
  throw Error("Unsupported collection: "+id);
}

export function searchRows(rows,query,limit=25){if(!Number.isInteger(limit)||limit<1||limit>100)throw Error("limit 1–100");const q=normalize(query).trim().split(/\s+/).filter(Boolean);if(!q.length)return {total:0,results:[]};let total=0,results=[];for(const x of rows){const hay=normalize([x.label,x.detail,x.id].join(" "));if(q.every(t=>hay.includes(t))){total++;if(results.length<limit)results.push(x);}}return {total,results};}
