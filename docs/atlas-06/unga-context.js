/* Explicit treaty membership evidence, not inferred from vote patterns. */
(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.AtlasUNGAContext=api})(globalThis,function(){
"use strict";
function create(lab,doc){
 const valid=d=>typeof d==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d;
 const ids=new Set(lab.entities.map(e=>e.id)),seen=new Set(),by=new Map(),orgs=["NATO","EEC_EU"];
 if(doc.schema!==1||!Array.isArray(doc.records)||!Array.isArray(doc.periods)||!doc.sources)throw Error("Invalid context");
 for(const r of doc.records){
  const id=JSON.stringify(r.entity),k=JSON.stringify([id,r.institution]);
  if(!ids.has(id)||!orgs.includes(r.institution)||seen.has(k)||r.id!==r.institution+":"+r.entity[0]||!valid(r.start)||(r.end_exclusive!==null&&(!valid(r.end_exclusive)||r.end_exclusive<=r.start))||!/^https:\/\//.test(doc.sources[r.source]||"")||!Array.isArray(r.additional_sources)||r.additional_sources.some(x=>!/^https:\/\//.test(doc.sources[x]||"")))throw Error("Invalid membership edge");
  seen.add(k);if(!by.has(id))by.set(id,new Map());by.get(id).set(r.institution,{...r,url:doc.sources[r.source],additionalUrls:r.additional_sources.map(x=>doc.sources[x])});
 }
 let next=1946;const periodIds=new Set();
 for(const p of doc.periods){if(p.from!==next||!Number.isInteger(p.to)||p.to<p.from||periodIds.has(p.id)||typeof p.label!=="string")throw Error("Invalid analytical periods");next=p.to+1;periodIds.add(p.id)}
 if(next!==2021)throw Error("Incomplete analytical periods");
 function analysis(a,b,from,to,topic=""){
  if(a===b||!ids.has(a)||!ids.has(b)||!Number.isInteger(from)||!Number.isInteger(to)||from<1946||to>2020||from>to)throw Error("Invalid context selection");
  const start=from+"-01-01",end=(to+1)+"-01-01",A=by.get(a)||new Map(),B=by.get(b)||new Map();
  const max=(...x)=>x.sort().at(-1),min=(...x)=>x.sort()[0];
  const periods=doc.periods.filter(p=>p.from<=to&&p.to>=from).map(p=>{const lo=Math.max(from,p.from),hi=Math.min(to,p.to);return {...p,from:lo,to:hi,...lab.compareDates(a,b,lo+"-01-01",(hi+1)+"-01-01",topic)}});
  const shared=[];
  for(const org of orgs){const x=A.get(org),y=B.get(org);if(!x||!y)continue;
   const lo=max(start,x.start,y.start),hi=min(end,x.end_exclusive||end,y.end_exclusive||end);
   if(lo>=hi)continue;
   shared.push({institution:org,from:lo,toExclusive:hi,edges:[x,y],...lab.compareDates(a,b,lo,hi,topic)});
  }
  return {periods,shared,membershipsA:[...A.values()],membershipsB:[...B.values()],policy:"Documented selected treaty links only; no membership inference from missing data or causal interpretation."};
 }
 return {analysis,periods:doc.periods};
}
return {create};
});
