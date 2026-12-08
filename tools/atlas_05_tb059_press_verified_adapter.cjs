/* TB059 candidate adapter: deliberately not registered in production.
 * Expects an independently reviewed, source-linked collection. Raw OCR is rejected.
 */
'use strict';
const fold=v=>String(v??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').trim();
const hash=v=>typeof v==='string'&&/^[a-f0-9]{64}$/.test(v);
const url=v=>{try {const u=new URL(v);return u.protocol==='https:'&&!u.username&&!u.password?u.href:null;}catch{return null;}};
const allowed=new Map([['PDM-1.0','https://creativecommons.org/publicdomain/mark/1.0/'],['CC0-1.0','https://creativecommons.org/publicdomain/zero/1.0/'],['CC-BY-4.0','https://creativecommons.org/licenses/by/4.0/'],['CC-BY-SA-4.0','https://creativecommons.org/licenses/by-sa/4.0/']]);
const nonempty=v=>typeof v==='string'&&v.trim().length>0;
function assert(x,m){if(!x)throw Error(m)}
function adaptVerifiedPress(collection,data){
 assert(data?.schema===1&&data.kind==='verified_press_records'&&Array.isArray(data.records)&&Number.isSafeInteger(collection.count)&&data.records.length===collection.count&&collection.count<=6000,'invalid collection');
 assert(nonempty(collection.id)&&/(^[a-f0-9]{40}|^[a-f0-9]{64})$/.test(collection.commit)&&nonempty(collection.origin_path),'invalid collection provenance');
 const ids=new Set(), sourceKeys=new Set();
 return data.records.map(r=>{
  assert(nonempty(r.id)&&/^[A-Za-z0-9_.:-]+$/.test(r.id)&&!ids.has(r.id),'invalid or duplicate ID');ids.add(r.id);
  assert(nonempty(r.family_id)&&nonempty(r.title)&&nonempty(r.canvas_id)&&hash(r.image_sha256)&&hash(r.review_manifest_sha256)&&url(r.source_url)&&url(r.page_url),'missing visual provenance');
  assert(r.visual_review==='accepted'&&nonempty(r.review_evidence)&&r.review_independent===true,'visual verification required');
  assert(r.rights?.scope==='digital_object'&&r.rights.reviewed===true&&allowed.get(r.rights.code)===r.rights.url&&url(r.rights.evidence_url)&&nonempty(r.rights.attribution),'object rights not cleared');
  assert(['verified_issue_start','verified_page','manual_transcription'].includes(r.kind),'raw OCR or unsupported record');
  assert(r.automatic_ocr===null&&r.raw_ocr===null,'automatic OCR not authorized in this pilot');
  const key=JSON.stringify([r.family_id,r.image_sha256,r.kind,r.region??null]);assert(!sourceKeys.has(key),'duplicate source record');sourceKeys.add(key);
  assert(r.printed_date===null||nonempty(r.printed_date),'invalid printed date');
  assert(r.source_year===null||(Number.isInteger(r.source_year)&&r.source_year>=1400&&r.source_year<=2100),'invalid source year');
  assert(['unspecified','julian','gregorian','other'].includes(r.calendar),'calendar missing');
  assert(r.normalized_date===null,'calendar conversion not in pilot');
  if(r.kind==='verified_issue_start')assert(r.printed_date!==null&&nonempty(r.printed_issue)&&r.issue_boundary_verified===true,'issue start evidence missing');
  else assert(r.issue_boundary_verified===false,'non-issue cannot claim boundary');
  if(r.kind==='manual_transcription'){
   assert(nonempty(r.text)&&r.text_method==='manual_visual'&&r.text_verified===true&&r.rights.text_reuse===true&&Array.isArray(r.region)&&r.region.length===4&&r.region.every(Number.isSafeInteger)&&r.region[0]>=0&&r.region[1]>=0&&r.region[2]>r.region[0]&&r.region[3]>r.region[1],'unverified transcription');
  }else assert(r.text===null&&r.text_method===null&&r.text_verified===false,'text not allowed for metadata record');
  const label={verified_issue_start:'Οπτικά επαληθευμένη αρχή φύλλου',verified_page:'Οπτικά επαληθευμένη σελίδα',manual_transcription:'Χειροκίνητη επαληθευμένη μεταγραφή'}[r.kind];
  const detail=[label,r.printed_date===null?'Έντυπη ημερομηνία άγνωστη':'Έντυπη ημερομηνία: '+r.printed_date,r.printed_issue?'Αριθμός: '+r.printed_issue:'',r.text??'','Αυτόματο OCR μη διαθέσιμο'].filter(Boolean).join(' · ');
  return {id:collection.id+':'+r.id,collection:collection.id,domain:'press',label:r.title,detail,source:url(r.page_url),origin:'https://github.com/babis96/Atlas-of-Power/blob/'+collection.commit+'/'+collection.origin_path,rights:r.rights.code,status:r.kind,year:r.source_year,end:null,attribution:r.rights.attribution,terms:r.rights.url,keywords:[r.family_id,r.source_url,r.canvas_id,r.image_sha256].join(' '),evidence:r.review_evidence,printed_date:r.printed_date,normalized_date:null,calendar:r.calendar};
 });
}
module.exports={adaptVerifiedPress,fold};
