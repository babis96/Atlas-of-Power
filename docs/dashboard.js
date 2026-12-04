"use strict";
(function(){
const DATA={"snapshots":[{"id":47367104245,"date":"2026-12-04T15:41:16.3719069Z","metrics":{"claims_by_type":{"cabinet_membership":4,"child":2,"employer":10,"father":1,"founded_by":6,"owned_by":1,"sibling":1,"spouse":1},"distinct_edges_by_type":{"cabinet_membership":4,"child":2,"employer":10,"father":1,"founded_by":4,"owned_by":1,"sibling":1,"spouse":1},"distinct_edges":24,"political_offices":138,"cabinet_memberships":4,"greek_tracked_qids":4841,"people_rows":18948,"organization_rows":1682,"distinct_identity_keys":20630,"terms":42749,"claims":26,"integrity":"ok","foreign_key_errors":0}},{"id":47369895441,"date":"2026-12-04T16:00:14.4534402Z","metrics":{"connected_entity_ids":106,"collection_checkpoints":{"office_done_v3":600,"relationship_done_v3":400,"ownership_done_v2":268},"claims_by_type":{"cabinet_membership":62,"child":3,"employer":10,"father":5,"founded_by":7,"owned_by":2,"sibling":3,"spouse":4},"distinct_edges_by_type":{"cabinet_membership":50,"child":3,"employer":10,"father":5,"founded_by":5,"owned_by":2,"sibling":3,"spouse":4},"distinct_edges":82,"political_offices":815,"cabinet_memberships":50,"greek_tracked_qids":4841,"people_rows":18954,"organization_rows":1683,"distinct_identity_keys":20637,"terms":42749,"claims":96,"integrity":"ok","foreign_key_errors":0}}],"labels":{"cabinet_membership":"Συμμετοχή σε κυβέρνηση","child":"Τέκνο","employer":"Εργοδότης","father":"Πατέρας","founded_by":"Ιδρυτής","owned_by":"Ιδιοκτησία","sibling":"Αδέλφια","spouse":"Σύζυγος"},"groups":{"cabinet_membership":"institution","child":"family","father":"family","sibling":"family","spouse":"family","employer":"economic","founded_by":"economic","owned_by":"economic"}};
function selectRows(m,group,search,sort,labels,groups){
 const query=search.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
 return Object.entries(m.distinct_edges_by_type).map(([key,edges])=>({key,label:labels[key]||key,edges,claims:m.claims_by_type[key]||0,group:groups[key]||"other"})).filter(r=>(group==="all"||r.group===group)&&(!query||r.label.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().includes(query))).sort((a,b)=>sort==="name"?a.label.localeCompare(b.label,"el"):b[sort]-a[sort]||a.key.localeCompare(b.key));
}
function totals(rows){return rows.reduce((a,r)=>({edges:a.edges+r.edges,claims:a.claims+r.claims}),{edges:0,claims:0});}
function delta(a,b,key){return b[key]-a[key];}

const byId=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString("el-GR");
const fields={distinct_identity_keys:"Διακριτά αναγνωριστικά",greek_tracked_qids:"Ελληνικά QID",people_rows:"Πρόσωπα (γραμμές)",organization_rows:"Οργανισμοί (γραμμές)",political_offices:"Πολιτικά αξιώματα",terms:"Κοινοβουλευτικές θητείες",distinct_edges:"Διακριτές συνδέσεις",claims:"Τεκμήρια σχέσεων",connected_entity_ids:"Συνδεδεμένα αναγνωριστικά"};
function elem(tag,text){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;}
const aggregate=window.ATLAS_AGGREGATE;
if(aggregate&&aggregate.schema===1){
 const opt=elem("option","Τρέχουσα δημοσιευμένη βάση · "+aggregate.database_sha256.slice(0,12));
 opt.value=String(DATA.snapshots.length);
 DATA.snapshots.push({id:null,metrics:aggregate.metrics});
 byId("snapshot").append(opt);byId("snapshot").value=opt.value;
}
function renderOverview(m){
 const rows=selectRows(m,"all","","edges",DATA.labels,DATA.groups);
 const specs=[["institution","Θεσμικές"],["economic","Οικονομικές"],["family","Οικογενειακές"],["other","Λοιπές"]];
 const items=specs.map(([group,label])=>({group,label,...totals(rows.filter(r=>r.group===group))})).filter(r=>r.edges||r.claims);
 byId("relation-overview").replaceChildren(...items.map(r=>{
  const button=elem("button");button.type="button";button.className="relation-tile";
  button.setAttribute("aria-pressed",String(byId("category").value===r.group));
  const title=elem("span",r.label),count=elem("strong",fmt(r.edges)+" ακμές"),meter=elem("meter");
  meter.min=0;meter.max=Math.max(1,m.distinct_edges);meter.value=r.edges;
  meter.setAttribute("aria-label",r.label+": "+fmt(r.edges)+" από "+fmt(m.distinct_edges));
  button.append(title,count,meter,elem("small",fmt(r.claims)+" τεκμήρια"));
  button.addEventListener("click",()=>{byId("category").value=byId("category").value===r.group?"all":r.group;byId("search").value="";render();});
  return button;
 }));
}
function render(){
 const s=DATA.snapshots[Number(byId("snapshot").value)],m=s.metrics;
 renderOverview(m);
 const cards=Object.entries(fields).map(([key,label])=>{const box=elem("div");box.className="stat";box.append(elem("span",label),elem("strong",m[key]===undefined?"—":fmt(m[key])));return box;});
 byId("cards").replaceChildren(...cards);
 byId("target").value=m.distinct_identity_keys;byId("target-label").textContent=fmt(m.distinct_identity_keys)+" / 100.000";
 const rows=selectRows(m,byId("category").value,byId("search").value,byId("order").value,DATA.labels,DATA.groups);
 const body=byId("relationship-rows");
 body.replaceChildren(...rows.map(r=>{const tr=elem("tr");const th=elem("th",r.label);th.scope="row";const td=elem("td");const meter=elem("meter");meter.min=0;meter.max=Math.max(1,m.distinct_edges);meter.value=r.edges;meter.setAttribute("aria-label",r.label+": "+r.edges);td.append(meter);tr.append(th,elem("td",fmt(r.edges)),elem("td",fmt(r.claims)),td);return tr;}));
 const t=totals(rows);byId("results").textContent=rows.length?fmt(rows.length)+" τύποι · "+fmt(t.edges)+" ακμές · "+fmt(t.claims)+" τεκμήρια":"Δεν βρέθηκαν τύποι συνδέσεων.";
 byId("snapshot-link").href=s.id?"https://github.com/babis96/Atlas-of-Power/actions/runs/"+s.id:"https://github.com/babis96/Atlas-of-Power/commits/main/docs/aggregate-data.js";
 byId("snapshot-link").textContent=s.id?"Workflow "+s.id:"Ιστορικό συγκεντρωτικής εξαγωγής";
}
for(const id of ["snapshot","category","order"])byId(id).addEventListener("change",render);
byId("search").addEventListener("input",render);
byId("reset").addEventListener("click",()=>{byId("category").value="all";byId("search").value="";byId("order").value="edges";render();});
render();

})();
