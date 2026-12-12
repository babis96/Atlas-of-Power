const assert=require("node:assert/strict");module.exports=function(a,g,x,audit){let n=0;function ok(v,msg){assert.ok(v,msg);n++}
ok(x.records.length===9,"sidecar count");ok(new Set(x.records.map(r=>r.id)).size===9,"unique ids");
const rows=a.geoEvidence(g,x,1974,1975);for(const r of audit.geopolitics.added){ok(rows.some(v=>v.id===r.id&&v.start===r.date&&v.sourceUrl===r.source&&v.publication==="research_sidecar_not_indexed"),r.id)}
ok(rows.find(v=>v.id==="coe-parliamentary-election-condition-1974").start==="1974-09-27","exact date");
ok(rows.find(v=>v.id==="coe-invitation-1974").predicate!==rows.find(v=>v.id==="coe-reaccession-1974").predicate,"invitation separate");
ok(a.geoEvidence(g,x,1975,1975,"delegation_credentials_ratified").length===1,"credentials month");
ok(a.geoEvidence(g,x,1974,1974,"delegation_credentials_ratified").length===0,"date exclusion");
ok(rows.find(v=>v.id==="coe-request-opinion-1974").additionalSourceUrls.includes(x.sources["coe-retrospective-2022"]),"source-local supplement");
const q={sources:{one:"https://example.invalid/a",two:"https://example.invalid/b"},records:[{id:"sample",start:"1974",source:"one",additional_sources:["two"]}]};
ok(a.geoEvidence(q,{records:[],sources:{}},1974,1974)[0].additionalSourceUrls[0]===q.sources.two,"indexed supplement local");
ok(audit.bocboe.retrieval.includes("inaccessible")&&audit.bocboe.decision.startsWith("No numeric"),"no invented official CSV");
ok(audit.oecd.decision.includes("withheld")&&audit.sdds.decision.includes("unresolved"),"rights gate");
return n;};
