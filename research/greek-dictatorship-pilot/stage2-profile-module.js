function profileIndex(rows){
  const map=new Map();
  const names=new Set(rows.filter(r=>typeof r.person==="string"&&r.person.trim()).map(r=>r.person.trim()));
  const put=(name,r,role)=>{if(typeof name!=="string"||!name.trim())return;name=name.trim();if(!map.has(name))map.set(name,new Map());const scopes=map.get(name),scope=r.source||("record:"+r.id);if(!scopes.has(scope))scopes.set(scope,new Map());const bucket=scopes.get(scope);if(!bucket.has(r.id))bucket.set(r.id,{row:r,roles:[]});const v=bucket.get(r.id);if(!v.roles.includes(role))v.roles.push(role);};
  for(const r of rows){if(r.person)put(r.person,r,"person");if(r.subject&&r.kind==="relation")put(r.subject,r,"subject");if(r.object&&r.kind==="relation"&&names.has(r.object.trim()))put(r.object,r,"object");}
  return map;
}
function profileKind(x){const r=x.row;return r.person&&r.office&&x.roles.includes("person")?"office":r.kind==="relation"?"relation":"document";}
const profileMap=profileIndex(data.rows);
let profileName="",profileScope="",profileTab="all",profileLimit=50;
function profileGroups(name){return [...(profileMap.get(name)||new Map()).entries()].map(([source,items])=>({source,items:[...items.values()]}));}
function profileItems(name){return profileGroups(name).flatMap(g=>g.items);}
function profileDirectory(){
 const query=normalize($("profileQuery").value).trim(),type=$("profileType").value;
 const found=[...profileMap.keys()].filter(n=>(!query||normalize(n).includes(query))&&(!type||profileItems(n).some(x=>profileKind(x)===type))).sort((a,b)=>a.localeCompare(b,"el"));
 $("profileCount").textContent=found.length+" ονομαστικές ομάδες (όχι μοναδικές ταυτότητες)";
 $("profileDirectory").replaceChildren();
 for(const n of found.slice(0,profileLimit)){const b=element("button");b.type="button";b.setAttribute("aria-pressed",String(n===profileName));b.append(element("strong",n),element("span",profileGroups(n).length+" πηγές · "+profileItems(n).length+" αναφορές","meta"));b.onclick=()=>{profileName=n;profileScope="";profileTab="all";profileDirectory();profileDetail();};$("profileDirectory").append(b);}
 $("profileMore").hidden=found.length<=profileLimit;
}
function profileDetail(){
 const host=$("profileDetail");host.replaceChildren();
 if(!profileName){host.append(element("p","Επίλεξε όνομα από τον κατάλογο. Οι ονομαστικές ομάδες μπορεί να περιλαμβάνουν θεσμούς ή μη ταυτοποιημένες αναφορές.","record"));return;}
 const groups=profileGroups(profileName);const block=element("section",undefined,"record");
 block.append(element("h2",profileName,"profile-title"),element("p","Επίλεξε πηγή για να ανοίξεις χωριστό φάκελο. Δεν δημιουργείται ενιαία βιογραφία από συνωνυμίες.","warning"));
 const label=element("label","Φάκελος πηγής"),select=element("select");select.id="profileSource";const blank=element("option","Επιλογή πηγής");blank.value="";select.append(blank);
 for(const g of groups){const opt=element("option",g.source+" ("+g.items.length+")");opt.value=g.source;select.append(opt);}select.value=profileScope;select.onchange=()=>{profileScope=select.value;profileTab="all";profileDetail();};label.append(select);block.append(label);host.append(block);
 if(!profileScope){for(const g of groups){const p=element("article",undefined,"record");p.append(element("h2",g.source),element("p",g.items.length+" καταγραφές · χωριστός φάκελος","meta"));const b=element("button","Άνοιγμα φακέλου");b.onclick=()=>{profileScope=g.source;profileDetail();};p.append(b);host.append(p);}return;}
 const group=groups.find(g=>g.source===profileScope);if(!group)return;
 const items=group.items.slice().sort((a,b)=>(dateKey(a.row)?.sort??99999999)-(dateKey(b.row)?.sort??99999999)||a.row.id.localeCompare(b.row.id));
 const metrics=element("div",undefined,"profile-stat");
 for(const [count,label] of [[items.filter(x=>profileKind(x)==="office").length,"Θέσεις / μεταβολές"],[items.filter(x=>profileKind(x)==="relation").length,"Σχέσεις"],[items.filter(x=>profileKind(x)==="document").length,"Τεκμήρια"]]){const v=element("div");v.append(element("strong",count),element("span",label));metrics.append(v);}block.append(metrics);
 const tabs=element("div",undefined,"profile-tabs");for(const [key,label] of [["all","Χρονολόγιο"],["office","Θεσμικές θέσεις"],["relation","Σχέσεις"],["document","Τεκμήρια"]]){const b=element("button",label);b.dataset.profileTab=key;b.setAttribute("aria-pressed",String(key===profileTab));b.onclick=()=>{profileTab=key;profileDetail();};tabs.append(b);}block.append(tabs);
 const filtered=items.filter(x=>profileTab==="all"||profileKind(x)===profileTab);
 if(!filtered.length)block.append(element("p","Δεν υπάρχουν καταγραφές αυτής της κατηγορίας στην επιλεγμένη πηγή.","meta"));
 for(const x of filtered){const r=x.row,p=element("article",undefined,"profile-entry");const verb=r.event==="appointed"?"Διορισμός":r.event==="resigned"?"Παραίτηση":r.event||"";p.append(element("p",[dateKey(r)?.value||r.date_range||"Χωρίς ακριβή χρονολόγηση",verb,r.grade,r.id].filter(Boolean).join(" · "),"meta"),element("h3",r.office||title(r)));
 if(r.government)p.append(element("p","Κυβέρνηση: "+r.government));if(r.summary||r.evidence||r.description)p.append(element("p",r.summary||r.evidence||r.description));if(r.limit||r.note||r.scope)p.append(element("p",r.limit||r.note||r.scope,"warning"));if(revisionStatus(r))p.append(element("p",revisionStatus(r),"warning"));if(r.identity_status)p.append(element("p",r.identity_status,"meta"));if(/^https:\/\//.test(r.source||"")){const a=element("a","Άνοιγμα πηγής");a.href=r.source;a.target="_blank";a.rel="noopener noreferrer";p.append(a);}const b=element("button","Πλήρης εγγραφή");b.onclick=()=>{stageGo("search",r.id);};const actions=element("div",undefined,"row");actions.append(b);p.append(actions);block.append(p);}
}
$("profileQuery").oninput=$("profileType").onchange=()=>{profileLimit=50;profileDirectory();};
$("profileMore").onclick=()=>{profileLimit+=50;profileDirectory();};
const renderBeforeProfiles=render;
render=function(){const active=view==="profiles";$("profilePanel").hidden=!active;$("legacyControls").hidden=active;$("legacyFilters").hidden=active;if(!active){renderBeforeProfiles();return;}$("reviewPanel").hidden=true;$("networkPanel").hidden=true;$("pager").hidden=true;$("count").textContent="";$("results").replaceChildren();profileDirectory();profileDetail();};
