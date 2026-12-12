"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),core=require("../docs/atlas-06/unga-core.js"),ctx=require("../docs/atlas-06/unga-context.js");
module.exports=function(root){
 const d=path.join(root,"atlas-06"),read=f=>JSON.parse(fs.readFileSync(path.join(d,f),"utf8")),m=read("tb138-unga-manifest.json"),lab=core.create(m,read("tb137-unga-roll-calls.json"),read(m.topics_file),m.shards.map(x=>read(x.file))),doc=read("tb139-unga-institutions.json"),context=ctx.create(lab,doc),id=c=>lab.entities.find(x=>x.code===c).id;
 let n=0;function eq(a,b){assert.deepEqual(a,b);n++}function ok(a){assert.ok(a);n++}
 const pick=r=>[r.common,r.same,r.opposite,r.partial],gr=id("GR"),us=id("US"),gb=id("GB"),it=id("IT"),mk=id("MK");
 const r=context.analysis(gr,us,1946,2020);
 eq(doc.records.length,56);eq(r.periods.map(p=>pick(p)),[[297,212,30,55],[699,489,44,166],[609,306,78,225],[602,244,107,251],[1438,299,574,565],[638,268,156,214],[853,307,327,219],[917,420,275,222]]);
 eq(r.periods.reduce((n,p)=>n+p.common,0),6053);eq(r.periods.reduce((n,p)=>n+p.same,0),2545);
 eq(r.shared.length,1);eq(r.shared[0].institution,"NATO");eq(r.shared[0].from,"1952-02-18");eq(pick(r.shared[0]),[5735,2320,1559,1856]);
 const uk=context.analysis(gr,gb,1946,2020).shared.find(x=>x.institution==="EEC_EU");eq(uk.toExclusive,"2020-02-01");eq(pick(uk),[3851,2585,329,937]);
 const eu=context.analysis(gr,it,1946,2020).shared.find(x=>x.institution==="EEC_EU");eq(pick(eu),[3845,3107,109,629]);
 eq(context.analysis(gr,mk,1946,2020).shared[0].common,0);eq(context.analysis(gr,mk,1946,2020).shared[0].agreement,null);
 eq(context.analysis(gr,us,1946,1951).shared.length,0);
 eq(context.analysis(gr,us,1960,1970).periods.map(p=>[p.from,p.to]),[[1960,1966],[1967,1970]]);
 const t=lab.compareDates(gr,us,"1946-01-01","2021-01-01","nu");eq(pick(t),[838,393,198,247]);eq(pick(lab.compareDates(us,gr,"1952-02-18","2021-01-01")),pick(r.shared[0]));
 ok(r.membershipsA.every(x=>x.url.startsWith("https://")));ok(r.membershipsB.every(x=>x.url.startsWith("https://")));
 for(const bad of [()=>lab.compareDates(gr,us,"1952-02-30","2021-01-01"),()=>lab.compareDates(gr,us,"2020-01-01","2020-01-01"),()=>context.analysis(gr,gr,1946,2020),()=>ctx.create(lab,{...doc,records:[...doc.records,doc.records[0]]}),()=>ctx.create(lab,{...doc,periods:doc.periods.slice(1)})]){assert.throws(bad);n++}
 const audit=read("tb139-pwt-mirror-audit.json"),candidate=JSON.parse(fs.readFileSync(path.join(root,"../research/pwt/tb139-alternate-greece.json"),"utf8"));
 eq(audit.source.blob,candidate.source.blob);eq(candidate.rows.length,74);eq(audit.numeric_cells,2977);eq(audit.review.reduce((n,x)=>n+x.rows,0),1091);ok(audit.review.every(x=>x.bad===0&&x.missing===0));ok(audit.review.some(x=>x.exact<x.rows));
 return n;
};
