"use strict";
(function(){
 const d=window.ATLAS_AGGREGATE,el=id=>document.getElementById(id);
 if(!d||d.schema!==1){el("quality-status").textContent="Δεν υπάρχει διαθέσιμη εξαγωγή.";return;}
 const m=d.metrics,g=d.history.greek_offices,u=d.history.congress_terms;
 const fmt=n=>n.toLocaleString("el-GR");
 const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
 const rows=[];
 if(g)rows.push(["Ελληνικά αξιώματα με ημερομηνία",g.total-g.unknown,g.total]);
 if(u)rows.push(["Θητείες ΗΠΑ με ημερομηνία",u.total-u.unknown,u.total]);
 rows.push(["Διακριτές ακμές / τεκμήρια",m.distinct_edges,m.claims]);
 el("quality-rows").replaceChildren(...rows.map(([label,part,total])=>{const tr=node("tr"),th=node("th",label),bar=node("td"),meter=node("meter");th.scope="row";meter.min=0;meter.max=Math.max(1,total);meter.value=part;meter.setAttribute("aria-label",fmt(part)+" / "+fmt(total));bar.append(meter,node("span",total?" "+(100*part/total).toLocaleString("el-GR",{maximumFractionDigits:1})+"%":" —"));tr.append(th,node("td",fmt(part)),node("td",fmt(total)),bar);return tr;}));
 const cards=[["Ακεραιότητα SQLite",m.integrity==="ok"?"OK":"Σφάλμα"],["Σφάλματα ξένων κλειδιών",fmt(m.foreign_key_errors)],["Συνδεδεμένα αναγνωριστικά",fmt(m.connected_entity_ids)]];
 el("quality-cards").replaceChildren(...cards.map(([label,value])=>{const box=node("div");box.className="stat";box.append(node("span",label),node("strong",value));return box;}));
 el("quality-status").textContent="Προέλευση SHA-256: "+d.database_sha256.slice(0,16)+"…";
})();
