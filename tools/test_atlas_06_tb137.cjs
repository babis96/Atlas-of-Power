"use strict";
const assert=require("node:assert/strict");
module.exports=function(g,u,p,a,cs,sc,registry,prior){
 let n=0;function ok(v,msg){assert.ok(v,msg);n++}
 const map=new Map(u.rows.map(r=>[r[0],r.slice(1)]));
 ok(map.size===6203&&u.count===6203,"roll ids");
 ok(g.count===6081&&new Set(g.rows.map(r=>r[0])).size===6081,"Greek vote ids");
 ok(g.rows.every(([id,v,date,res])=>map.has(id)&&map.get(id)[0]===date&&map.get(id)[1]===res),"same-snapshot exact joins");
 const counts={yes:0,no:0,abstain:0};g.rows.forEach(r=>counts[r[1]]++);
 ok(counts.yes===4073&&counts.no===693&&counts.abstain===1315,"vote counts");
 ok(g.rows.map(r=>r[2]).sort().at(0)==="1946-01-01"&&g.rows.map(r=>r[2]).sort().at(-1)==="2020-01-14","date range");
 ok(g.rows.filter(r=>!r[3]).length===156,"blank resolution strings retained");
 ok(g.source.blob==="10eaa7bbd26fcc95e52b37c1486eac17eb707860"&&u.source.blob==="e2333b97696fe2f45538e2aba0688b3af6e1cf18"&&g.source.commit===u.source.commit,"pinned source blobs");
 const rows=sc.adapt(cs[0],g),rolls=sc.adapt(cs[1],u),econ=sc.adapt(cs[2],p);
 ok(rows.length===6081&&rolls.length===6203&&econ.length===219,"indexed counts");
 ok(rows.every(x=>x.source&&x.origin&&x.rights&&x.year>=1946&&x.year<=2020),"vote provenance and dates");
 ok(sc.searchPage(rows,"Ελλάδα ΟΗΕ",{from:2020,to:2020}).total===g.rows.filter(r=>r[2].startsWith("2020")).length,"search by year");
 assert.throws(()=>sc.adapt(cs[0],{...g,rows:g.rows.map((r,i)=>i===0?[r[0],"absent",r[2],r[3]]:r)}),/Invalid unvotes row/);
 n++;
 ok(p.series.length===3&&p.count===219&&p.series.every(s=>s.observations.length===73),"PWT coverage");
 ok(p.series.every(s=>s.observations.every((x,i)=>x.year===1951+i&&Number(x.raw)===x.value&&Number.isFinite(x.value))),"PWT precision");
 ok(a.mirror.review.reduce((n,x)=>n+x.within_limit,0)===219&&a.mirror.review.every(r=>r.checks.every(x=>Math.abs(Number(x.mirror)-Number(x.raw))<=r.limit)),"PWT rounding compatibility");
 ok(p.series.every(s=>!prior.some(t=>t.indicator===s.indicator)),"no PWT duplicate");
 ok(registry.entries.length===5&&registry.entries.every(e=>cs.some(c=>c.id===e.collection)&&e.rights&&e.url),"registry coverage");
 return n;
};
