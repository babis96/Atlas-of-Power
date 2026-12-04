"use strict";
(async function(){
 const el=id=>document.getElementById(id);
 const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 try{
  const response=await fetch("constitutional-data.json");if(!response.ok)throw Error("unavailable");
  const d=await response.json();if(d.schema!==1||!Array.isArray(d.records)||!d.sources)throw Error("schema");
  function render(){
   const p=el("constitution-period").value,k=el("constitution-kind").value;
   const [a,b]=p==="all"?[1821,2026]:p.split("-").map(Number);
   const rows=d.records.filter(r=>r.year>=a&&r.year<=b&&(k==="all"||k===r.kind));
   el("constitution-rows").replaceChildren(...rows.map(r=>{
    const tr=node("tr"),th=node("th",String(r.year)),td=node("td"),link=node("a","Βουλή");
    th.scope="row";const url=d.sources[r.source];
    if(typeof url==="string"&&url.startsWith("https://www.hellenicparliament.gr/")){link.href=url;td.append(link);}
    tr.append(th,node("td",r.label),td);return tr;
   }));
   el("constitution-status").textContent=rows.length+" τεκμήρια από "+d.records.length+" του επιλεγμένου ευρετηρίου.";
  }
  for(const id of ["constitution-period","constitution-kind"])el(id).addEventListener("change",render);
  render();
 }catch(error){el("constitution-status").textContent="Το ευρετήριο δεν είναι διαθέσιμο.";}
})();
