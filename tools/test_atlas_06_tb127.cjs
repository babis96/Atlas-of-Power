const assert=require("node:assert/strict");module.exports=function(a,g,x,e,s,audit){let n=0;function ok(v,msg){assert.ok(v,msg);n++}
const merged=a.mergeGeoSidecars(x,e,s);ok(merged.records.length===42,"42 sidecar events");ok(s.records.length===9,"9 new");ok(audit.eu.notification_matches.length===10&&audit.eu.notification_matches.every(r=>r.expected===r.stored),"10 exact notifications");
const r=a.geoChronology(g,merged,1992,2002);ok(r.some(v=>v.id==="schengen-greece-signature-1992"),"signature");ok(r.some(v=>v.id==="schengen-full-application-2000"&&v.start==="2000-03-26"),"full application");
ok(r.find(v=>v.id==="schengen-border-transition-2000").basis==="bounded_source_interval","interval");
ok(r.find(v=>v.id==="ecb-refinancing-announcement-2000").start==="2000-12-29","announcement");
ok(r.filter(v=>v.start==="2001-01-02"&&v.source==="ecbPress").length===3,"three distinct central bank operations");
ok(r.every(v=>v.orderingPolicy==="partial_dates_grouped_not_imputed"),"ordering");
const ns=a.geoChronology(g,merged,1979,1980,"ratification_notification");ok(ns.length===10&&ns.every((v,i)=>!i||ns[i-1].dateDisplay<=v.dateDisplay),"chronological notifications");
ok(ns.every(v=>v.datePrecision==="day"),"precision");
ok(a.geoChronology(g,merged,2002,2002,"cash_changeover").length===1,"preserve cash event");
ok(audit.bocboe.retrieval.includes("inaccessible")&&audit.oecd.decision.includes("withheld"),"rights and access limits");
return n;};
