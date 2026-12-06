'use strict';
const fs=require('node:fs');
function prepare(c,g,limit=200){
  if(c.expected!==858||c.entries.length!==858||new Set(c.entries.map(e=>e.url)).size!==858)throw Error("catalogue integrity");
  if(!g.nodes.some(n=>n.id==="parliament_gr"))throw Error("missing parliament");
  const source="eie_catalogue_membership_1946_1958";
  const norm=s=>s.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/[\s-]+/g," ").trim().split(" ").sort().join(" ");
  const identifier=e=>{const m=e.url.match(/^https:\/\/greek-parliament-members\.anavathmis\.eu\/([^/?#]+)\/$/);if(!m)throw Error("invalid biography URL");return "eie_catalogue:"+encodeURIComponent(decodeURIComponent(m[1]))};
  const labels=new Set(g.nodes.filter(n=>n.kind==="person").map(n=>norm(n.label)));
  const ids=new Set(g.nodes.map(n=>n.id));
  const pending=c.entries.filter(e=>!e.graph_source_key&&!ids.has(identifier(e))).slice(0,limit);
  const proposed=[],deferred=[];
  for(const e of pending){
    const id=identifier(e);
    if(labels.has(norm(e.title))){deferred.push({title:e.title,url:e.url,reason:"same normalized name already present; do not merge"});continue}
    proposed.push({catalogue_url:e.url,node:{id,label:e.title,kind:"person",identity_status:"source_local"},claim:{subject:id,object:"parliament_gr",predicate:"listed_member",start:null,end:null,source,status:"documented",note:"Καταχωρισμένος στο σύνολο του ΕΙΕ για πρόσωπα που απέκτησαν βουλευτική ιδιότητα σε κάποιο σημείο της περιόδου 31/3/1946–2/4/1958. Δεν τεκμηριώνεται συγκεκριμένη ημερομηνία εκλογής ή συνεχής θητεία.",source_locator:"Κατάλογος 858 βιογραφικών: "+e.url+" · Μεθοδολογία, ενότητα «Μεθοδολογία» και «Λήμματα»."}});
    ids.add(id);labels.add(norm(e.title));
  }
  return {schema:1,scope:"staged roster membership only; no biography review promotion",source_key:source,source:{url:c.source,kind:"EIE parliamentary biographical catalogue and methodology",title:"Βιογραφικό Λεξικό Ελλήνων Βουλευτών — κατάλογος και μεθοδολογία",attribution:c.attribution,rights:c.reuse,terms:c.terms,methodology_url:"https://greek-parliament-members.anavathmis.eu/το-εργο/",accessed:"2026-12-06"},selected:pending.length,proposed,deferred};
}
module.exports={prepare};
if(require.main===module){const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));const result=prepare(read('docs/eie-catalogue.json'),read('docs/military-political-1941-1974.json'));console.log(JSON.stringify(result,null,2));}
