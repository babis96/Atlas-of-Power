"use strict";
(async function(){
 const el=id=>document.getElementById(id);
 const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 try{
  const response=await fetch("wdi-data.json");
  if(!response.ok)throw Error("unavailable");
  const d=await response.json();
  if(d.schema!==1||d.country!=="GRC"||!Array.isArray(d.series))throw Error("schema");
  function render(){
   const a=Number(el("wdi-start").value),b=Number(el("wdi-end").value);
   const s=d.series.find(x=>x.indicator===el("wdi-series").value);
   const body=el("wdi-rows");
   if(!s||!Number.isInteger(a)||!Number.isInteger(b)||a<1960||b>2026||a>b){body.replaceChildren();el("wdi-status").textContent="Επίλεξε έγκυρο διάστημα (1960–2026).";return;}
   const rows=s.observations.filter(r=>r.year>=a&&r.year<=b);
   el("wdi-unit").textContent=s.unit==="current USD"?"Τρέχοντα δολάρια ΗΠΑ (όχι σταθερές τιμές)":"Ποσοστό ΑΕΠ";
   el("wdi-attribution").textContent=s.attribution+" · CC BY 4.0 · Μετατροπή: επιλογή Ελλάδας, ετήσιες τιμές, ταξινόμηση.";
   el("wdi-source").href=s.source;
   const fmt=n=>n.toLocaleString("el-GR",{maximumFractionDigits:2});
   body.replaceChildren(...rows.map(r=>{const tr=node("tr"),th=node("th",String(r.year));th.scope="row";tr.append(th,node("td",fmt(r.value)));return tr;}));
   el("wdi-status").textContent=rows.length+" διαθέσιμες παρατηρήσεις · "+(b-a+1-rows.length)+" έτη χωρίς τιμή.";
  }
  for(const id of ["wdi-series","wdi-start","wdi-end"])el(id).addEventListener("change",render);
  render();
 }catch(error){el("wdi-status").textContent="Δεν είναι διαθέσιμη η πιστοποιημένη χρονοσειρά.";}
})();
