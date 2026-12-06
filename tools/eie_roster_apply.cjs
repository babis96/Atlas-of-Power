'use strict';
const fs=require('node:fs');
function apply(c,b,g,m){
 const clone=x=>JSON.parse(JSON.stringify(x));
 c=clone(c);b=clone(b);g=clone(g);
 if(m.schema!==1||m.source_key!=="eie_catalogue_membership_1946_1958"||m.proposed.length>200||m.source.url!==c.source||!m.source.methodology_url)throw Error("bad manifest");
 const nodeIds=new Set(g.nodes.map(n=>n.id));
 const norm=s=>s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/[\s-]+/g," ").trim().split(" ").sort().join(" ");
 const labels=new Set(g.nodes.filter(n=>n.kind==="person").map(n=>norm(n.label)));
 const catalogue=new Map(c.entries.map(e=>[e.url,e]));
 const claimKeys=new Set(g.claims.map(x=>JSON.stringify([x.subject,x.object,x.predicate,x.start??null,x.end??null,x.source])));
 const report={inserted:0,already:0,deferred:[],reviewPromotions:0};
 if(g.sources[m.source_key]&&JSON.stringify(g.sources[m.source_key])!==JSON.stringify(m.source))throw Error("source conflict");
 for(const p of m.proposed){
   const e=catalogue.get(p.catalogue_url);const n=p.node;const q=p.claim;
   if(!e||e.title!==n.label||n.kind!=="person"||n.identity_status!=="source_local"||q.subject!==n.id||q.object!=="parliament_gr"||q.predicate!=="listed_member"||q.start!==null||q.end!==null||q.source!==m.source_key||q.status!=="documented"||!q.source_locator.includes(e.url))throw Error("invalid staged entry");
   const key=JSON.stringify([q.subject,q.object,q.predicate,q.start,q.end,q.source]);
   if(nodeIds.has(n.id)&&claimKeys.has(key)){if(e.catalogue_graph_node_id!==n.id)throw Error("missing stable catalogue link");report.already++;continue}
   if(e.graph_source_key||e.catalogue_graph_node_id||nodeIds.has(n.id)||labels.has(norm(n.label))){report.deferred.push({title:e.title,reason:"new identity/source conflict"});continue}
   const old=b.entries[e.url];
   if(old&&old.status!==e.review_status)throw Error("registry mismatch");
   g.nodes.push(n);g.claims.push(q);nodeIds.add(n.id);labels.add(norm(n.label));claimKeys.add(key);
   e.catalogue_graph_node_id=n.id;
   b.entries[e.url]={...(old||{}),title:e.title,status:e.review_status,graph_source_key:e.graph_source_key??null,catalogue_graph_node_id:n.id};
   report.inserted++;
 }
 if(report.inserted)g.sources[m.source_key]=m.source;
 if(g.nodes.length!==nodeIds.size||g.claims.length!==claimKeys.size||g.claims.some(q=>!nodeIds.has(q.subject)||!nodeIds.has(q.object)||!g.sources[q.source]))throw Error("graph integrity");
 return {catalogue:c,registry:b,graph:g,report};
}
module.exports={apply};
if(require.main===module){const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));const result=apply(read('docs/eie-catalogue.json'),read('docs/eie-batch-state.json'),read('docs/military-political-1941-1974.json'),read(process.argv[2]||'docs/eie-roster-stage-200.json'));console.log(JSON.stringify(result.report,null,2));if(process.argv.includes('--apply')){for(const [p,o] of [['docs/eie-catalogue.json',result.catalogue],['docs/eie-batch-state.json',result.registry],['docs/military-political-1941-1974.json',result.graph]]){fs.writeFileSync(p+'.tmp',JSON.stringify(o,null,2)+'\n');fs.renameSync(p+'.tmp',p);}}}
