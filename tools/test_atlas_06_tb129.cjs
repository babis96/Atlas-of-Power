const assert=require("node:assert/strict");module.exports=function(a,g,x,e,s,p,mi,overlay,c){let n=0;function ok(v,msg){assert.ok(v,msg);n++}
const v=a.integrateGeoCollections(g,p,x,e,s,mi),rows=a.geoChronology(v.base,v.supplement,1821,2026);
ok(rows.length===126,"126 distinct events");ok(v.base.records.length===96,"index unchanged");ok(v.supplement.records.length===30,"30 research records");ok(new Set(rows.map(r=>r.id)).size===126,"no duplicates");ok(mi.records.length===6,"six acts and legal effects");
const tr=rows.find(r=>r.id==="ecb-greek-reserve-transition-2001");ok(tr.start==="2001-01-01"&&tr.end==="2001-01-23"&&tr.basis==="bounded_source_interval","actual interval");
ok(rows.find(r=>r.id==="ecb-minimum-reserves-regulation-force-2000").start==="2000-11-18","publication date");ok(rows.find(r=>r.id==="euro-legal-transition-2001").end==="2001-12-31","currency legal transition");
ok(overlay.entries.length===Object.keys(p.sources).length,"complete source keys");ok(new Set(overlay.entries.map(r=>r.id)).size===overlay.entries.length,"source ids");
ok(overlay.entries.every(r=>r.collection===c.id&&r.url===p.sources[r.id.slice(c.id.length+1)]&&r.rights===c.rights),"source attribution");
ok(p.records.every(r=>[r.source,...(r.additional_sources??[])].every(k=>overlay.entries.some(z=>z.id===c.id+":"+k&&z.record_ids.includes(r.id)))),"complete record references");
ok(Object.values(overlay.counts).reduce((a,b)=>a+b,0)===overlay.entries.length,"source counts");return n;};
