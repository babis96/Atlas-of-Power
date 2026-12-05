(()=>{"use strict";
const root=document.querySelector("#banking");if(!root)return;
const q=root.querySelector("#banking-search"),kind=root.querySelector("#banking-kind"),body=root.querySelector("#banking-rows"),status=root.querySelector("#banking-status");
const labels={merged_into:"Συγχώνευση σε",succeeded_by:"Διαδοχή από",founding_agreement_party_for:"Συμμετοχή στην ιδρυτική συμφωνία",absorbed_by:"Απορρόφηση από",supported_special_programmes_of:"Υποστήριξη προγραμμάτων",managed_loans_granted_by:"Διαχείριση δανείων",collected_payments_on_loans_granted_by:"Είσπραξη αποπληρωμών δανείων"};
const normalize=s=>s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
fetch("banking-development-history.json").then(r=>{if(!r.ok)throw Error("HTTP "+r.status);return r.json()}).then(d=>{
const names=new Map(d.records.map(x=>[x.id,x.name]));
for(const p of [...new Set(d.relations.map(x=>x.predicate))].sort()){const o=document.createElement("option");o.value=p;o.textContent=labels[p]||p;kind.append(o)}
function render(){const term=normalize(q.value.trim());const rows=d.relations.filter(x=>(!kind.value||kind.value===x.predicate)&&normalize([names.get(x.subject),names.get(x.object),labels[x.predicate]||x.predicate,x.year??""].join(" ")).includes(term));body.replaceChildren();for(const x of rows){const tr=document.createElement("tr");for(const v of [names.get(x.subject),labels[x.predicate]||x.predicate,names.get(x.object),x.year??"Άγνωστο"]){const td=document.createElement("td");td.textContent=v;tr.append(td)}const td=document.createElement("td"),a=document.createElement("a");const u=new URL(x.source);if(u.protocol==="https:"){a.href=u.href;a.textContent="Αρχείο";td.append(a)}tr.append(td);body.append(tr)}status.textContent=rows.length+" / "+d.relations.length+" σχέσεις · "+d.records.length+" οργανισμοί συλλογής"}
q.addEventListener("input",render);kind.addEventListener("change",render);render();
}).catch(()=>{status.textContent="Αδυναμία φόρτωσης ιστορικών δεδομένων."});
})();
