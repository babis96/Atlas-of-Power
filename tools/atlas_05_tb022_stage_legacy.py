#!/usr/bin/env python3
"""Stage legacy HTML catalogue adapter without inventing OAI or issue identity."""
from pathlib import Path
p=Path("docs/atlas-02/search-core.js");s=p.read_text();needle=' case "press_ekt_compact":';assert s.count(needle)==1
s=s.replace(needle,''' case "press_legacy_catalogue":{
  if(d.schema!==1||d.kind!=="legacy_catalogue_attestation"||d.whole_issue_count!==null||d.ocr!==null||!Array.isArray(d.items)||d.items.length!==c.count||d.items.length>6000)throw Error("Invalid legacy catalogue");
  const seen=new Set();
  for(const x of d.items){
   const key=x.dataset+"/"+x.provider_identifier;
   if(!/^[-A-Za-z0-9_]+\\/[-A-Za-z0-9_.]+$/.test(key)||seen.has(key)||x.source_url!=="https://www.searchculture.gr/aggregator/edm/"+key||x.metadata_license!=="CC0-1.0"||x.whole_issue_verified!==false||x.fulltext_stored!==false)throw Error("Invalid legacy identity");
   seen.add(key);
   const date=x.date_as_catalogued,exact=typeof date==="string"&&/^\\d{4}(?:-\\d{2}(?:-\\d{2})?)?$/.test(date)?date:null;
   add(key,x.title,"Καταλογογραφική μαρτυρία · "+x.kind_as_catalogued+" · "+(date||"άγνωστη χρονολογία")+" · Μη πιστοποιημένο φύλλο · OCR μη διαθέσιμο",x.source_url,{year:exact,rights:c.rights+" · "+x.item_rights,terms:d.terms,attribution:x.dataset+" / ΕΚΤ / SearchCulture.gr",status:"legacy_catalogue_attestation",keywords:[x.coverage_place_as_catalogued,x.extent_as_catalogued,x.id]});
  }
 }break;
'''+needle);p.write_text(s)
p=Path("docs/atlas-02/index.html");s=p.read_text();needle='<option value="ekt_periodical">ΕΚΤ — Περιοδικό</option>';assert s.count(needle)==1;s=s.replace(needle,needle+'<option value="legacy_catalogue_attestation">ΕΚΤ — Προγενέστερη καταλογογραφική μαρτυρία</option>');p.write_text(s)
