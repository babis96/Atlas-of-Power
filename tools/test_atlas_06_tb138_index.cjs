"use strict";
const assert=require("node:assert/strict");
module.exports=function(t,p,u,raw,a,cs,sc,registry,prior){
 let n=0;function ok(v,msg){assert.ok(v,msg);n++}
 const map=new Map(u.rows.map(r=>[r[0],r.slice(1)]));
 ok(t.count===5745&&t.rows.length===raw.rows.length,"topic counts");
 ok(new Set(t.rows.map(r=>r[0]+":"+r[1])).size===5745,"topic ids");
 ok(new Set(t.rows.map(r=>r[0])).size===4099,"distinct roll coverage");
 ok(t.rows.every((r,i)=>JSON.stringify(r)===JSON.stringify([...raw.rows[i],...map.get(r[0])])),"exact topic join");
 ok(t.source.commit===raw.source.commit&&t.roll_call_source.commit===u.source.commit,"same snapshot");
 const rows=sc.adapt(cs[0],t);ok(rows.length===5745&&rows.every(r=>r.year>=1946&&r.year<=2020&&r.rights&&r.source&&r.origin),"indexed topics");
 ok(sc.searchPage(rows,"Palestinian conflict",{limit:100}).total===1061,"topic search");
 ok(sc.searchPage(rows,"Nuclear weapons",{from:1980,to:1989}).total===t.rows.filter(r=>r[1]==="nu"&&Number(r[3].slice(0,4))>=1980&&Number(r[3].slice(0,4))<=1989).length,"dated topic search");
 assert.throws(()=>sc.adapt(cs[0],{...t,rows:t.rows.map((r,i)=>i===0?[r[0],r[1],"bad",r[3],r[4]]:r)}),/Invalid UNGA topic row/);n++;
 ok(p.count===146&&p.series.length===2&&p.series.every(s=>s.observations.length===73),"PWT coverage");
 ok(p.series.every(s=>s.unit==="ratio (fraction of output-side GDP)"&&s.source_unit.includes("Percent")&&s.observations.every((x,i)=>x.year===1951+i&&Number(x.raw)===x.value&&x.value>0&&x.value<1)),"PWT units and precision");
 ok(p.series[0].observations.at(-1).raw==="0.659396827220917"&&p.series[1].observations.at(-1).raw==="0.235378801822662","exact displayed endpoints");
 ok(a.mirror.review.reduce((n,r)=>n+r.checks.length,0)===146&&a.mirror.review.every(r=>r.checks.every(x=>Math.abs(Number(x.mirror)-Number(x.raw))<=0.00500001)),"PWT two-decimal mirror compatibility");
 ok(p.series.every(s=>!prior.some(x=>x.indicator===s.indicator)),"no PWT duplicate");
 const econ=sc.adapt(cs[1],p);ok(econ.length===146&&econ.every(x=>x.rights&&x.source),"PWT index");
 ok(registry.entries.length===3&&registry.entries.every(e=>cs.some(c=>c.id===e.collection)&&e.rights&&e.url),"registry coverage");
 return n;
};
