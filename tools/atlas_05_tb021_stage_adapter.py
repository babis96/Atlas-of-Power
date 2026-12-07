#!/usr/bin/env python3
"""Stage adapter and rebuild exact filter inside the certified publication job."""
from pathlib import Path
p=Path("docs/atlas-02/search-core.js")
s=p.read_text();needle=' case "press":'
assert s.count(needle)==1
s=s.replace(needle,''' case "press_page_compact":{
  const host=(u,h)=>{try{const p=new URL(u);return p.protocol==="https:"&&p.host===h&&!p.username&&!p.password}catch{return false}};
  if(d.schema!==1||d.kind!=="declared_page_resource"||d.metadata_rights!=="CC0-1.0"||d.whole_issue_count!==null||d.ocr!==null||JSON.stringify(d.fields)!==JSON.stringify(["resource_sha256","resource_url"])||!Array.isArray(d.rows)||d.rows.length!==c.count||d.rows.length>6000||!host(d.manifest_url,"medusa.libver.gr")||!host(d.catalogue_url,"www.searchculture.gr"))throw Error("Invalid press metadata");
  const seen=new Set(),urls=new Set();
  for(const [id,url] of d.rows){
   if(!/^[a-f0-9]{64}$/.test(id)||seen.has(id)||urls.has(url)||!host(url,"medusa.libver.gr"))throw Error("Invalid page reference");
   seen.add(id);urls.add(url);
   add(id,list(d.title).join(" / ")+" — αναφορά ψηφιακής σελίδας","Χρονολογία καταλόγου (όχι ημερομηνία σελίδας): "+list(d.container_dates).join(", ")+" · "+d.item+" · "+url+" · Φύλλο μη πιστοποιημένο · OCR μη διαθέσιμο",d.manifest_url,{year:null,rights:c.rights+" · "+list(d.item_rights).join("; "),terms:d.terms,attribution:d.attribution,status:"page_reference_only",keywords:["εφημερίδα τύπος",d.item,d.catalogue_url,d.manifest_url]});
  }
 }break;
'''+needle)
p.write_text(s)
p=Path("docs/atlas-02/index.html");s=p.read_text();needle='<option>retrieved_unreviewed</option>'
assert s.count(needle)==1
s=s.replace(needle,needle+'<option value="page_reference_only">Αναφορά σελίδας Τύπου (όχι φύλλο ή OCR)</option>')
s=s.replace("Atlas 0.4 · πιστοποιημένο στιγμιότυπο ενσωμάτωσης","Atlas 0.5 · ανάπτυξη (0.4 πιστοποιημένη)")
s=s.replace("<title>Atlas 0.4","<title>Atlas 0.5")
p.write_text(s)
