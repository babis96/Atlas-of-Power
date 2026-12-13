/* Atlas 0.2 read-only search adapters. No identity joins, no eval. */
(function(root){
"use strict";
const fold=v=>String(v??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/ς/g,"σ").trim();
const year=v=>{const m=String(v??"").match(/^(\d{4})(?:$|[-/])/);return m?Number(m[1]):null};
const list=v=>Array.isArray(v)?v: v==null?[]:[v];
const https=v=>{try{const u=new URL(v);return ["http:","https:"].includes(u.protocol)?u.href:null}catch{return null}};
function parse(text,kind){
 if(kind==="economy"||kind==="democracy"){const a=text.indexOf("{"),b=text.lastIndexOf("}");if(a<0||b<a)throw Error("Invalid data assignment");return JSON.parse(text.slice(a,b+1))}
 return JSON.parse(text);
}
function adapt(c,d){
 const out=[],origin="https://github.com/babis96/Atlas-of-Power/blob/"+c.commit+"/"+c.origin_path;
 function add(id,label,detail,source,opts={}){
  out.push({id:c.id+":"+id,collection:c.id,domain:c.domain,label:String(label??""),detail:String(detail??""),source:https(source)||origin,origin,rights:opts.rights||c.rights,status:opts.status||"source_record",year:year(opts.year),end:year(opts.end),attribution:opts.attribution||"",terms:opts.terms||"",keywords:list(opts.keywords).join(" ")});
 }
 switch(c.adapter){
 case "history":{
  const nodes=new Map(d.nodes.map(n=>[n.id,n]));
  for(const [i,x] of d.claims.entries()){
   const s=d.sources[x.source]||{},a=nodes.get(x.subject),b=nodes.get(x.object);
   add(i,(a?.label||x.subject)+" — "+(b?.label||x.object),x.predicate+" · "+(x.start||"άγνωστη αρχή")+(x.end?" – "+x.end:""),s.url,{year:x.start,end:x.end,status:x.status,rights:s.rights,keywords:[x.predicate,x.subject,x.object,x.source],attribution:s.kind});
  }break;
 }
 case "history_nodes":for(const n of d.nodes)add(n.id,n.label,n.kind,null,{status:n.identity_status||"source_record",keywords:[n.id,n.kind],attribution:"Source-local historical identity; see linked claims"});break;
 case "institution_nodes":for(const n of d.nodes)add(n.id,n.label,n.kind||n.dataset,null,{keywords:[n.id,n.dataset],attribution:n.dataset});break;
 case "ekt_relations":{
  const names=new Map(d.records.map(n=>[n.uri,n.labels.map(l=>l.value).join(" / ")]));
  const terms={hasCorporateParentAuthority:"Θεσμική υπαγωγή",hasCorporateSubsidiaryAuthority:"Υπαγόμενος φορέας",hadCorporateParentAuthority:"Παλαιότερη υπαγωγή",hadCorporateSubsidiaryAuthority:"Παλαιότερος υπαγόμενος φορέας",hasEarlierEstablishedForm:"Προγενέστερη μορφή",hasLaterEstablishedForm:"Μεταγενέστερη μορφή",productOfSplit:"Προϊόν διάσπασης",splitInto:"Διάσπαση σε",productOfMerger:"Προϊόν συγχώνευσης",absordedBy:"Απορροφήθηκε από",absorded:"Απορρόφησε",hasRelatedAuthority:"Σχετιζόμενος φορέας"};
  for(const [i,x] of d.relations.entries()){const p=x.predicate.split("#").at(-1);add(i,(names.get(x.subject)||x.subject)+" — "+(names.get(x.object)||x.object),terms[p]||p,x.subject,{attribution:d.attribution,rights:d.license,keywords:[x.subject,x.object,x.predicate,"θεσμική σχέση"],terms:d.license_url});}break;
 }
 case "institutions":{
  const n=new Map(d.nodes.map(x=>[x.id,x.label]));
  for(const x of d.edges)add(x.id,(n.get(x.subject)||x.subject)+" — "+(n.get(x.object)||x.object),x.predicate,x.sources?.[0],{year:x.year,keywords:[x.dataset,x.predicate],attribution:x.dataset});
  break;
 }
 case "ekt":for(const x of d.records)add(x.uri,x.labels.map(l=>l.value).join(" / "),list(x.types).join(" · "),x.uri,{attribution:d.attribution,rights:d.license,keywords:["οργανισμός","θεσμός"]});break;
 case "economy":for(const x of d.records)add(x.year,"Ελλάδα · ΑΕΠ και πληθυσμός "+x.year,"ΑΕΠ/κάτοικο: "+(x.gdppc??"μη διαθέσιμο")+" · Πληθυσμός (χιλ.): "+(x.population_thousands??"μη διαθέσιμο"),null,{year:x.year,attribution:"Maddison Project Database 2023",rights:d.license,keywords:["GDP population οικονομία δημογραφία"]});break;
 case "democracy":for(const x of d.observations)add(x.year,"Ελλάδα · Εκλογική δημοκρατία "+x.year,"v2x_polyarchy: "+(x.value??"μη διαθέσιμο"),d.source,{year:x.year,attribution:d.attribution,rights:d.license,keywords:["V-Dem πολιτεία democracy"]});break;
 case "wdi":for(const s of d.series)for(const x of s.observations){const titles={"NE.GDI.TOTL.CD":"Επενδύσεις","NV.IND.MANF.ZS":"Μεταποίηση","FS.AST.PRVT.GD.ZS":"Ιδιωτική πίστωση"};add(s.indicator+":"+x.year,(titles[s.indicator]||s.indicator)+" · "+x.year,(x.value??"μη διαθέσιμο")+" "+s.unit,s.source,{year:x.year,attribution:s.attribution,keywords:[s.indicator,"World Bank οικονομία"]})}break;
 case "sealit":for(const [i,x] of d.relations.entries())add(i,x.predicate.split("#").at(-1),x.subject+" — "+x.object,d.source,{attribution:d.attribution,rights:d.license,keywords:[x.member,x.graph,"ναυτιλία πλοίο SeaLiT"]});break;
 case "eie":for(const x of d.entries)add(x.url,x.title,"Βιογραφικός κατάλογος ΕΙΕ",x.url,{status:x.review_status,attribution:d.attribution,terms:d.terms,keywords:["βουλευτής βιογραφία"]});break;
 case "geopolitics":for(const x of d.events){const s=d.sources[x.source];if(!s)throw Error("Missing geopolitical source");add(x.id,x.label,x.detail+(x.amount==null?"":" · "+x.amount+" "+x.unit),s.url,{year:x.date,end:x.end,status:x.status,rights:s.rights,attribution:s.institution,keywords:[x.subject,x.actor,x.kind,x.date,s.locator]});}break;
 case "geo_records":for(const x of d.records){const url=d.sources[x.source];if(!https(url))throw Error("Missing registered geopolitical source");add(x.id,x.label,[x.subject,x.predicate,x.object,x.start,x.end,x.source_locator,x.votes==null?"":x.votes+" votes",x.amount==null?"":x.amount+" "+(x.unit??"")].filter(v=>v!=null&&v!=="").join(" · "),url,{year:x.start,end:x.end,status:x.status,rights:c.rights,attribution:x.source_locator??x.source,keywords:[x.subject,x.object,x.predicate,x.code]});}break;
 case "press":for(const x of d.items)add(x.item,list(x.title).join(" / "),list(x.dates).join(", ")+" · "+(x.canvas_count??"άγνωστο")+" σελίδες ευρετηρίου",x.source_url,{year:list(x.dates)[0],rights:list(x.rights).join("; ")||c.rights,status:x.status,attribution:"Μέδουσα / SearchCulture",keywords:["εφημερίδα τύπος",x.item]});break;
 default:throw Error("Unknown adapter "+c.adapter);
 }
 return out;
}
function searchPage(rows,query,options={}){
 const q=fold(query),terms=q.split(/\s+/).filter(Boolean);
 if(q.length<2)return {total:0,results:[]};
 const from=options.from==null||options.from===""?null:Number(options.from),to=options.to==null||options.to===""?null:Number(options.to);
 if([from,to].some(v=>v!==null&&(!Number.isInteger(v)||v<1||v>9999))||(from!==null&&to!==null&&from>to))throw Error("Invalid year range");
 const limit=Math.min(100,Math.max(1,Number(options.limit)||30));
 const offset=options.offset??0;
 if(!Number.isSafeInteger(offset)||offset<0)throw Error("Invalid offset");
 const matches=rows.filter(x=>{
  if(options.collection&&x.collection!==options.collection)return false;
  if(options.status&&x.status!==options.status)return false;
  if(from!==null||to!==null){if(x.year===null)return false;if(from!==null&&(x.end??x.year)<from)return false;if(to!==null&&x.year>to)return false}
  const hay=fold([x.label,x.detail,x.keywords,x.status,x.attribution,x.year].join(" "));
  return terms.every(t=>hay.includes(t));
 });
 return {total:matches.length,results:matches.slice(offset,offset+limit)};
}
function search(rows,query,options={}){return searchPage(rows,query,options).results;}
const api={fold,parse,adapt,search,searchPage};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.Atlas02=api;
})(globalThis);
