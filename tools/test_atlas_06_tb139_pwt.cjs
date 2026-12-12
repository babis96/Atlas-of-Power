"use strict";
const assert=require("node:assert/strict");
module.exports=function(d,a,raw,alt,prior,c,o,sc){
 let n=0;function ok(x,msg){assert.ok(x,msg);n++}function eq(x,y){assert.deepEqual(x,y);n++}
 const cols=Object.fromEntries(Object.entries(raw.header).map(([k,v])=>[v,k])),rows=new Map(raw.rows.map(r=>[Number(r.cells.D),r])),leg=new Map(raw.legend.map(x=>[x.cells.A,x.cells.B])),ac=alt.header.split(","),ar=new Map(alt.rows.map(x=>x.split(",")).map(x=>[Number(x[3]),x]));
 eq(raw.source.blob,"1c2493824c940a4d90d9d00d816feddfac37e95b");eq(raw.rows.length,74);eq(rows.size,74);eq(rows.get(1950).row,5034);eq(rows.get(2023).row,5107);
 ok(raw.source.method.includes("CRC32")&&raw.source.method.includes("not yet verified"),"source qualification");
 eq(prior.reduce((n,s)=>n+s.observations.length,0),1091);
 ok(prior.every(s=>s.observations.every(v=>Number(rows.get(v.year).cells[cols[s.original_code]])===v.value)),"independent FRED numeric replay");
 eq(a.prior_exact,1091);eq(a.prior_checks.length,1091);
 ok(a.prior_checks.every(([code,y,x,f])=>rows.get(y).cells[cols[code]]===x&&prior.find(s=>s.original_code===code).observations.find(o=>o.year===y).raw===f&&Number(x)===Number(f)),"audit exact checks");
 eq(d.series.length,27);eq(d.count,1886);eq(d.series.reduce((n,s)=>n+s.observations.length,0),1886);
 ok(d.series.every(s=>!prior.some(x=>x.indicator===s.indicator)),"no duplicate prior series");
 eq(new Set(d.series.map(s=>s.indicator)).size,27);
 ok(d.series.every(s=>s.title===leg.get(s.original_code)&&s.rights==="CC BY 4.0"&&s.source_sheet==="Data"&&s.observations.every(v=>{const r=rows.get(v.year);return v.raw===r.cells[cols[s.original_code]]&&v.source_cell===cols[s.original_code]+r.row&&v.value===Number(v.raw)&&Number.isFinite(v.value)&&v.flag.includes("Pinned mirror XLSX cell")})),"source cells, definitions, flags");
 ok(d.series.every(s=>s.observations.length===raw.rows.filter(r=>r.cells[cols[s.original_code]]!=null).length&&new Set(s.observations.map(v=>v.year)).size===s.observations.length),"all nonblank cells retained exactly once");
 ok(d.series.every(s=>s.observations.every(v=>{const x=ar.get(v.year)[ac.indexOf(s.original_code)];return x!==""&&Number.isFinite(Number(x))&&Math.abs(Number(x)-v.value)<=1e-6*Math.max(1,Math.abs(v.value))})),"alternate CSV precision-aware compatibility");
 eq(a.review.reduce((n,x)=>n+x.count,0),1886);ok(a.review.every(x=>x.bad.length===0),"audit compatibility");
 eq(d.series.find(s=>s.original_code==="cor_exp").observations.length,12);eq(d.series.find(s=>s.original_code==="ck").observations.length,69);
 ok(d.series.find(s=>s.original_code==="csh_m").observations.every(v=>v.value<0),"signed imports");
 ok(d.series.every(s=>s.observations.every(v=>v.year>=1951&&v.year<=2023)),"no invented 1950 values");
 const indexed=sc.adapt(c,d);eq(indexed.length,1886);eq(new Set(indexed.map(r=>r.id)).size,1886);
 ok(indexed.every(r=>r.source&&r.rights&&r.origin&&r.detail.includes("Data!")),"indexed cell provenance");
 eq(sc.searchPage(indexed,"PWT11:GRC:cor_exp",{limit:100}).total,12);
 eq(o.entries.length,27);ok(o.entries.every(e=>d.series.some(s=>e.id===c.id+":"+s.indicator&&e.url===s.source)),"source registry");
 return n;
};
