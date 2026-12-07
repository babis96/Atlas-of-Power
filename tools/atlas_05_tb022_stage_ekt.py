#!/usr/bin/env python3
"""Stage exact catalogue category adapter; no page/issue inference."""
from pathlib import Path
p=Path("docs/atlas-02/search-core.js");s=p.read_text();needle=' case "press_candidate_compact":';assert s.count(needle)==1
s=s.replace(needle,''' case "press_ekt_compact":{
  const labels={periodical:"Περιοδικό",clipping:"Απόκομμα",newspaper_part:"Τμήμα εφημερίδας",newspaper_candidate:"Υποψήφιο τεκμήριο εφημερίδας",official_publication_review:"Επίσημη έκδοση προς εξέταση"};
  if(d.schema!==1||d.kind!=="ekt_press_catalogue"||!Object.hasOwn(labels,d.category)||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid EKT catalogue");
  const seen=new Set();
  for(const x of d.items){
   if(x.category!==d.category||x.metadata_license!=="CC0-1.0"||x.whole_issue_verified!==false||x.oai_id!=="oai:searchculture.gr:/"+x.provider_key||!/^[-A-Za-z0-9_]+\\/(?:[-A-Za-z0-9_.]|%3[Aa])+$/.test(x.provider_key)||!x.provider_key.startsWith(x.dataset+"/")||seen.has(x.provider_key))throw Error("Invalid EKT identity");
   seen.add(x.provider_key);
   const dates=list(x.dates),exact=dates.length===1&&/^\\d{4}(?:-\\d{2}(?:-\\d{2})?)?$/.test(dates[0])?dates[0]:null;
   const overlap=list(x.legacy_exact_overlaps);
   add(x.provider_key,list(x.titles).join(" / "),labels[d.category]+" · Χρονολογία καταλόγου: "+(dates.join(", ")||"άγνωστη")+" · Μη πιστοποιημένο φύλλο · OCR μη διαθέσιμο"+(overlap.length?" · Επικάλυψη προηγούμενου καταλόγου: "+overlap.join(", "):""),"https://www.searchculture.gr/aggregator/edm/"+x.provider_key,{year:exact,rights:c.rights+" · "+list(x.item_rights).join("; "),terms:d.terms,attribution:x.dataset+" / ΕΚΤ / SearchCulture.gr",status:"ekt_"+d.category,keywords:[labels[d.category],x.oai_id,...list(x.types),...list(x.source_links),...overlap]});
  }
 }break;
'''+needle);p.write_text(s)
p=Path("docs/atlas-02/index.html");s=p.read_text();needle='<option value="newspaper_catalogue_candidate">Υποψήφιο τεκμήριο καταλόγου εφημερίδων</option>';assert s.count(needle)==1
s=s.replace(needle,needle+'<option value="ekt_periodical">ΕΚΤ — Περιοδικό</option><option value="ekt_clipping">ΕΚΤ — Απόκομμα</option><option value="ekt_newspaper_part">ΕΚΤ — Τμήμα εφημερίδας</option><option value="ekt_newspaper_candidate">ΕΚΤ — Υποψήφιο τεκμήριο</option><option value="ekt_official_publication_review">ΕΚΤ — Επίσημη έκδοση προς εξέταση</option>');p.write_text(s)
