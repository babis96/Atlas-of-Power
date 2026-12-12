const assert=require("node:assert/strict");module.exports=function(a,search,g,x,e,s,d,c){let n=0;function ok(v,msg){assert.ok(v,msg);n++}function bad(fn){assert.throws(fn);n++}
const v=a.integrateGeoCollections(g,d,x,e,s);ok(v.base.records.length===96,"75 + 21 indexed");ok(v.supplement.records.length===24,"42 - 18");const rows=a.geoChronology(v.base,v.supplement,1821,2026);ok(rows.length===120,"unique total");ok(new Set(rows.map(r=>r.id)).size===120,"no duplicate");
ok(rows.filter(r=>r.publication==="indexed").length===96,"indexed");ok(rows.filter(r=>r.publication==="research_sidecar_not_indexed").length===24,"research only");
ok(a.geoChronology(v.base,v.supplement,1979,1980,"ratification_notification").length===10,"notification count");
ok(a.geoChronology(v.base,v.supplement,2000,2000,"currency_conversion_rate_decision")[0].label.includes("340,750"),"conversion decision");
ok(d.records.every(r=>r.source_locator&&r.verified_on==="2026-12-12"),"provenance");ok(d.records.every(r=>!Object.hasOwn(r,"amount")),"no invented loans");
const r=search.adapt(c,d);ok(r.length===21,"adapter count");ok(new Set(r.map(x=>x.id)).size===21,"unique search ids");ok(r.every(x=>x.source&&x.origin&&x.rights),"source attribution");
ok(search.searchPage(r,"ratification_notification",{collection:c.id,from:1979,to:1980,limit:100}).results.length===10,"search ten notifications");
ok(search.searchPage(r,"340,750",{collection:c.id,limit:100}).results.length===1,"conversion searchable");
bad(()=>a.integrateGeoCollections(g,{...d,records:[...d.records.slice(1),{...d.records[0],start:"1982"}]},x,e,s));
bad(()=>a.integrateGeoCollections(g,{...d,records:[...d.records,g.records[0]]},x,e,s));return n;};
