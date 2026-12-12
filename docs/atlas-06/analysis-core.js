"use strict";
(function(root,factory){if(typeof module==="object"&&module.exports)module.exports=factory();else root.Atlas06=factory();})(typeof globalThis==="object"?globalThis:this,function(){
 function yearRange(raw){if(typeof raw!=="string"||!/^\d{4}(?:-\d{2}(?:-\d{2})?)?$/.test(raw))return null;const p=raw.split("-").map(Number),[y,m,d]=p;if(y<1||y>9999)return null;const leap=y%4===0&&(y%100!==0||y%400===0),days=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31];if(p.length>1&&(m<1||m>12)||p.length>2&&(d<1||d>days[m-1]))return null;return [y,y];}
 function windowOf(c){if(c.event_date!=null){const b=yearRange(c.event_date);return b?{basis:"dated_event",range:b}:null}const a=yearRange(c.start),b=yearRange(c.end);if(a&&b&&a[0]<=b[1]){const earliest=c.start.length===4?c.start+"-01-01":c.start.length===7?c.start+"-01":c.start;const latest=c.end.length===4?c.end+"-12-31":c.end.length===7?c.end+"-31":c.end;if(earliest>latest)return null;return {basis:"bounded_source_interval",range:[a[0],b[1]]}}if(a&&c.end==null)return {basis:"start_date_only",range:a};if(b&&c.start==null)return {basis:"end_date_only",range:b};return null}
 function validYears(a,b){if(!Number.isInteger(a)||!Number.isInteger(b)||a<1||b>9999||a>b)throw Error("Invalid year window")}
 function historical(doc,id,a,b,reported=false){validYears(a,b);const nodes=new Map(doc.nodes.map(n=>[n.id,n]));if(nodes.size!==doc.nodes.length||!nodes.has(id))throw Error("Unknown or duplicate node");const rows=[],excluded={status:0,date:0,window:0};doc.claims.forEach((c,i)=>{if(!nodes.has(c.subject)||!nodes.has(c.object)||!doc.sources[c.source])throw Error("Broken evidence");if(c.subject!==id&&c.object!==id)return;if(c.status!=="documented"&&!(reported&&c.status==="reported")){excluded.status++;return}const w=windowOf(c);if(!w){excluded.date++;return}if(w.range[1]<a||w.range[0]>b){excluded.window++;return}const s=doc.sources[c.source];rows.push({id:"history:"+i,subject:c.subject,object:c.object,subjectLabel:nodes.get(c.subject).label,objectLabel:nodes.get(c.object).label,predicate:c.predicate,start:c.start,end:c.end,eventDate:c.event_date??null,basis:w.basis,range:w.range,status:c.status,source:s.url,rights:s.rights??"See source",locator:c.source_locator??c.source_row??null})});return {rows,excluded}}
 function geo(doc,a,b){validYears(a,b);return doc.records.flatMap(c=>{const w=windowOf(c);if(!w||w.range[1]<a||w.range[0]>b)return [];if(!doc.sources[c.source])throw Error("Broken geo evidence");return [{...c,sourceUrl:doc.sources[c.source],basis:w.basis,range:w.range}]}).sort((a,b)=>a.range[0]-b.range[0]||a.id.localeCompare(b.id))}
 function compare(series,a,b){validYears(a,b);if(!Array.isArray(series)||series.length<1||series.length>2||series.some(s=>!s.unit||!s.source)||new Set(series.map(s=>s.unit)).size!==1)throw Error("Choose compatible units");const maps=series.map(s=>{const m=new Map();for(const o of s.observations){if(!Number.isInteger(o.year)||m.has(o.year)||o.period&&o.period!==String(o.year))throw Error("Not unique annual observations");m.set(o.year,{value:typeof o.value==="number"&&Number.isFinite(o.value)?o.value:null,state:o.state??"unspecified",flag:o.flag??null,raw:o.raw??null})}return m});const years=[...new Set(maps.flatMap(m=>[...m.keys()]))].filter(y=>y>=a&&y<=b).sort((a,b)=>a-b);return {unit:series[0].unit,years,rows:years.map(year=>({year,values:maps.map(m=>m.get(year)??{value:null,state:"absent",flag:null,raw:null})})),series:series.map(s=>({indicator:s.indicator,title:s.title,source:s.source,unit:s.unit}))}}
 function press(doc,a,b){validYears(a,b);return doc.items.filter(x=>{const w=yearRange(x.date_as_catalogued);return w&&w[0]>=a&&w[0]<=b}).map(x=>({id:x.id,title:x.title_el??x.title_as_catalogued,date:x.date_as_catalogued,url:x.url,verified:x.whole_issue_verified===true})).sort((a,b)=>a.date.localeCompare(b.date)||a.id.localeCompare(b.id))}

 function institutional(doc,id,a,b,includeUndated=false){
  validYears(a,b);const ns=new Map(doc.nodes.map(n=>[n.id,n]));if(ns.size!==doc.nodes.length||!ns.has(id))throw Error("Unknown institutional identifier");
  const rows=[],excluded={undated:0,outside:0};const seen=new Set();
  for(const e of doc.edges){if(seen.has(e.id)||!ns.has(e.subject)||!ns.has(e.object)||!e.sources?.length||e.sources.some(x=>!/^https?:\/\//.test(x)))throw Error("Invalid institutional evidence");seen.add(e.id);
   if(e.year!=null&&(!Number.isInteger(e.year)||e.year<1||e.year>9999)||e.not_before!=null&&(!Number.isInteger(e.not_before)||e.not_before<1||e.not_before>9999)||e.year!=null&&e.not_before!=null&&e.year<e.not_before)throw Error("Invalid institutional date");
   if(e.subject!==id&&e.object!==id)continue;
   if(e.year==null){if(e.not_before!=null&&e.not_before>b){excluded.outside++;continue}if(!includeUndated){excluded.undated++;continue}}else if(e.year<a||e.year>b){excluded.outside++;continue}
   rows.push({...e,subjectLabel:ns.get(e.subject).label,objectLabel:ns.get(e.object).label,temporalBasis:e.year!=null?"source_year":e.not_before!=null?"lower_bound_only":"undated",status:"source_local_relation_not_identity_join"});
  }
  return {rows,excluded};
 }
 function geoEvidence(base,supplement,a,b,predicate=""){
  const seen=new Set();for(const doc of [base,supplement])for(const r of doc.records){if(typeof r.id!=="string"||!r.id||seen.has(r.id))throw Error("Duplicate or invalid geopolitical identifier");seen.add(r.id);if(!Object.hasOwn(doc.sources,r.source)||typeof doc.sources[r.source]!=="string"||!/^https?:\/\//.test(doc.sources[r.source]))throw Error("Broken geo evidence");for(const key of r.additional_sources??[]){if(!Object.hasOwn(doc.sources,key)||typeof doc.sources[key]!=="string"||!/^https?:\/\//.test(doc.sources[key]))throw Error("Broken additional geo evidence")}}
  return [...geo(base,a,b).map(r=>({...r,publication:"indexed",additionalSourceUrls:(r.additional_sources??[]).map(k=>base.sources[k])})),...geo(supplement,a,b).map(r=>({...r,publication:"research_sidecar_not_indexed",additionalSourceUrls:(r.additional_sources??[]).map(k=>supplement.sources[k])}))].filter(r=>!predicate||r.predicate===predicate).sort((a,b)=>a.range[0]-b.range[0]||a.id.localeCompare(b.id));
 }
 function institutionalPaths(doc,id,a,b,includeUndated=false,depth=2){
  if(![1,2,3].includes(depth))throw Error("Invalid network depth");
  const direct=institutional(doc,id,a,b,includeUndated);
  const seen=new Set([id]),dist=new Map([[id,0]]),queue=[id],edges=new Map();
  for(let q=0;q<queue.length;q++){const node=queue[q],level=dist.get(node);if(level>=depth)continue;
   for(const e of institutional(doc,node,a,b,includeUndated).rows){
    const other=e.subject===node?e.object:e.subject;edges.set(e.id,e);
    if(!seen.has(other)){seen.add(other);dist.set(other,level+1);queue.push(other);}
   }
  }
  return {nodes:doc.nodes.filter(n=>seen.has(n.id)).map(n=>({...n,distance:dist.get(n.id)})),edges:[...edges.values()],direct:direct.rows.length,depth,interpretation:"source_local_paths_not_inferred_relations"};
 }
 function eventContext(series,base,supplement,a,b,predicate=""){
  const cmp=compare(series,a,b),events=geoEvidence(base,supplement,a,b,predicate);
  const byYear=new Map(cmp.rows.map(r=>[r.year,r.values]));
  return {unit:cmp.unit,series:cmp.series,events:events.map(e=>{
   const year=e.range[0],values=byYear.get(year)??cmp.series.map(()=>({value:null,state:"absent",flag:null,raw:null}));
   return {id:e.id,label:e.label,year,basis:e.basis,predicate:e.predicate,sourceUrl:e.sourceUrl,publication:e.publication,values,interpretation:"start_year_context_not_causation"};
  })};
 }
 function fiscalReconcile(series,rules,a,b){
  validYears(a,b);const sm=new Map(series.map(s=>[s.indicator,s]));
  if(sm.size!==series.length)throw Error("Duplicate series");
  const seen=new Set(),out=[];
  for(const rule of rules){
   if(seen.has(rule.id)||!rule.parts.length||new Set(rule.parts).size!==rule.parts.length||rule.parts.includes(rule.total))throw Error("Invalid reconciliation rule");seen.add(rule.id);
   const ss=[rule.total,...rule.parts].map(k=>sm.get(k));if(ss.some(s=>!s||s.unit!=="million EUR"||!s.source))throw Error("Incompatible reconciliation series");
   const mm=ss.map(s=>{const m=new Map();for(const o of s.observations){if(!Number.isInteger(o.year)||m.has(o.year)||o.period&&o.period!==String(o.year))throw Error("Invalid annual observation");m.set(o.year,o)}return m});
   for(const year of [...new Set(mm.flatMap(m=>[...m.keys()]))].sort((a,b)=>a-b)){
    if(year<a||year>b)continue;const values=mm.map(m=>m.get(year)??null),complete=values.every(v=>v&&typeof v.value==="number"&&Number.isFinite(v.value));
    const residual=complete?values[0].value-values.slice(1).reduce((n,v)=>n+v.value,0):null;
    out.push({rule:rule.id,year,unit:"million EUR",residual,state:!complete?"missing":residual===0?"exact":Math.abs(residual)<=1?"within_one_million":"difference",inputs:ss.map((s,i)=>({indicator:s.indicator,source:s.source,observation:values[i]}))});
   }
  }return out;
 }

 function fiscalRatios(series,reference,a,b){
  validYears(a,b);
  const sm=new Map(series.map(s=>[s.indicator,s])),rm=new Map(reference.map(s=>[s.indicator,s]));
  if(sm.size!==series.length||rm.size!==reference.length)throw Error("Duplicate series");
  const prefix="ELSTAT:EDP:2026-10:",rules=[
   ["debt_to_gdp","S13:GD","gov_10dd_edpt1:GD"],
   ["balance_to_gdp","S13:B9","gov_10dd_edpt1:B9"],
   ["primary_balance_to_gdp","S13:PRIMARY_B9",null],
   ["revenue_to_gdp","S13:REV",null],
   ["expenditure_to_gdp","S13:EXP",null],
   ["interest_to_gdp","S13:D41",null],
   ["investment_to_gdp","S13:P51G",null]
  ];
  function annual(s,unit){if(!s||s.unit!==unit||!s.source)throw Error("Invalid ratio input");const m=new Map();for(const o of s.observations){if(!Number.isInteger(o.year)||m.has(o.year)||o.period&&o.period!==String(o.year))throw Error("Invalid annual ratio observation");m.set(o.year,o)}return m}
  const g=sm.get(prefix+"B1G"),gm=annual(g,"million EUR"),out=[];
  for(const [id,k,ref] of rules){const n=sm.get(prefix+k),nm=annual(n,"million EUR"),r=ref?rm.get(ref):null,rr=ref?annual(r,"% GDP"):null;
   for(const year of [...new Set([...gm.keys(),...nm.keys()])].sort((a,b)=>a-b)){if(year<a||year>b)continue;const no=nm.get(year)??null,go=gm.get(year)??null,ro=rr?.get(year)??null;
    const valid=o=>o&&typeof o.value==="number"&&Number.isFinite(o.value);
    const value=valid(no)&&valid(go)&&go.value>0?100*no.value/go.value:null;
    const residual=value!==null&&valid(ro)?value-ro.value:null;
    out.push({id,year,unit:"% GDP",value,referenceValue:valid(ro)?ro.value:null,residual,state:value===null?"missing":!ref?"derived_only":residual===null?"reference_missing":Math.abs(residual)<=0.05000000001?"within_reference_rounding":"difference",inputs:[{indicator:n.indicator,source:n.source,observation:no},{indicator:g.indicator,source:g.source,observation:go}],reference:r?{indicator:r.indicator,source:r.source,observation:ro}:null,interpretation:"derived_ratio_not_primary_observation"});
   }
  }return out;
 }

 function institutionTrace(doc,from,to,a,b,includeUndated=false,depth=3){
  if(![1,2,3].includes(depth))throw Error("Invalid network depth");
  const ns=new Set(doc.nodes.map(n=>n.id));if(!ns.has(from)||!ns.has(to))throw Error("Unknown institutional identifier");
  const start=institutional(doc,from,a,b,includeUndated);const queue=[{nodes:[from],edges:[]}],seen=new Set([from]);
  for(let i=0;i<queue.length;i++){const p=queue[i],last=p.nodes.at(-1);if(last===to)return {...p,found:true,interpretation:"source_local_undirected_trace_not_inferred_relationship"};
   if(p.edges.length>=depth)continue;
   for(const e of (last===from?start:institutional(doc,last,a,b,includeUndated)).rows){const other=e.subject===last?e.object:e.subject;if(seen.has(other))continue;seen.add(other);queue.push({nodes:[...p.nodes,other],edges:[...p.edges,e]});}
  }
  return {found:false,nodes:[],edges:[],interpretation:"no_path_in_selected_source_graph_not_proof_of_absence"};
 }

 function mergeGeoSidecars(...docs){
  const sources=Object.create(null),records=[],seen=new Set();
  for(const d of docs){if(!d||!d.sources||!Array.isArray(d.records))throw Error("Invalid sidecar");for(const [k,v] of Object.entries(d.sources)){if(typeof v!=="string"||!/^https?:\/\//.test(v)||Object.hasOwn(sources,k)&&sources[k]!==v)throw Error("Conflicting sidecar source");sources[k]=v;}
   for(const r of d.records){if(!r.id||seen.has(r.id)||!Object.hasOwn(d.sources,r.source)||(r.additional_sources??[]).some(k=>!Object.hasOwn(d.sources,k)))throw Error("Invalid source-local sidecar record");seen.add(r.id);records.push(r);}
  }return {schema:1,sources,records};
 }

 function geoChronology(base,supplement,a,b,predicate=""){
  const rows=geoEvidence(base,supplement,a,b,predicate);
  function precision(r){const raw=r.event_date??r.start??r.end;return typeof raw==="string"?(raw.length===10?"day":raw.length===7?"month":"year"):"unknown";}
  // Full-year records go after dated records within the same year, not a fictional date.
  return rows.map(r=>({...r,datePrecision:precision(r),dateDisplay:r.event_date??r.start??r.end??"",orderingPolicy:"partial_dates_grouped_not_imputed"})).sort((u,v)=>u.range[0]-v.range[0]||(u.datePrecision==="year")-(v.datePrecision==="year")||u.dateDisplay.localeCompare(v.dateDisplay)||u.id.localeCompare(v.id));
 }

 function integrateGeoCollections(base,published,...sidecars){
  const merged=mergeGeoSidecars(base,published),supplement=mergeGeoSidecars(...sidecars),ids=new Map(merged.records.map(r=>[r.id,r]));
  const retained=supplement.records.filter(r=>{const p=ids.get(r.id);if(!p)return true;
   for(const k of ["subject","object","predicate","start","end","status"])if((p[k]??null)!==(r[k]??null))throw Error("Conflicting promoted record "+r.id);
   return false;
  });
  return {base:merged,supplement:{...supplement,records:retained}};
 }
 return {yearRange,windowOf,historical,geo,compare,press,institutional,geoEvidence,institutionalPaths,eventContext,fiscalReconcile,fiscalRatios,institutionTrace,mergeGeoSidecars,geoChronology,integrateGeoCollections};
});
