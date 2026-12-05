(()=>{"use strict";
const root=document.querySelector("#corporate");if(!root)return;
const q=root.querySelector("#corp-search"),kind=root.querySelector("#corp-kind"),nodes=root.querySelector("#corp-nodes"),edges=root.querySelector("#corp-edges"),status=root.querySelector("#corp-status"),selection=root.querySelector("#corp-selected");
const norm=s=>s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
const labels={hasCorporateParentAuthority:"Θεσμική υπαγωγή",hasCorporateSubsidiaryAuthority:"Υπαγόμενος φορέας",hadCorporateParentAuthority:"Παλαιότερη υπαγωγή",hadCorporateSubsidiaryAuthority:"Παλαιότερος υπαγόμενος φορέας",hasEarlierEstablishedForm:"Προγενέστερη μορφή",hasLaterEstablishedForm:"Μεταγενέστερη μορφή",productOfSplit:"Προϊόν διάσπασης",splitInto:"Διάσπαση σε",productOfMerger:"Προϊόν συγχώνευσης",componentΟfΜerger:"Συνιστώσα συγχώνευσης",absordedBy:"Απορροφήθηκε από",absorded:"Απορρόφησε",hasRelatedAuthority:"Σχετιζόμενος φορέας"};
const label=p=>labels[p.split("#").pop()]||p;
const read=async p=>{const r=await fetch(p);if(!r.ok)throw Error(p);return r.json()};
Promise.all([read("ekt-corporate/data.json"),read("ekt-corporate/geography.json")]).then(([d,g])=>{
const geo=new Map();for(const x of g.records){if(!geo.has(x.uri))geo.set(x.uri,[]);geo.get(x.uri).push(x)}
const geoText=u=>(geo.get(u)||[]).map(x=>(x.path.at(-1).endsWith("#country")?"Χώρα: ":"Πόλη: ")+x.value).join(" · ");
const map=new Map(d.records.map(r=>[r.uri,r])),adj=new Map();
const name=u=>map.get(u)?.labels.find(l=>l.lang==="el")?.value||map.get(u)?.labels[0]?.value||u;
for(const e of d.relations){for(const u of new Set([e.subject,e.object])){if(!adj.has(u))adj.set(u,[]);adj.get(u).push(e)}}
for(const p of [...new Set(d.relations.map(e=>e.predicate))].sort()){const o=document.createElement("option");o.value=p;o.textContent=label(p);kind.append(o)}
let chosen=null;
function button(u){const b=document.createElement("button");b.type="button";b.textContent=name(u);b.addEventListener("click",()=>choose(u));return b}
function choose(u){chosen=u;selection.replaceChildren();const a=document.createElement("a");const url=new URL(u);if(["https:","http:"].includes(url.protocol)&&["www.semantics.gr","semantics.gr"].includes(url.hostname)){a.href=url.href;a.textContent=name(u);selection.append(a)}else selection.textContent=name(u);root.querySelector("#corp-geography").textContent=geoText(u)||"Δεν υπάρχει γεωγραφική δήλωση";renderEdges()}
function renderEdges(){edges.replaceChildren();if(!chosen)return;const list=(adj.get(chosen)||[]).filter(e=>!kind.value||e.predicate===kind.value);for(const e of list.slice(0,200)){const tr=document.createElement("tr");for(const v of [button(e.subject),document.createTextNode(label(e.predicate)),button(e.object)]){const td=document.createElement("td");td.append(v);tr.append(td)}edges.append(tr)}root.querySelector("#corp-edge-count").textContent=list.length+" δηλώσεις σχέσεων"+(list.length>200?" (πρώτες 200)":"")}
function search(){const term=norm(q.value.trim());const list=d.records.filter(r=>norm(r.labels.map(x=>x.value).join(" ")+" "+geoText(r.uri)).includes(term));nodes.replaceChildren();for(const r of list.slice(0,40)){const li=document.createElement("li");li.append(button(r.uri));nodes.append(li)}status.textContent=list.length+" / "+d.records.length+" οργανισμοί (έως 40 αποτελέσματα)"}
q.addEventListener("input",search);kind.addEventListener("change",renderEdges);search();
}).catch(()=>status.textContent="Αδυναμία φόρτωσης οργανισμών.");
})();