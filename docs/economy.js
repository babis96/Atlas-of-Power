"use strict";
(function(){
 const d=window.ATLAS_ECONOMY,el=id=>document.getElementById(id);
 if(!d||d.country!=="GRC"){el("economy-status").textContent="Δεν υπάρχει πιστοποιημένη οικονομική χρονοσειρά.";return;}
 const fmt=n=>n.toLocaleString("el-GR",{maximumFractionDigits:2});
 function render(){
  const start=Number(el("economy-start").value),end=Number(el("economy-end").value),key=el("economy-indicator").value;
  if(!Number.isInteger(start)||!Number.isInteger(end)||start<1821||end>2022||start>end||!["gdppc","population_thousands"].includes(key)){el("economy-status").textContent="Επίλεξε έγκυρο διάστημα (1821–2022).";el("economy-rows").replaceChildren();return;}
  const rows=d.records.filter(r=>r.year>=start&&r.year<=end&&r[key]!==null),max=Math.max(1,...rows.map(r=>r[key]));
  el("economy-unit").textContent=key==="gdppc"?"Διεθνή δολάρια, τιμές 2011":"Χιλιάδες κατοίκων";
  el("economy-status").textContent=rows.length+" διαθέσιμες παρατηρήσεις · "+(end-start+1-rows.length)+" έτη χωρίς τιμή.";
  const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
  el("economy-rows").replaceChildren(...rows.map(r=>{const tr=node("tr"),th=node("th",String(r.year)),td=node("td"),meter=node("meter");th.scope="row";meter.min=0;meter.max=max;meter.value=r[key];meter.setAttribute("aria-label",fmt(r[key]));td.append(meter);tr.append(th,node("td",fmt(r[key])),td);return tr;}));
 }
 for(const id of ["economy-start","economy-end","economy-indicator"])el(id).addEventListener("change",render);
 el("economy-period").addEventListener("change",()=>{const [a,b]=el("economy-period").value.split("-");el("economy-start").value=a;el("economy-end").value=b;render();});
 render();
})();
