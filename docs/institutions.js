"use strict";
(function(){
 const d=window.ATLAS_AGGREGATE;
 const el=id=>document.getElementById(id);
 if(!d||d.schema!==1){el("institution-status").textContent="Δεν υπάρχει πιστοποιημένο συγκεντρωτικό αρχείο.";return;}
 const fmt=n=>n.toLocaleString("el-GR");
 const clean=s=>String(s||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
 const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const counts=[["Τύποι αξιωμάτων",d.institutions.length],["Εγγραφές αξιωμάτων",d.metrics.political_offices],["Με έγκυρη μορφή ημερομηνίας",d.institutions.reduce((n,r)=>n+r.dated,0)],["Χωρίς έγκυρη μορφή ημερομηνίας",d.institutions.reduce((n,r)=>n+r.records-r.dated,0)]];
 el("institution-cards").replaceChildren(...counts.map(([label,value])=>{const box=node("div");box.className="stat";box.append(node("span",label),node("strong",fmt(value)));return box;}));
 el("aggregate-hash").textContent=d.database_sha256;
 function render(){
  const q=clean(el("institution-search").value),mode=el("institution-mode").value;
  const rows=d.institutions.filter(r=>!q||clean(r.label).includes(q)||clean(r.id).includes(q)).map(r=>({...r,value:mode==="dated"?r.dated:mode==="cabinet"?r.cabinet_qualifier:r.records})).sort((a,b)=>a.label.localeCompare(b.label,"el")||a.id.localeCompare(b.id));
  const max=Math.max(1,...rows.map(r=>r.value));
  el("institution-rows").replaceChildren(...rows.map(r=>{
   const tr=node("tr"),th=node("th"),link=node("a",r.label||r.id),bar=node("td"),meter=node("meter");
   th.scope="row";link.href="https://www.wikidata.org/wiki/"+encodeURIComponent(r.id);th.append(link);
   meter.min=0;meter.max=max;meter.value=r.value;meter.setAttribute("aria-label",fmt(r.value));bar.append(meter);
   tr.append(th,node("td",fmt(r.records)),node("td",fmt(r.value)),bar);return tr;
  }));
  el("institution-status").textContent=fmt(rows.length)+" τύποι · "+fmt(rows.reduce((a,r)=>a+r.value,0))+" εγγραφές στο επιλεγμένο μέγεθος.";
 }
 el("institution-search").addEventListener("input",render);
 el("institution-mode").addEventListener("change",render);
 el("institution-reset").addEventListener("click",()=>{el("institution-search").value="";el("institution-mode").value="records";render();});
 render();
})();
