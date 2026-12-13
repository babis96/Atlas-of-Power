"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),crypto=require("node:crypto"),vm=require("node:vm");
const root=path.resolve(process.argv[2]||"build/atlas-mobile"),read=p=>fs.readFileSync(path.join(root,p)),A=require(path.join(root,"central-search-core.js")),B=require(path.join(root,"central-analysis.js"));
const reg=JSON.parse(read("central-registry.json")).collections;
assert.equal(reg.length,408);assert.equal(new Set(reg.map(c=>c.id)).size,408);
let total=0,maxRows=0,maxHeap=0,seriesCount=0;const adapters=new Set();
for(const c of reg){
 const bytes=read("central-data/"+c.path);const hash=crypto.createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");assert.equal(hash,c.blob,c.id);
 const data=A.parse(bytes.toString("utf8"),c.adapter),rows=A.adapt(c,data);assert.equal(rows.length,c.count,c.id);
 assert.equal(new Set(rows.map(r=>r.id)).size,rows.length,c.id+" unique row IDs");
 assert.ok(rows.every(r=>r.rights&&/^https?:\/\//.test(r.source)&&r.origin.includes(c.commit)),c.id+" provenance");
 const p=A.searchPage(rows,"Ελλάδα",{limit:3});assert.ok(p.results.length<=3);assert.ok(p.total>=p.results.length);
 const s=B.seriesList(c,data);seriesCount+=s.length;for(const x of s){assert.ok(x.unit&&x.source&&x.origin&&x.rights);assert.ok(x.points.every((p,i)=>Number.isInteger(p.year)&&(i===0||p.year>x.points[i-1].year)));assert.ok(x.points.every(p=>p.value===null||Number.isFinite(p.value)))}
 total+=rows.length;maxRows=Math.max(maxRows,rows.length);adapters.add(c.adapter);maxHeap=Math.max(maxHeap,process.memoryUsage().heapUsed);
}
assert.equal(total,591238);assert.equal(adapters.size,34);
const sample={adapter:"external_economics",commit:"abc",origin_path:"docs/a",rights:"facts"};
const d={series:[{indicator:"a",unit:"% GDP",frequency:"annual",observations:[{year:1950,value:0},{year:1951,value:null},{year:1952,value:2},{year:1952,value:3},{period:"1953-01",value:7}]},{indicator:"b",unit:"USD",frequency:"monthly",observations:[{year:1950,value:9}]}]};
const [s]=B.seriesList(sample,d);assert.equal(s.points.length,2);assert.equal(s.points[0].value,0);assert.equal(s.points[1].value,null);assert.deepEqual(s.duplicateYears,[1952]);
const aligned=B.alignSeries(s,{points:[{year:1951,value:8},{year:1954,value:3}]},1950,1954);assert.equal(aligned.length,3);assert.equal(aligned[2].a,null);assert.equal(aligned[1].b.value,8);
const html=read("central-workspace.html").toString("utf8");const inline=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];assert.equal(inline.length,1);new vm.Script(inline[0][1]);new vm.Script(read("central-worker.js").toString("utf8"));
console.log(JSON.stringify({status:"PASS",collections:reg.length,index_rows:total,adapters:adapters.size,max_rows_per_collection:maxRows,sampled_heap_bytes:maxHeap,annual_series:seriesCount}));
