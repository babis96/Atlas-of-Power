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
 case "dpi_country_year_raw":{
  if(d.schema!==1||d.kind!=="dpi_country_year_raw"||d.country!=="Greece"||d.license!=="CC BY 4.0"||!Array.isArray(d.rows)||d.rows.length!==c.count||!Array.isArray(d.fields)||new Set(d.fields).size!==d.fields.length||!(/^[a-f0-9]{64}$/).test(d.source_sha256))throw Error("Invalid DPI schema");
  const seen=new Set();
  for(const x of d.rows){
   if(!Number.isInteger(x.year)||x.year<1975||x.year>2023||seen.has(x.year)||x.raw?.countryname?.toLowerCase()!=="greece"||x.raw?.year!==String(x.year)+"-01-01"||Object.keys(x.raw).length!==d.fields.length||d.fields.some(k=>typeof x.raw[k]!=="string"))throw Error("Invalid DPI row");
   seen.add(x.year);
   const detail=d.fields.filter(k=>!["countryname","year"].includes(k)).map(k=>k+": "+(x.raw[k]||"κενό")).join(" · ");
   add(x.year,"Ελλάδα — DPI πολιτικοί θεσμοί "+x.year,"Αρχικοί κωδικοί πηγής (όχι ερμηνευμένες τιμές) · "+detail,d.source,{year:x.year,attribution:d.attribution,rights:d.license,terms:d.terms,status:"source_local_country_year",keywords:["DPI","political institutions","κυβέρνηση","εκλογές","πολιτικοί θεσμοί","κόμματα",...d.fields]});
  }
 }break;
 case "parlgov_source_local":{
  const type=d.kind?.replace("parlgov_",""),keys={party:["party_id"],election:["election_id","party_id"],cabinet:["cabinet_id","party_id"]}[type];
  if(d.schema!==1||!keys||d.country!=="GRC"||d.license!=="CC0-1.0"||d.doi!=="10.7910/DVN/2VZ5ZC"||!Array.isArray(d.items)||d.items.length!==c.count||!Array.isArray(d.fields)||new Set(d.fields).size!==d.fields.length)throw Error("Invalid ParlGov schema");
  const seen=new Set();
  for(const x of d.items){
   const r=x.raw;
   if(!r||r.country_name_short!=="GRC"||r.country_id!==41||keys.some(k=>!Number.isInteger(r[k]))||x.id!==keys.map(k=>r[k]).join(":")||seen.has(x.id)||Object.keys(r).length!==d.fields.length||d.fields.some(k=>!Object.prototype.hasOwnProperty.call(r,k)))throw Error("Invalid ParlGov record");
   seen.add(x.id);
   const name=r.party_name_short+" — "+(r.party_name||r.party_name_english||"");
   let label,detail,date=null;
   if(type==="party"){label="ParlGov · Κόμμα · "+name;detail="Κομματική οικογένεια πηγής: "+(r.family_name??"μη διαθέσιμη")+" · party_id "+r.party_id;}
   else if(type==="election"){if(!["parliament","ep"].includes(r.election_type))throw Error("Invalid election type");date=r.election_date;label="ParlGov · "+(r.election_type==="ep"?"Ευρωεκλογές":"Βουλευτικές εκλογές")+" · "+date+" · "+name;detail="Ποσοστό: "+(r.vote_share??"μη διαθέσιμο")+" · Έδρες: "+(r.seats??"μη διαθέσιμες")+" · election_id "+r.election_id;}
   else{if(![0,1].includes(r.cabinet_party)||![0,1].includes(r.prime_minister)||(r.prime_minister&&!r.cabinet_party))throw Error("Invalid cabinet flags");date=r.start_date;label="ParlGov · "+r.cabinet_name+" · "+name;detail=(r.cabinet_party===1?"Κυβερνητική συμμετοχή":"Μη κυβερνητική εγγραφή κόμματος")+" · "+date+" · cabinet_id "+r.cabinet_id;}
   if(type!=="party"&&(!/^\d{4}-\d{2}-\d{2}$/.test(date)))throw Error("Invalid ParlGov date");
   add(x.id,label,detail,d.source,{year:date,attribution:d.attribution,rights:d.license,terms:d.terms,status:"source_local_"+type,keywords:[name,r.party_name_english,r.party_name_ascii,"ParlGov","Ελλάδα","κόμματα","εκλογές","κυβέρνηση"]});
  }
 }break;
 case "blue_db_local_election":{
 if(d.schema!==1||d.kind!=="blue_db_local_election"||d.version!=="v2026.2"||d.license!=="CC BY 4.0"||!Array.isArray(d.events))throw Error("Invalid BLUE_DB schema");
 const seen=new Set(),events=new Set();
 for(const e of d.events){
  if(!/^(EU_)?20\d{2}_\d{2}$/.test(e.event)||events.has(e.event)||!Array.isArray(e.fields)||e.fields.slice(0,6).join(",")!=="gisco_id,name,registered,turnout,invalid,blank"||new Set(e.fields).size!==e.fields.length||!Array.isArray(e.rows)||!/^[a-f0-9]{64}$/.test(e.sha256))throw Error("Invalid BLUE_DB event");
  events.add(e.event);
  for(const r of e.rows){
   if(!Array.isArray(r)||r.length!==e.fields.length||typeof r[0]!=="string"||!r[0].startsWith("EL_")||typeof r[1]!=="string"||!r[1]||r.slice(2).some(v=>typeof v!=="string"||!/^\d+$/.test(v)||!Number.isSafeInteger(Number(v)))||Number(r[3])!==r.slice(4).reduce((s,v)=>s+Number(v),0))throw Error("Invalid BLUE_DB row");
   const id=e.event+":"+r[0];if(seen.has(id))throw Error("Duplicate BLUE_DB row");seen.add(id);
   const date=e.event.replace(/^EU_/,"").replace("_","-");
   add(id,"BLUE_DB · "+(e.event.startsWith("EU_")?"Ευρωεκλογές":"Βουλευτικές εκλογές")+" · "+date+" · "+r[1],e.fields.slice(2).map((k,i)=>k+": "+r[i+2]).join(" · "),d.source,{year:date.slice(0,4),attribution:d.attribution,rights:d.license,terms:d.terms,status:"source_local_geographic_election",keywords:["BLUE_DB","Ελλάδα",r[0],r[1],...e.fields.slice(6)]});
  }
 }
 if(seen.size!==c.count)throw Error("BLUE_DB count mismatch");
}break;
 case "partyfacts_parlgov_source_links":{
 if(d.schema!==1||d.kind!=="partyfacts_parlgov_source_links"||d.country!=="GRC"||d.license!=="CC0-1.0"||!Array.isArray(d.items)||d.items.length!==c.count)throw Error("Invalid Party Facts schema");
 const seen=new Set(),pids=new Set();
 for(const r of d.items){
  if([r.parlgov_party_id,r.partyfacts_id,r.external_id].some(v=>typeof v!=="string"||!/^\d+$/.test(v))||r.id!==[r.parlgov_party_id,r.partyfacts_id,r.external_id].join(":")||seen.has(r.id)||pids.has(r.parlgov_party_id)||!r.linked_as_reported)throw Error("Invalid Party Facts link");
  seen.add(r.id);pids.add(r.parlgov_party_id);
  add(r.id,"Party Facts ↔ ParlGov · "+(r.parlgov_name_short||r.parlgov_name||r.parlgov_party_id),"Αντιστοίχιση της πηγής: ParlGov "+r.parlgov_party_id+" ↔ Party Facts "+r.partyfacts_id+" · external_id "+r.external_id,d.source,{attribution:d.attribution,rights:d.license,terms:d.terms,status:"provider_attested_source_id_link",keywords:["Party Facts","ParlGov","Ελλάδα",r.parlgov_name,r.partyfacts_name,r.partyfacts_name_short]});
 }
}break;
 case "democracy":for(const x of d.observations)add(x.year,"Ελλάδα · Εκλογική δημοκρατία "+x.year,"v2x_polyarchy: "+(x.value??"μη διαθέσιμο"),d.source,{year:x.year,attribution:d.attribution,rights:d.license,keywords:["V-Dem πολιτεία democracy"]});break;
 case "wdi":for(const s of d.series)for(const x of s.observations){const titles={"NE.GDI.TOTL.CD":"Επενδύσεις","NV.IND.MANF.ZS":"Μεταποίηση","FS.AST.PRVT.GD.ZS":"Ιδιωτική πίστωση"};add(s.indicator+":"+x.year,(titles[s.indicator]||s.indicator)+" · "+x.year,(x.value??"μη διαθέσιμο")+" "+s.unit,s.source,{year:x.year,attribution:s.attribution,keywords:[s.indicator,"World Bank οικονομία"]})}break;
 case "sealit":for(const [i,x] of d.relations.entries())add(i,x.predicate.split("#").at(-1),x.subject+" — "+x.object,d.source,{attribution:d.attribution,rights:d.license,keywords:[x.member,x.graph,"ναυτιλία πλοίο SeaLiT"]});break;
 case "eie":for(const x of d.entries)add(x.url,x.title,"Βιογραφικός κατάλογος ΕΙΕ",x.url,{status:x.review_status,attribution:d.attribution,terms:d.terms,keywords:["βουλευτής βιογραφία"]});break;
 case "press_neologos_alternate_catalogue":{
  const base="https://www.openarchives.gr/aggregator-openarchives/edm/uoi/000030-123456789_";
  if(d.schema!==1||d.kind!=="neologos_alternate_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count)throw Error("Invalid Neologos catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^\d+$/.test(x.id)||seen.has(x.id)||x.url!==base+x.id||x.family!=="Νεολόγου Εβδομαδιαία Επιθεώρησις"||!Number.isInteger(x.volume)||x.volume<1||!Number.isInteger(x.issue)||x.issue<1||x.year!==null||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||! /^[a-f0-9]{64}$/.test(x.html_sha256))throw Error("Invalid Neologos item");
   seen.add(x.id);
   add(x.id,x.family+" — τόμος "+x.volume+" — αρ. "+x.issue,"Καταλογογραφική εγγραφή · άγνωστη χρονολογία · Πλήρες φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",x.url,{year:null,rights:c.rights,terms:x.url,attribution:"Πανεπιστήμιο Ιωαννίνων / OpenArchives",status:"provider_catalogue_attestation",keywords:["Νεολόγος εφημερίδα περιοδικό τύπος",x.id]});
  }
 }break;
 case "press_olympias_periodical_catalogue":{
  const base="https://olympias.lib.uoi.gr/jspui/handle/123456789/";
  if(d.schema!==1||d.kind!=="olympias_periodical_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid Olympias periodical catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^\d+$/.test(x.id)||seen.has(x.id)||x.catalogue!==base+x.id||!["Les Balkans","Εθνικός κήρυξ"].includes(x.family)||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||!x.item_rights)throw Error("Invalid Olympias periodical item");
   if(x.collection!==base+(x.family==="Les Balkans"?"37724":"27699")|| (x.year_as_catalogued!==null&&(!Number.isInteger(x.year_as_catalogued)||x.year_as_catalogued<1800||x.year_as_catalogued>1940))||(x.volume_as_catalogued!==null&&(!Number.isInteger(x.volume_as_catalogued)||x.volume_as_catalogued<1))||(x.issue_as_catalogued!==null&&!/^(?:\d+(?:\s*[-–]\s*\d+)?|[IVX]+(?:\s+triemestre)?)$/.test(x.issue_as_catalogued)))throw Error("Invalid bibliographic fields");
   const e=x.acquisition;
   if(e!==null&&(!Number.isInteger(e.pdf_pages)||e.pdf_pages<1||!Number.isInteger(e.bytes)||e.bytes<1||! /^[a-f0-9]{64}$/.test(e.sha256)||!e.source.startsWith("https://olympias.lib.uoi.gr/jspui/bitstream/123456789/"+x.id+"/")))throw Error("Invalid acquisition evidence");
   seen.add(x.id);
   add(x.id,x.family+(x.volume_as_catalogued===null?"":" — τόμος "+x.volume_as_catalogued)+(x.issue_as_catalogued===null?"":" — αρ. "+x.issue_as_catalogued),"Καταλογογραφική εγγραφή · "+(x.year_as_catalogued??"άγνωστη χρονολογία")+(e?" · "+e.pdf_pages+" σελίδες PDF (ανάκτηση επιβεβαιωμένη)":" · PDF μη ελεγμένο")+" · Πλήρες φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",x.catalogue,{year:x.year_as_catalogued,rights:c.rights+" · "+x.item_rights,terms:e?.rights_links?.[0]||x.catalogue,attribution:"Πανεπιστήμιο Ιωαννίνων / Ολυμπιάς",status:"olympias_catalogue_attestation",keywords:["εφημερίδα περιοδικό τύπος",x.id,x.collection]});
  }
 }break;
 case "press_olympias_catalogue":{
  const base="https://olympias.lib.uoi.gr/jspui/handle/123456789/";
  if(d.schema!==1||d.kind!=="olympias_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid Olympias catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^\d+$/.test(x.id)||seen.has(x.id)||x.catalogue!==base+x.id||!["Ραμπαγάς","Νέαι Χώραι"].includes(x.family)||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||!Number.isInteger(x.issue_as_catalogued)||x.issue_as_catalogued<1||(x.year_as_catalogued!==null&&(!Number.isInteger(x.year_as_catalogued)||x.year_as_catalogued<1800||x.year_as_catalogued>1930))||!x.item_rights)throw Error("Invalid Olympias item");
   const e=x.acquisition;
   if(e!==null&&(!Number.isInteger(e.pdf_pages)||e.pdf_pages<1||!Number.isInteger(e.bytes)||e.bytes<1||! /^[a-f0-9]{64}$/.test(e.sha256)||!e.source.startsWith("https://olympias.lib.uoi.gr/jspui/bitstream/123456789/"+x.id+"/")))throw Error("Invalid Olympias evidence");
   seen.add(x.id);
   add(x.id,x.family+" — αρ. "+x.issue_as_catalogued,"Καταλογογραφική εγγραφή · "+(x.year_as_catalogued??"άγνωστη χρονολογία")+(e?" · "+e.pdf_pages+" σελίδες PDF (ανάκτηση επιβεβαιωμένη)":" · PDF μη ελεγμένο")+" · Πλήρες φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",x.catalogue,{year:x.year_as_catalogued,rights:c.rights+" · "+x.item_rights,terms:e?.rights_links?.[0]||x.catalogue,attribution:"Πανεπιστήμιο Ιωαννίνων / Ολυμπιάς",status:"olympias_catalogue_attestation",keywords:["εφημερίδα τύπος",x.id,x.collection]});
  }
 }break;
 case "press_europeana_greek_issues":{
  if(d.schema!==1||d.kind!=="europeana_greek_issue_catalogue"||d.metadata_license!=="CC0-1.0"||d.whole_issue_count!==null||!Array.isArray(d.items)||d.items.length!==c.count)throw Error("Invalid Europeana issue catalogue");
  const seen=new Set(),pages=new Set();
  for(const x of d.items){
   if(!/^BibliographicResource_\d+$/.test(x.id)||seen.has(x.id)||x.url!=="https://www.europeana.eu/item/9200300/"+x.id||!/^\d{4}-\d{2}-\d{2}$/.test(x.date_as_catalogued)||!x.title_el||!x.title_as_catalogued||x.whole_issue_verified!==false||x.fulltext_stored!==false||x.identity_status!=="source_local_not_canonical"||!Array.isArray(x.pages)||x.pages.length!==x.page_records||x.page_records<1)throw Error("Invalid Europeana issue");
   seen.add(x.id);let n=0;
   for(const p of x.pages){
    if(!p.id.startsWith(x.url+"/")||pages.has(p.id)||!Number.isInteger(p.ocr_characters)||p.ocr_characters<0||!(p.ocr_sha256===null||/^[a-f0-9]{64}$/.test(p.ocr_sha256))||(p.mean_ocr!==null&&(!(typeof p.mean_ocr==="number")||p.mean_ocr<0||p.mean_ocr>1)))throw Error("Invalid Europeana page evidence");
    pages.add(p.id);if(p.ocr_sha256!==null)n++;
   }
   if(n!==x.nonempty_ocr)throw Error("OCR count mismatch");
   add(x.id,x.title_el+" — "+x.date_as_catalogued,"Καταλογογραφική εγγραφή · "+x.page_records+" εγγραφές σελίδων · "+n+" μη κενά OCR στην πηγή · Κείμενο μη αποθηκευμένο · Πλήρες φύλλο μη πιστοποιημένο",x.url,{year:x.date_as_catalogued,rights:c.rights,terms:d.terms,attribution:"Europeana / Österreichische Nationalbibliothek / BigLAM",status:"europeana_issue_catalogue_attestation",keywords:[x.title_as_catalogued,"εφημερίδα περιοδικό τύπος",x.id]});
  }
 }break;
 case "press_onb_greek_supplement":{
  if(d.schema!==1||d.kind!=="onb_greek_supplement_catalogue"||d.metadata_license!=="CC0-1.0"||d.whole_issue_count!==null||!Array.isArray(d.items)||d.items.length!==c.count)throw Error("Invalid ONB catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(!/^[a-z]{3}\d{4}(?:\d{4}|bl\d{2})$/.test(x.id)||seen.has(x.id)||x.url!=="https://api.onb.ac.at/iiif/presentation/v3/manifest/ANNO_"+x.id||!["index","issue_catalogue"].includes(x.kind)||!Number.isInteger(x.page_count)||x.page_count<1||typeof x.provider_ocr_flag!=="boolean"||x.fulltext_stored!==false||x.whole_issue_verified!==false||x.identity_status!=="source_local_not_canonical")throw Error("Invalid ONB item");
   seen.add(x.id);const kind=x.kind==="index"?"Ευρετήριο":"Καταλογογραφική εγγραφή τεύχους";
   add(x.id,x.title_el+" — "+x.date_as_catalogued,kind+" · "+x.page_count+" καταλογογραφημένες σελίδες · "+(x.provider_ocr_flag?"OCR δηλωμένο από τον πάροχο":"OCR μη δηλωμένο")+" · Κείμενο μη αποθηκευμένο",x.url,{year:x.date_as_catalogued,rights:c.rights,terms:d.terms,attribution:"ÖNB Labs / Österreichische Nationalbibliothek",status:"onb_supplement_catalogue_attestation",keywords:[x.title_as_catalogued,x.id,kind]});
  }
 }break;
 case "press_legacy_catalogue":{
  if(d.schema!==1||d.kind!=="legacy_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid legacy catalogue");
  const seen=new Set();
  for(const x of d.items){
   const key=x.dataset+"/"+x.provider_identifier;
   if(!/^[-A-Za-z0-9_]+\/[-A-Za-z0-9_.]+$/.test(key)||seen.has(key)||x.source_url!=="https://www.searchculture.gr/aggregator/edm/"+key||x.metadata_license!=="CC0-1.0"||x.whole_issue_verified!==false||x.fulltext_stored!==false)throw Error("Invalid legacy identity");
   seen.add(key);
   const date=x.date_as_catalogued,exact=typeof date==="string"&&/^\d{4}(?:-\d{2}(?:-\d{2})?)?$/.test(date)?date:null;
   add(key,x.title,"Καταλογογραφική μαρτυρία · "+x.kind_as_catalogued+" · "+(date||"άγνωστη χρονολογία")+" · Μη πιστοποιημένο φύλλο · OCR μη διαθέσιμο",x.source_url,{year:exact,rights:c.rights+" · "+x.item_rights,terms:d.terms,attribution:x.dataset+" / ΕΚΤ / SearchCulture.gr",status:"legacy_catalogue_attestation",keywords:[x.coverage_place_as_catalogued,x.extent_as_catalogued,x.id]});
  }
 }break;
 case "press_ekt_compact":{
  const labels={periodical:"Περιοδικό",clipping:"Απόκομμα",newspaper_part:"Τμήμα εφημερίδας",newspaper_candidate:"Υποψήφιο τεκμήριο εφημερίδας",official_publication_review:"Επίσημη έκδοση προς εξέταση"};
  if(d.schema!==1||d.kind!=="ekt_press_catalogue"||!Object.hasOwn(labels,d.category)||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid EKT catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(x.category!==d.category||x.metadata_license!=="CC0-1.0"||x.whole_issue_verified!==false||x.oai_id!=="oai:searchculture.gr:/"+x.provider_key||!/^[-A-Za-z0-9_]+\/(?:[-A-Za-z0-9_.]|%3[Aa])+$/.test(x.provider_key)||!x.provider_key.startsWith(x.dataset+"/")||seen.has(x.provider_key))throw Error("Invalid EKT identity");
   seen.add(x.provider_key);
   const dates=list(x.dates),exact=dates.length===1&&/^\d{4}(?:-\d{2}(?:-\d{2})?)?$/.test(dates[0])?dates[0]:null;
   const overlap=list(x.legacy_exact_overlaps);
   add(x.provider_key,list(x.titles).join(" / "),labels[d.category]+" · Χρονολογία καταλόγου: "+(dates.join(", ")||"άγνωστη")+" · Μη πιστοποιημένο φύλλο · OCR μη διαθέσιμο"+(overlap.length?" · Επικάλυψη προηγούμενου καταλόγου: "+overlap.join(", "):""),"https://www.searchculture.gr/aggregator/edm/"+x.provider_key,{year:exact,rights:c.rights+" · "+list(x.item_rights).join("; "),terms:d.terms,attribution:x.dataset+" / ΕΚΤ / SearchCulture.gr",status:"ekt_"+d.category,keywords:[labels[d.category],x.oai_id,...list(x.types),...list(x.source_links),...overlap]});
  }
 }break;
 case "press_candidate_compact":{
  if(d.schema!==1||d.kind!=="newspaper_catalogue_candidate"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid press candidates");
  const seen=new Set();
  for(const x of d.items){
   if(!/^000114-3_\d+manifest$/.test(x.id)||seen.has(x.id)||x.oai_id!=="oai:searchculture.gr:/medusa/"+x.id||x.source_url!=="https://www.searchculture.gr/aggregator/edm/medusa/"+x.id||x.metadata_license!=="CC0-1.0"||x.whole_issue_verified!==false||x.fulltext_stored!==false)throw Error("Invalid candidate identity");
   seen.add(x.id);
   add(x.id,list(x.title).join(" / "),"Υποψήφιο τεκμήριο καταλόγου · "+list(x.dates).join(", ")+" · Πλήθος σελίδων και φύλλων άγνωστο · OCR μη διαθέσιμο",x.source_url,{year:list(x.dates)[0],rights:c.rights+" · "+list(x.item_rights).join("; "),terms:d.terms,attribution:"Δημόσια Κεντρική Βιβλιοθήκη Βέροιας / Μέδουσα / SearchCulture.gr",status:"newspaper_catalogue_candidate",keywords:["εφημερίδα τύπος",x.oai_id,...list(x.types)]});
  }
 }break;
 case "press_page_compact":{
  const host=(u,h)=>{try{const p=new URL(u);return p.protocol==="https:"&&p.host===h&&!p.username&&!p.password}catch{return false}};
  if(d.schema!==1||d.kind!=="declared_page_resource"||d.metadata_rights!=="CC0-1.0"||d.whole_issue_count!==null||d.ocr!==null||JSON.stringify(d.fields)!==JSON.stringify(["resource_sha256","resource_url"])||!Array.isArray(d.rows)||d.rows.length!==c.count||d.rows.length>6000||!host(d.manifest_url,"medusa.libver.gr")||!host(d.catalogue_url,"www.searchculture.gr"))throw Error("Invalid press metadata");
  const seen=new Set(),urls=new Set();
  for(const [id,url] of d.rows){
   if(!/^[a-f0-9]{64}$/.test(id)||seen.has(id)||urls.has(url)||!host(url,"medusa.libver.gr"))throw Error("Invalid page reference");
   seen.add(id);urls.add(url);
   add(id,list(d.title).join(" / ")+" — αναφορά ψηφιακής σελίδας","Χρονολογία καταλόγου (όχι ημερομηνία σελίδας): "+list(d.container_dates).join(", ")+" · "+d.item+" · "+url+" · Φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",d.manifest_url,{year:null,rights:c.rights+" · "+list(d.item_rights).join("; "),terms:d.terms,attribution:d.attribution,status:"page_reference_only",keywords:["εφημερίδα τύπος",d.item,d.catalogue_url,d.manifest_url]});
  }
 }break;
 case "press":for(const x of d.items)add(x.item,list(x.title).join(" / "),list(x.dates).join(", ")+" · "+(x.canvas_count??"άγνωστο")+" σελίδες ευρετηρίου",x.source_url,{year:list(x.dates)[0],rights:list(x.rights).join("; ")||c.rights,status:x.status,attribution:"Μέδουσα / SearchCulture",keywords:["εφημερίδα τύπος",x.item]});break;
 case "geopolitics":for(const x of d.records)add(x.id,x.subject+" — "+x.object,x.label+" · "+x.start+(x.end?" – "+x.end:"")+(x.amount==null?"":" · "+x.amount+" "+x.currency+" ("+x.measure+")"),d.sources[x.source],{year:x.start,end:x.end,status:x.status,attribution:x.source,keywords:[x.predicate,x.label,"γεωπολιτική πολιτική οικονομία",x.measure]});break;
 case "dfih_catalogue":{
  if(d.schema!==1||!Array.isArray(d.rows)||d.rows.length!==c.count||d.terms!=="https://dfih.fr/use")throw Error("Invalid DFIH dataset");
  const seen=new Set();
  for(const x of d.rows){
   const person=x.kind==="person_catalogue_role",security=x.kind==="listed_security";
   if(!person&&!security||!Number.isSafeInteger(x.issuer)||!Number.isSafeInteger(x.target_id)||x.target_id<=0||x.issuer<=0||!Object.hasOwn(d.issuers,String(x.issuer)))throw Error("Invalid DFIH identity");
   const kind=person?"persons":"securities",id=x.issuer+":"+kind+":"+x.target_id;
   if(x.id!==id||seen.has(id)||x.source!=="https://dfih.fr/issuers/"+x.issuer+"/"+kind||x.url!=="https://dfih.fr/"+kind+"/"+x.target_id||typeof x.label!=="string"||!x.label.trim()||typeof x.role!=="string"||!x.role.trim())throw Error("Invalid DFIH link");
   seen.add(id);
   const names=d.issuers[String(x.issuer)];
   add(id,x.label+" — "+names[1],x.role+" · "+(person?"Καταλογογραφική διοικητική σχέση, άγνωστη θητεία, όχι ιδιοκτησία":"Καταλογογραφημένος τίτλος, όχι κάτοχος, τιμή ή εγγύηση"),x.source,{year:null,rights:c.rights,terms:d.terms,attribution:"Data for Financial History (DFIH), Paris School of Economics; "+x.url,status:x.kind,keywords:[...names,x.url,x.issuer,x.target_id,x.scope,"χρηματοπιστωτικό δίκτυο DFIH"]});
  }
 }break;
 case "dfih_dated":{
  if(d.schema!==1||!Array.isArray(d.rows)||d.rows.length!==c.count||d.terms!=="https://dfih.fr/use")throw Error("Invalid DFIH intervals");
  const seen=new Set();
  for(const x of d.rows){
   const date=v=>typeof v==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&!Number.isNaN(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
   if(!Number.isSafeInteger(x.person_id)||!Number.isSafeInteger(x.issuer_id)||x.person_id<=0||x.issuer_id<=0||!date(x.start)||!date(x.end)||x.start>x.end||typeof x.role!=="string"||!x.role.trim()||typeof x.person_label!=="string"||!x.person_label.trim()||typeof x.issuer_label!=="string"||!x.issuer_label.trim()||!/^dfih-[a-f0-9]{64}$/.test(x.id)||seen.has(x.id)||x.source!=="https://dfih.fr/persons/"+x.person_id||x.issuer_url!=="https://dfih.fr/issuers/"+x.issuer_id||!/^\w{64}$/.test(x.page_sha256))throw Error("Invalid DFIH interval row");
   seen.add(x.id);
   add(x.id,x.person_label+" — "+x.issuer_label,x.role+" · "+x.start+" – "+x.end+" · Εμφανιζόμενο καταλογογραφικό διάστημα, όχι αποδεδειγμένη συνεχής θητεία ή ιδιοκτησία",x.source,{year:x.start,end:x.end,rights:c.rights,terms:d.terms,attribution:"Data for Financial History (DFIH), Paris School of Economics",status:"dated_catalogue_role",keywords:[x.person_id,x.issuer_id,x.role,x.issuer_url,"DFIH χρηματοπιστωτικό δίκτυο"]});
  }
 }break;
 case "unvotes_greece":
 case "unvotes_roll_calls":{
  const gr=c.adapter==="unvotes_greece",fields=gr?["rcid","vote","date","unres"]:["rcid","date","unres"],s=d.source;
  if(d.schema!==1||JSON.stringify(d.columns)!==JSON.stringify(fields)||!Array.isArray(d.rows)||d.rows.length!==c.count||d.count!==c.count||s?.repository!=="dgrtwo/unvotes"||s.commit!=="7eb7034314ff79c49c9e0785fcd9d216fa04cf14"||!s.rights||!s.terms||!s.attribution||(gr&&(d.country!=="Greece"||d.country_code!=="GR"||d.roll_call_source?.commit!==s.commit)))throw Error("Invalid unvotes metadata");
  const seen=new Set(),labels={yes:"Υπέρ",no:"Κατά",abstain:"Αποχή"};
  for(const row of d.rows){
   const [id,v,date,unres]=gr?row:[row[0],null,row[1],row[2]];
   if(!Array.isArray(row)||row.length!==fields.length||!Number.isSafeInteger(id)||id<1||seen.has(id)||typeof date!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(date)||!Number.isFinite(Date.parse(date))||typeof unres!=="string"||(gr&&!Object.hasOwn(labels,v)))throw Error("Invalid unvotes row");
   seen.add(id);
   add(id,gr?"ΟΗΕ · Ελλάδα · "+labels[v]+" · "+date:"ΟΗΕ · Ψηφοφορία · "+date,"rcid "+id+" · "+(unres||"χωρίς κωδικό πηγής")+(gr?" · "+v:""),s.url,{year:date,status:gr?"recorded_country_vote":"source_local_roll_call",rights:s.rights,terms:s.terms,attribution:s.attribution,keywords:["UNGA unvotes ΟΗΕ Γενική Συνέλευση",gr?"Greece GR Ελλάδα":null,v,unres,"rcid "+id]});
  }
 }break;
 case "unvotes_topics":{
  const fields=["rcid","short_name","issue","date","unres"],s=d.source,seen=new Set(),labels={me:"Palestinian conflict",nu:"Nuclear weapons and nuclear material",di:"Arms control and disarmament",hr:"Human rights",co:"Colonialism",ec:"Economic development"};
  if(d.schema!==1||JSON.stringify(d.columns)!==JSON.stringify(fields)||!Array.isArray(d.rows)||d.rows.length!==c.count||d.count!==c.count||s?.repository!=="dgrtwo/unvotes"||s.commit!=="7eb7034314ff79c49c9e0785fcd9d216fa04cf14"||s.blob!=="a3b62827b4e456b403b848006a971ff35896f24e"||!s.rights||!s.terms||!s.attribution||d.roll_call_source?.commit!==s.commit)throw Error("Invalid UNGA topic metadata");
  for(const row of d.rows){
   const [id,code,label,date,unres]=row,k=id+":"+code;
   if(!Array.isArray(row)||row.length!==5||!Number.isSafeInteger(id)||id<1||seen.has(k)||!Object.hasOwn(labels,code)||labels[code]!==label||typeof date!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(date)||!Number.isFinite(Date.parse(date))||typeof unres!=="string")throw Error("Invalid UNGA topic row");
   seen.add(k);add(k,"ΟΗΕ · "+label+" · "+date,"rcid "+id+" · "+(unres||"χωρίς κωδικό πηγής")+" · θεματική συσχέτιση, όχι πρόσθετη ψήφος",s.url,{year:date,status:"source_local_topic_association",rights:s.rights,terms:s.terms,attribution:s.attribution,keywords:["UNGA unvotes ΟΗΕ Γενική Συνέλευση",code,label,unres,"rcid "+id]});
  }
 }break;
 case "external_economics":for(const s of d.series)for(const x of s.observations){const period=x.period??String(x.year);add(s.indicator+":"+period,(s.title_el??s.title)+" · "+period,(x.value??(x.raw!=null?"αρχική ένδειξη: "+x.raw:"μη διαθέσιμο"))+" "+s.unit+" · "+x.state+(x.date_basis?.startsWith("sequence_inferred")?" · έτος από ακολουθία μηνών (ρητή εκτίμηση)":"")+(s.source_sheet&&x.source_cell?" · "+s.source_sheet+"!"+x.source_cell:"")+(x.flag?" · "+x.flag:""),s.source,{year:Object.prototype.hasOwnProperty.call(x,"year")?x.year:period,attribution:s.attribution,rights:s.rights,terms:s.terms,status:x.state,keywords:[s.indicator,s.original_code,s.title,s.index_title,s.table,s.frequency,"οικονομία δημόσια οικονομικά",x.raw]})}break;
 case "ilostat_compact":{
  const fields=["source","indicator","sex","classif1","classif2","time","obs_value","obs_status","note_classif","note_indicator","note_source"];
  if(d.schema!==1||d.country!=="GRC"||JSON.stringify(d.fields)!==JSON.stringify(fields)||!Array.isArray(d.rows)||d.rows.length>6000||d.rows.length!==c.count)throw Error("Invalid ILO shard");
  const m=d.metadata,info=m?.indicators?.[d.indicator],sourceLabel=m?.source?.[d.source];
  if(!info||!sourceLabel||!["thousands of persons","percent"].includes(info.unit))throw Error("Missing ILO metadata");
  const seen=new Set(),url="https://rplumber.ilo.org/data/ref_area?format=.csv.gz&id=GRC_A";
  for(const row of d.rows){
   if(!Array.isArray(row)||row.length!==fields.length||row.some(v=>typeof v!=="string"))throw Error("Invalid ILO row");
   const [source,indicator,sex,age,cl2,time,raw,flag,nc,ni,ns]=row;
   const val=Number(raw),sx=m.sex[sex],ag=m.age[age],cl=cl2?m.classif2[cl2]:"";
   if(source!==d.source||indicator!==d.indicator||!sx||!ag||(cl2&&!cl)||!/^\d{4}$/.test(time)||!raw.trim()||!Number.isFinite(val)||val<0||(info.unit==="percent"&&val>100)||!["","B","U"].includes(flag))throw Error("Invalid ILO dimensions/value");
   const notes=ns.split("_").filter(Boolean).map(n=>{if(!m.note_source[n])throw Error("Unknown ILO source note");return n+" "+m.note_source[n]});
   const id=[source,indicator,sex,age,cl2,time].join(":");if(seen.has(id))throw Error("Duplicate ILO row");seen.add(id);
   const status=flag==="U"?"unreliable_value":flag==="B"?"break_in_series":"source_record";
   const flagText=flag?flag+" "+m.status[flag]:"source status blank (not certified as reliable)";
   const title=info.title+" — "+sx+", "+ag+(cl?" / "+cl:"")+" · "+time;
   add(id,title,raw+" "+info.unit+" · "+sourceLabel+" · "+flagText+" · "+notes.join("; ")+(nc?" · classification note "+nc.split("_").filter(Boolean).map(n=>n+(m.note_classif?.[n]?" "+m.note_classif[n]:"")).join("; "):"")+(ni?" · indicator note "+ni.split("_").filter(Boolean).map(n=>n+(m.note_indicator?.[n]?" "+m.note_indicator[n]:"")).join("; "):""),url,{year:time,status,rights:c.rights,terms:"https://www.ilo.org/rights-and-permissions",attribution:"ILOSTAT (ILO); archived source and unit labels; Atlas adaptation",keywords:[source,indicator,sex,age,cl2,flag,ns,nc,ni,"GRC Greece Ελλάδα εργασία"]});
  }break;
 }
 case "worldbank_projects":for(const x of d.records){const amounts=Object.entries(x.reported_amounts).map(([k,v])=>k+": "+(v??"μη διαθέσιμο")+" "+x.currency).join(" · ");add(x.id,x.title,x.approval_date+" · "+x.status+" · "+amounts+" · Δεσμεύσεις, όχι εκταμιεύσεις · "+(d.overlap_geopolitics[x.id]?"Συνδεδεμένη ιστορική εγγραφή: "+d.overlap_geopolitics[x.id]:""),x.source,{year:x.approval_date,status:"source_record",rights:d.rights,terms:d.terms,attribution:d.attribution,keywords:[x.id,x.country,x.product_line,"Παγκόσμια Τράπεζα IBRD έργα χρηματοδότηση",d.overlap_geopolitics[x.id]]});}break;
 case "ibrd_loans":for(const x of d.records){const a=x.original;add(a.loan_number,a.project_name+" · "+a.loan_number,"Έγκριση "+x.approval_date+" · "+a.loan_status+" · αρχικό κεφάλαιο "+a.original_principal_amount+" USD · εκταμιεύσεις "+a.disbursed_amount+" USD · ακυρώσεις "+a.cancelled_amount+" USD · κατάσταση "+d.data_as_of,a.source||d.source,{year:x.approval_date,status:"source_record",rights:d.rights,terms:d.terms,attribution:d.attribution,keywords:[a.project_id,a.borrower,a.guarantor,"IBRD Παγκόσμια Τράπεζα δάνειο"]});}break;
 default:throw Error("Unknown adapter "+c.adapter);
 }
 return out;
}
const rowText=x=>fold([x.id,x.label,x.detail,x.keywords,x.status,x.attribution,x.year].join(" "));
// Exact substring semantics, without tokenization or dropping punctuation.
// A failed budget check discards the whole index; callers retain the original rows.
function prepareSearch(rows,maxChars=4000000){
 if(!Number.isSafeInteger(maxChars)||maxChars<0)throw Error("Invalid index budget");
 const text=[];let chars=0;
 for(const x of rows){const s=rowText(x);chars+=s.length;if(chars>maxChars)return null;text.push(s)}
 return {rows,text,chars};
}
function searchPage(rows,query,options={},index=null){
 if(index!==null&&(index.rows!==rows||index.text.length!==rows.length))throw Error("Index mismatch");
 const q=fold(query),terms=q.split(/\s+/).filter(Boolean);
 if(q.length<2)return {total:0,results:[]};
 const from=options.from==null||options.from===""?null:Number(options.from),to=options.to==null||options.to===""?null:Number(options.to);
 if([from,to].some(v=>v!==null&&(!Number.isInteger(v)||v<1||v>9999))||(from!==null&&to!==null&&from>to))throw Error("Invalid year range");
 const limit=Math.min(100,Math.max(1,Number(options.limit)||30));
 const offset=options.offset??0;
 if(!Number.isSafeInteger(offset)||offset<0)throw Error("Invalid offset");
 const results=[];let total=0;
 const end=Math.floor(offset+limit);
 for(let i=0;i<rows.length;i++){
  const x=rows[i];
  if(options.collection&&x.collection!==options.collection)continue;
  if(options.status&&x.status!==options.status)continue;
  if(from!==null||to!==null){if(x.year===null)continue;if(from!==null&&(x.end??x.year)<from)continue;if(to!==null&&x.year>to)continue}
  const hay=index?index.text[i]:rowText(x);
  if(!terms.every(t=>hay.includes(t)))continue;
  if(total>=offset&&total<end)results.push(x);
  total++;
 }
 return {total,results};
}
function search(rows,query,options={}){return searchPage(rows,query,options).results;}
const api={fold,parse,adapt,search,searchPage,prepareSearch,rowText};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.Atlas02=api;
})(globalThis);
