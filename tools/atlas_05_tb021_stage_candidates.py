#!/usr/bin/env python3
"""Stage catalogue candidate adapter; candidate identity is not issue identity."""
from pathlib import Path
p=Path("docs/atlas-02/search-core.js");s=p.read_text();needle=' case "press_page_compact":';assert s.count(needle)==1
s=s.replace(needle,''' case "press_candidate_compact":{
  if(d.schema!==1||d.kind!=="newspaper_catalogue_candidate"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid press candidates");
  const seen=new Set();
  for(const x of d.items){
   if(!/^000114-3_\\d+manifest$/.test(x.id)||seen.has(x.id)||x.oai_id!=="oai:searchculture.gr:/medusa/"+x.id||x.source_url!=="https://www.searchculture.gr/aggregator/edm/medusa/"+x.id||x.metadata_license!=="CC0-1.0"||x.whole_issue_verified!==false||x.fulltext_stored!==false)throw Error("Invalid candidate identity");
   seen.add(x.id);
   add(x.id,list(x.title).join(" / "),"Υποψήφιο τεκμήριο καταλόγου · "+list(x.dates).join(", ")+" · Πλήθος σελίδων και φύλλων άγνωστο · OCR μη διαθέσιμο",x.source_url,{year:list(x.dates)[0],rights:c.rights+" · "+list(x.item_rights).join("; "),terms:d.terms,attribution:"Δημόσια Κεντρική Βιβλιοθήκη Βέροιας / Μέδουσα / SearchCulture.gr",status:"newspaper_catalogue_candidate",keywords:["εφημερίδα τύπος",x.oai_id,...list(x.types)]});
  }
 }break;
'''+needle);p.write_text(s)
p=Path("docs/atlas-02/index.html");s=p.read_text();needle='<option value="page_reference_only">Αναφορά σελίδας Τύπου (όχι φύλλο ή OCR)</option>';assert s.count(needle)==1;s=s.replace(needle,needle+'<option value="newspaper_catalogue_candidate">Υποψήφιο τεκμήριο καταλόγου εφημερίδων</option>');p.write_text(s)
