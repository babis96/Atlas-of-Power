"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),crypto=require("node:crypto"),vm=require("node:vm");
const A=require("../docs/atlas-02/search-core.js"),E=require("../docs/atlas-02/explorer-core.js");
const root=path.resolve(__dirname,"../docs"),read=p=>fs.readFileSync(path.join(root,p)),json=p=>JSON.parse(read(p));
const legacy=json("atlas-02/collections.json").collections,extra=json("atlas-02/mobile-collections.json").collections;
const ids=new Set(extra.map(c=>c.id)),combined=[...legacy.filter(c=>!ids.has(c.id)),...extra];
assert.equal(combined.length,16);assert.equal(new Set(combined.map(c=>c.id)).size,16);
assert.equal(extra.reduce((n,c)=>n+c.count,0),238);
assert.equal(combined.reduce((n,c)=>n+c.count,0)-legacy.reduce((n,c)=>n+c.count,0),226);
for(const c of extra){const bytes=read(c.path),hash=crypto.createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");assert.equal(hash,c.blob);const rows=A.adapt(c,A.parse(bytes.toString("utf8"),c.adapter));assert.equal(rows.length,c.count);assert.equal(new Set(rows.map(r=>r.id)).size,rows.length);assert.ok(rows.every(r=>r.source.startsWith("http")&&r.rights&&r.origin.includes(c.commit)));assert.ok(rows.some(r=>r.year!==null));}
const h=legacy.find(c=>c.id==="history"),i=legacy.find(c=>c.id==="institutions"),graphs=[E.buildGraph(h,json(h.path)),E.buildGraph(i,json(i.path))];
assert.equal(graphs[0].nodes.size,2495);assert.equal(graphs[1].nodes.size,31);
for(const g of graphs){assert.ok(g.edges.length>0);assert.ok(g.edges.every(e=>g.nodes.has(e.subject)&&g.nodes.has(e.object)&&e.sources.length&&e.rights));}
const same=E.findNodes(graphs[1],"Εθνική Τράπεζα",A.fold).filter(n=>n.label==="Εθνική Τράπεζα");
assert.ok(same.length>=2);assert.notEqual(same[0].id,same[1].id);
for(const n of same){const c=E.entityCard(graphs[1],n.id);assert.ok(c.relations.every(e=>e.subject===n.id||e.object===n.id));const t=E.timeline(c.relations);assert.equal(t.dated.length+t.undated.length,c.relations.length);assert.ok(t.dated.every((e,j)=>j===0||e.year>=t.dated[j-1].year));const net=E.neighborhood(c,2);assert.ok(net.edges.length<=2);assert.equal(net.total,c.relations.length);}
const sample={id:"test",commit:"abc",origin_path:"docs/test",rights:"facts"};
const synthetic=E.buildGraph(sample,{nodes:[{id:"a",label:"X"},{id:"b",label:"X"},{id:"c",label:"Y"}],edges:[{subject:"a",object:"c",year:1950,predicate:"p",sources:["https://example.org"]},{subject:"b",object:"c",predicate:"p",sources:["https://example.org"]},{subject:"a",object:"b",predicate:"unverified"}]});
assert.equal(synthetic.edges.length,2);assert.equal(E.entityCard(synthetic,"a").relations.length,1);assert.equal(E.entityCard(synthetic,"c").relations[0].direction,"in");assert.equal(E.timeline(E.entityCard(synthetic,"b").relations).undated.length,1);
for(const p of ["atlas-02/mobile-workspace.html","atlas-02/mobile-explorer.html"]){const html=read(p).toString("utf8"),inline=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];assert.equal(inline.length,1);new vm.Script(inline[0][1]);}
console.log(JSON.stringify({status:"PASS",collections:combined.length,index_rows:combined.reduce((n,c)=>n+c.count,0),new_snapshot_rows:238,graphs:graphs.map(g=>({namespace:g.namespace,nodes:g.nodes.size,edges:g.edges.length})),identity_join:false}));
