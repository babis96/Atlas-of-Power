"use strict";
(function(){
 const d=window.ATLAS_AGGREGATE,el=id=>document.getElementById(id);
 const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const fmt=n=>n.toLocaleString("el-GR");
 if(!d||!Array.isArray(d.source_coverage)||!Array.isArray(d.office_periods)){el("source-status").textContent="Η νέα εξαγωγή δεν είναι διαθέσιμη.";el("period-status").textContent="Δεν υπάρχουν διαθέσιμες περίοδοι.";return;}
 const s=d.source_coverage;
 el("source-cards").replaceChildren(...s.map(r=>{
  const card=node("article");card.className="source-card";
  const title=node("h3",r.repository),lic=node("p","Άδεια: "+r.license),v=node("p","Έκδοση: "+r.version),counts=node("p",fmt(r.terms)+" θητείες · "+fmt(r.claims)+" τεκμήρια · "+fmt(r.edges)+" ακμές");
  card.append(title,lic,v,counts);
  if(typeof r.url==="string"&&r.url.startsWith("https://")){const link=node("a","Πηγή / τεκμηρίωση");link.href=r.url;card.append(link);}
  return card;
 }));
 el("source-status").textContent=fmt(s.length)+" καταχωρισμένες πηγές · "+fmt(s.reduce((a,r)=>a+r.terms,0))+" θητείες · "+fmt(s.reduce((a,r)=>a+r.claims,0))+" τεκμήρια.";
 const p=d.office_periods.filter(r=>Number.isInteger(r.start)&&Number.isInteger(r.end)),max=Math.max(1,...p.map(r=>r.records));
 el("period-buttons").replaceChildren(...p.map(r=>{
  const b=node("button");b.type="button";b.className="period-button";
  const meter=node("meter");meter.min=0;meter.max=max;meter.value=r.records;meter.setAttribute("aria-label",r.period+": "+fmt(r.records));
  b.append(node("span",r.period),node("strong",fmt(r.records)+" εγγραφές"),meter);
  b.addEventListener("click",()=>{
   el("history-source").value="greek_offices";el("history-source").dispatchEvent(new Event("change"));
   el("history-start").value=String(r.start);el("history-end").value=String(r.end);
   el("history-start").dispatchEvent(new Event("change"));
   el("history-source").focus({preventScroll:true});el("historical").scrollIntoView({block:"start"});
  });return b;
 }));
 const unknown=d.office_periods.find(r=>r.period==="unknown")?.records||0,outside=d.office_periods.find(r=>r.period==="outside")?.records||0;
 el("period-status").textContent=fmt(p.reduce((a,r)=>a+r.records,0))+" εντός περιόδων · "+fmt(unknown)+" χωρίς έγκυρη ημερομηνία · "+fmt(outside)+" εκτός περιόδων.";
})();
