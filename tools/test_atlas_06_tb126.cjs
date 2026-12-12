const assert=require("node:assert/strict");module.exports=function(a,g,x,d,audit){let n=0;function ok(v,msg){assert.ok(v,msg);n++}function bad(fn){assert.throws(fn);n++}
const merged=a.mergeGeoSidecars(x,d);ok(merged.records.length===33,"9 + 24");ok(d.records.length===24,"new records");ok(new Set(d.records.map(r=>r.id)).size===24,"unique");
const r=a.geoEvidence(g,merged,1979,1980,"ratification_notification");ok(r.length===10,"ten parties");ok(r.every(v=>v.source_locator==="Ratification Details / Notification"&&v.publication==="research_sidecar_not_indexed"),"source and status");
ok(r.find(v=>v.subject==="Ελλάδα").start==="1980-01-24","Greek notification");ok(r.filter(v=>v.range[0]===1979).length===3,"1979 notifications");
ok(a.geoEvidence(g,merged,1979,1979,"parliamentary_ratification").length===1,"separate parliament");
ok(a.geoEvidence(g,merged,1961,1961,"association_agreement_signature")[0].start==="1961-07-09","primary source date");
ok(a.geoEvidence(g,merged,2001,2001,"cash_changeover").length===0,"cash not 2001");
ok(a.geoEvidence(g,merged,2002,2002,"cash_changeover").length===1,"cash 2002");
ok(a.geoEvidence(g,merged,2001,2001,"central_bank_membership").length===1,"central bank membership");
ok(a.geoEvidence(g,merged,1981,1981).some(v=>v.id==="ec-1981"),"indexed accession intact");
bad(()=>a.mergeGeoSidecars(x,x));bad(()=>a.mergeGeoSidecars(x,{records:[],sources:{[Object.keys(x.sources)[0]]:"https://example.invalid"}}));bad(()=>a.mergeGeoSidecars(x,{records:[{id:"bad",source:Object.keys(x.sources)[0]}],sources:{}}));
ok(Object.values(audit.sdds.groups).reduce((s,v)=>s+v.cells,0)===53,"SDDS partition");ok(audit.bocboe.attempts.every(v=>v.result==="tool inaccessible"),"no invented raw");ok(audit.oecd.decision.includes("withheld"),"rights");return n;};
