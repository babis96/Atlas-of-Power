/* Annual observations only; never normalize, interpolate, or merge unlike indicators. */
(function(root){
"use strict";
function seriesList(c,d){
 const origin="https://github.com/babis96/Atlas-of-Power/blob/"+c.commit+"/"+c.origin_path;
 function make(id,title,unit,source,attribution,rights,observations){
  if(typeof unit!=="string"||!unit.trim())return null;
  const points=[],seen=new Set(),duplicates=new Set();
  for(const x of observations){const raw=String(x.period??x.year??"");if(!/^\d{4}$/.test(raw))continue;const year=Number(raw);if(year<1||year>9999)continue;
   if(seen.has(year)){duplicates.add(year);continue}seen.add(year);
   points.push({year,value:typeof x.value==="number"&&Number.isFinite(x.value)?x.value:null,status:x.state??x.status??"source_record",flag:x.flag??null,locator:x.source_cell??null});
  }
  const clean=points.filter(x=>!duplicates.has(x.year)).sort((a,b)=>a.year-b.year);
  if(!clean.length)return null;
  return {id:String(id),title:String(title??id),unit,source:typeof source==="string"&&/^https?:\/\//.test(source)?source:origin,origin,attribution:attribution??"",rights:rights??c.rights,points:clean,duplicateYears:[...duplicates].sort((a,b)=>a-b)};
 }
 if(c.adapter==="economy")return ["gdppc","population_thousands"].map(k=>make(k,k==="gdppc"?"ΑΕΠ ανά κάτοικο":"Πληθυσμός",d.units[k],d.source,"Maddison Project Database",d.license,d.records.map(x=>({year:x.year,value:x[k]})))).filter(Boolean);
 if(!["external_economics","wdi"].includes(c.adapter))return [];
 return (d.series??[]).map((s,i)=>{if(s.frequency&& !["annual","A","yearly"].includes(s.frequency))return null;return make(i+":"+s.indicator,s.title_el??s.title??s.label??s.indicator,s.unit,s.source,s.attribution,s.rights??s.license,s.observations??[])}).filter(Boolean);
}
function alignSeries(a,b,from,to){if(!Number.isInteger(from)||!Number.isInteger(to)||from<1||to>9999||from>to)throw Error("Invalid year range");const mapA=new Map(a.points.map(x=>[x.year,x])),mapB=new Map(b.points.map(x=>[x.year,x]));const years=[...new Set([...mapA.keys(),...mapB.keys()])].filter(y=>y>=from&&y<=to).sort((a,b)=>a-b);return years.map(year=>({year,a:mapA.get(year)??null,b:mapB.get(year)??null}))}
function summarize(series,from,to){const p=series.points.filter(x=>x.year>=from&&x.year<=to&&x.value!==null);return {count:p.length,first:p[0]??null,last:p[p.length-1]??null,min:p.length?Math.min(...p.map(x=>x.value)):null,max:p.length?Math.max(...p.map(x=>x.value)):null}}
const api={seriesList,alignSeries,summarize};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasAnalysis=api;
})(globalThis);
