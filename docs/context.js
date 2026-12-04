"use strict";
(function(){
 const d=window.ATLAS_CONTEXT,el=id=>document.getElementById(id);
 if(!d||d.country!=="GRC"){el("context-status").textContent="Δεν υπάρχει πιστοποιημένη χρονοσειρά.";return;}
 const fmt=n=>n.toLocaleString("el-GR",{minimumFractionDigits:3,maximumFractionDigits:3});
 function render(){
  const start=Number(el("context-start").value),end=Number(el("context-end").value);
  if(!Number.isInteger(start)||!Number.isInteger(end)||start<1821||end>2025||start>end){el("context-status").textContent="Επίλεξε έγκυρο διάστημα (1821–2025).";el("context-rows").replaceChildren();return;}
  const rows=d.observations.filter(r=>r.year>=start&&r.year<=end);
  el("context-status").textContent=rows.length+" διαθέσιμες παρατηρήσεις · "+(end-start+1-rows.length)+" έτη χωρίς τιμή.";
  const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
  el("context-rows").replaceChildren(...rows.map(r=>{const tr=node("tr"),th=node("th",String(r.year)),td=node("td"),meter=node("meter");th.scope="row";meter.min=0;meter.max=1;meter.value=r.value;meter.setAttribute("aria-label",fmt(r.value));td.append(meter);tr.append(th,node("td",fmt(r.value)),td);return tr;}));
 }
 for(const id of ["context-start","context-end"])el(id).addEventListener("change",render);
 el("context-period").addEventListener("change",()=>{const [a,b]=el("context-period").value.split("-");el("context-start").value=a;el("context-end").value=b;render();});
 render();
})();
