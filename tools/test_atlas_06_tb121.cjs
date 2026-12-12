
const assert=require("node:assert/strict");
module.exports=function(a,inst,base,extra){
let n=0;function ok(v,msg){assert.ok(v,msg);n++}function throws(fn,msg){assert.throws(fn,undefined,msg);n++}
ok(a.institutional(inst,"finance_maritime:nbg",1821,2026).rows.length===5,"NBG regression");
ok(a.institutional(inst,"development_finance:ate",1821,1928,true).rows.length===0,"lower bound before");
ok(a.institutional(inst,"development_finance:ate",1821,1928,true).excluded.outside===2,"outside count");
ok(a.institutional(inst,"development_finance:ate",1929,1929,true).rows.length===2,"boundary inclusive");
ok(a.institutional(inst,"development_finance:ate",1930,2026,false).excluded.undated===2,"undated opt-in");
const altered=JSON.parse(JSON.stringify(inst));altered.edges[0].year=0;
throws(()=>a.institutional(altered,"development_finance:ate",1821,2026),"invalid unrelated year");
altered.edges[0].year=1856;altered.edges[0].not_before=1900;
throws(()=>a.institutional(altered,"finance_maritime:nbg",1821,2026),"contradictory date");
ok(a.geoEvidence(base,extra,1974,1974,"military_command_withdrawal").length===1,"NATO regression");
ok(a.geoEvidence(base,extra,1980,1980,"military_command_reintegration")[0].publication==="research_sidecar_not_indexed","sidecar regression");
throws(()=>a.geoEvidence(base,{...extra,records:[...extra.records,extra.records[0]]},1900,1901),"duplicate supplement");
throws(()=>a.geoEvidence(base,{...extra,records:[{...extra.records[0],source:"missing"}]},1800,1801),"missing filtered source");
throws(()=>a.geoEvidence(base,{...extra,records:[{...extra.records[0],additional_sources:["missing"]}]},1800,1801),"missing supplemental source");
throws(()=>a.geoEvidence(base,{...extra,records:[{...extra.records[0],id:base.records[0].id}]},1800,1801),"cross duplicate");
ok(base.records.length===75,"base unchanged");
const d=a.institutionalPaths(inst,"finance_maritime:nbg",1821,2026,false,1);
const p=a.institutionalPaths(inst,"finance_maritime:nbg",1821,2026,false,2);
ok(d.nodes.length===6,"direct nodes");ok(p.nodes.some(v=>v.id==="finance_maritime:state"&&v.distance===2),"second level state");
ok(p.edges.length===6,"actual edges only");ok(!p.nodes.some(v=>v.id==="bank_athens:nbg"),"namespace preserved");
ok(new Set(p.edges.map(e=>e.id)).size===p.edges.length,"no repeated edges");
ok(a.institutionalPaths(inst,"development_finance:ate",1821,1928,true,3).edges.length===0,"lower bounds in traversal");
throws(()=>a.institutionalPaths(inst,"finance_maritime:nbg",1821,2026,false,4),"invalid depth");
ok(a.geoEvidence(base,extra,1974,1974,"reaccession").some(v=>v.id==="coe-reaccession-1974"&&v.publication==="research_sidecar_not_indexed"),"CoE separate event");
ok(["nato-military-withdrawal-1974","nato-military-return-1980","coe-reaccession-1974"].every(id=>extra.records.filter(r=>r.id===id).length===1),"original sidecar records preserved exactly once");
return n;
};
