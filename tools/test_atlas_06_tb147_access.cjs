"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict");
(async()=>{const base=path.join(__dirname,"../docs/atlas-06"),read=p=>JSON.parse(fs.readFileSync(path.join(base,p),"utf8")),m=read("pwt-world/manifest.json"),ctx=read(m.context.path),ext=read("tb147-pwt-context-extension.json"),C=require("../docs/atlas-06/pwt-world-core.js"),[mm,cc]=C.extend(m,ctx,ext);
assert.ok(C.membership(mm,cc,"FIN",2023).includes("NATO:FI"));assert.ok(!C.membership(mm,cc,"FIN",2020).includes("NATO:FI"));assert.ok(!C.membership(mm,cc,"GBR",2023).includes("EEC_EU:GB"));
let n=0;const loader=C.createLoader(m,async p=>{n++;return read("pwt-world/"+p.name)}),[a]=await loader(["GRC"]);assert.equal(n,1);assert.equal(C.indexSeries(m,a)[50][1],100);
const same=m.countries.find(x=>x.part===m.countries.find(y=>y.code==="GRC").part&&x.code!=="GRC").code;const [b,c]=await loader(["GRC",same]);assert.equal(n,2);assert.equal(b.code,"GRC");assert.equal(c.code,same);await loader(["GRC",same]);assert.equal(n,2);
const fresh=C.createLoader(m,async p=>{n++;return read("pwt-world/"+p.name)});await fresh(["GRC",same]);assert.equal(n,3);await assert.rejects(()=>fresh(["GRC",same,"FIN"]));console.log("TB147_PWT_BOUNDED_ACCESS_PASS");
})().catch(e=>{console.error(e);process.exitCode=1});
