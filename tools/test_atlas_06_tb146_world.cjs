"use strict";
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto"),assert=require("node:assert/strict");
module.exports=function(root){
 const base=path.join(root,"atlas-06"),raw=p=>fs.readFileSync(path.join(base,p)),read=p=>JSON.parse(raw(p)),blob=b=>crypto.createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
 const m=read("pwt-world/manifest.json"),ctx=read(m.context.path),core=require("../docs/atlas-06/pwt-world-core.js"),api=require("./atlas_06_tb145_pwt_access.cjs").load(path.join(root,".."));
 assert.equal(blob(raw(m.context.path)),m.context.blob);assert.equal(m.source.sha256,"2a0d214958dd46ad6cb9966f5dfa2fc8ad546475c79ed70564caf7383777aaa1");
 assert.equal(m.parts.length,10);assert.equal(m.countries.length,185);assert.equal(m.variables.length,42);assert.equal(Object.keys(m.context.map).length,37);
 let present=0,missing=0,aliases=0,periods=0;const codes=new Set(),ids=new Set();
 for(const p of m.parts){const b=raw("pwt-world/"+p.name);assert.equal(blob(b),p.blob);const d=JSON.parse(b);assert.deepEqual(d.countries.map(c=>c.code),p.codes);for(const c of d.countries){assert.ok(!codes.has(c.code));codes.add(c.code);assert.equal(core.select(m,d,c.code),c);assert.equal(m.countries.find(x=>x.code===c.code).part,p.name);for(const v of m.variables){for(const [y,x] of core.series(m,c,v.code)){const o=api.observation(c.code,y,v.code);assert.ok(x===o.value);assert.equal(v.definition,o.definition);assert.equal(c.rows[y-1950][1],o.currency_unit);for(const [f,z] of Object.entries(o.flags))assert.equal(c.rows[y-1950][m.row_layout.indexOf(f)],z);assert.ok(!ids.has(o.id));ids.add(o.id);if(x===null)missing++;else present++;if(o.legacy)aliases++}}const old=api.compare(c.code);const next=core.compare(m,c);for(let i=0;i<next.length;i++){assert.deepEqual(next[i],[old[i].start,old[i].end,old[i].real_gdp_cagr]);periods++}}}
 assert.deepEqual([codes.size,ids.size,present,missing,aliases,periods],[185,574980,418397,156583,2977,1295]);
 assert.deepEqual(core.membership(m,ctx,"GRC",1951),[]);assert.ok(core.membership(m,ctx,"GRC",1952).includes("NATO:GR"));assert.ok(core.membership(m,ctx,"BEL",1958).includes("EEC_EU:BE"));assert.equal(core.membership(m,ctx,"GBR",2020).includes("EEC_EU:GB"),false);assert.equal(core.membership(m,ctx,"GRC",2023),null);
 return {present,missing,aliases,net:present-aliases,periods,countries:codes.size};
};
