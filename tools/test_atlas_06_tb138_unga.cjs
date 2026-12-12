"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),core=require("../docs/atlas-06/unga-core.js");
module.exports=function(root){
 const d=path.join(root,"atlas-06"),read=f=>JSON.parse(fs.readFileSync(path.join(d,f),"utf8")),m=read("tb138-unga-manifest.json"),roll=read("tb137-unga-roll-calls.json"),topics=read(m.topics_file),shards=m.shards.map(x=>read(x.file)),lab=core.create(m,roll,topics,shards);
 let n=0;function eq(a,b){assert.deepEqual(a,b);n++}function ok(a){assert.ok(a);n++}
 const id=c=>lab.entities.find(x=>x.code===c).id,gr=id("GR"),us=id("US"),tr=id("TR"),it=id("IT");
 const pick=r=>[r.common,r.same,r.opposite,r.partial,r.aRecorded,r.bRecorded];
 eq(lab.entities.length,200);eq(lab.topics.length,6);eq(lab.entities.reduce((n,x)=>n+x.count,0),870109);
 eq(lab.entities.filter(x=>x.code===null).map(x=>x.name).sort(),["Federal Republic of Germany","Yemen Arab Republic","Zanzibar"]);
 eq(pick(lab.compare(gr,us,1946,2020)),[6053,2545,1591,1917,6081,6156]);
 eq(pick(lab.compare(gr,tr,1946,2020)),[5944,4621,215,1108,6081,6058]);
 eq(pick(lab.compare(gr,it,1981,2020,"me")),[851,702,29,120,852,866]);
 eq(pick(lab.compare(gr,us,1946,2020,"nu")),[838,393,198,247,843,850]);
 const a=lab.compare(gr,us,1946,2020),b=lab.compare(us,gr,1946,2020);
 eq(a.agreement,b.agreement);eq(a.ordinal,b.ordinal);eq(a.matrix,b.matrix[0].map((_,i)=>b.matrix.map(r=>r[i])));
 eq(a.annual.reduce((n,r)=>n+r.common,0),a.common);eq(a.annual.reduce((n,r)=>n+r.same,0),a.same);
 eq(a.matrix.flat().reduce((n,x)=>n+x,0),a.common);
 eq(a.agreement,2545/6053);eq(a.ordinal,(2545+1917/2)/6053);
 const rank=lab.rank(gr,1946,2020,"",100);ok(rank.every((r,i)=>r.common>=100&&r.id!==gr&&(i===0||rank[i-1].agreement>=r.agreement)));
 eq(rank.find(r=>r.id===us).common,6053);eq(lab.rank(gr,1946,2020,"",10000).length,0);
 const e=lab.evidence(gr,us,1946,2020,"",0,25,"opposite"),f=lab.evidence(gr,us,1946,2020,"",25,25,"opposite");eq(e.total,1591);eq(e.rows.length,25);ok(e.rows.every(r=>Math.abs(r.aVote-r.bVote)===2));ok(e.rows.every(r=>!f.rows.some(s=>s.id===r.id)));
 for(const bad of [()=>lab.compare(gr,gr,1946,2020),()=>lab.compare(gr,us,2020,1946),()=>lab.compare(gr,us,1946,2020,"fake"),()=>lab.rank(gr,1946,2020,"",0),()=>lab.evidence(gr,us,1946,2020,"",-1)]){assert.throws(bad);n++}
 const zero=lab.compare(gr,us,1946,1946);ok(zero.common<=zero.eligible);
 assert.throws(()=>core.create(m,roll,topics,[...shards.slice(0,-1),shards[0]]));n++;
 return n;
};
