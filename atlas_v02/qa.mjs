import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {resolve} from "node:path";
import {normalize,parseData,buildRows,searchRows} from "./search.mjs";
const root=fileURLToPath(new URL("../",import.meta.url));
const read=p=>readFileSync(resolve(root,p));
const json=p=>JSON.parse(read(p));
const gitBlob=b=>createHash("sha1").update("blob "+b.length+"\0").update(b).digest("hex");
const manifest=json("atlas_v02/collections.json"), press=json("atlas_v02/press-index.json"), sources=json("atlas_v02/sources.json");
const unique=rows=>assert.equal(new Set(rows.map(r=>r.id)).size,rows.length);
unique(manifest.collections);unique(sources.sources);unique(press.items);
assert.equal(press.items.length,50);assert.equal(press.coverage.manifest_count,53);
assert.equal(press.items.reduce((s,x)=>s+(x.canvas_count??0),0),22399);
assert.equal(press.coverage.whole_issue_count,null);
assert.equal(normalize("ΒΕΝΙΖΈΛΟΣ"),normalize("Βενιζέλος"));
const qs={history:"Βενιζέλος",institutions:"Τράπεζα",ekt:"Νευροφυσιολογίας",sealit:"was_constructed_by",economy:"ΑΕΠ 1833",context:"δημοκρατία 1821",press:"Αλλαγή"};
const counts={};let sum=0;
for(const c of manifest.collections){
 assert.match(c.ref,/^[0-9a-f]{40}$/);assert.match(c.blob,/^[0-9a-f]{40}$/);
 assert.ok(c.license&&c.attribution);
 let d;
 if(c.availability==="inherited-local-snapshot"){const b=read(c.path);assert.equal(gitBlob(b),c.blob,c.id+" blob mismatch");d=parseData(b.toString("utf8"),c.path);}
 else if(c.id==="press"){assert.equal(press.upstream.ref,c.ref);assert.equal(press.upstream.blob,c.blob);d=press;}
 else if(c.id==="press_qa"){assert.equal(press.upstream.qa_blob,c.blob);assert.deepEqual(press.coverage,c.metrics);}
 if(!c.searchable)continue;
 const rows=buildRows(c.id,d);unique(rows);assert.ok(rows.every(x=>x.id.startsWith(c.id+":")));
 const hit=searchRows(rows,qs[c.id]);assert.ok(hit.total>0);assert.ok(hit.results.length<=25);
 assert.equal(searchRows(rows,"").total,0);assert.equal(searchRows(rows,"zzzz-unfindable-90878").total,0);
 assert.throws(()=>searchRows(rows,"a",101));
 if(c.id==="history"){const ids=new Set(d.nodes.map(x=>x.id)),src=new Set(sources.sources.map(x=>x.id));assert.ok(d.claims.every(x=>ids.has(x.subject)&&ids.has(x.object)&&src.has("history:"+x.source)));assert.equal(d.claims.length,c.metrics.claims);}
 counts[c.id]={rows:rows.length,hits:hit.total};sum+=rows.length;
}
assert.equal(sum,20260);assert.equal(sources.sources.length,450);
console.log(JSON.stringify({result:"PASS",collections:manifest.collections.length,searchable:Object.keys(counts).length,rows:sum,counts,pressGap:"50 metadata items vs 53 QA manifests; unresolved"},null,2));
