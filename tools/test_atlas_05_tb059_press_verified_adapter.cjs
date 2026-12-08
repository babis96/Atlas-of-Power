'use strict';
const assert=require('node:assert/strict');const {adaptVerifiedPress,fold}=require('./atlas_05_tb059_press_verified_adapter.cjs');
// Synthetic fixtures only, do not claim historical validation.
const c={id:'fixture',count:1,commit:'a'.repeat(40),origin_path:'fixtures/data.json'};
const r={id:'p1',family_id:'fixture-family',title:'Ἐφημερίς',canvas_id:'page-1',image_sha256:'b'.repeat(64),review_manifest_sha256:'c'.repeat(64),source_url:'https://example.org/source',page_url:'https://example.org/page',visual_review:'accepted',review_independent:true,review_evidence:'synthetic fixture only',rights:{scope:'digital_object',reviewed:true,code:'CC0-1.0',url:'https://creativecommons.org/publicdomain/zero/1.0/',evidence_url:'https://example.org/rights',attribution:'fixture',text_reuse:true},kind:'verified_issue_start',automatic_ocr:null,raw_ocr:null,printed_date:'ΙΑΝΟΥΑΡΙΟΥ 15.',printed_issue:'1',source_year:1867,calendar:'unspecified',normalized_date:null,issue_boundary_verified:true,text:null,text_method:null,text_verified:false};
const run=(rows,collection={...c,count:rows.length})=>adaptVerifiedPress(collection,{schema:1,kind:'verified_press_records',records:rows});
const clone=()=>structuredClone(r);let checks=0;
function check(fn){fn();checks++}function reject(mutate){let q=clone();mutate(q);check(()=>assert.throws(()=>run([q])))}
check(()=>assert.equal(run([r])[0].status,'verified_issue_start'));
check(()=>assert.equal(fold(run([r])[0].label),'εφημερισ'));
check(()=>assert.equal(run([r])[0].normalized_date,null));
check(()=>assert.equal(run([r])[0].source,'https://example.org/page'));
check(()=>assert.equal(run([r])[0].year,1867));
reject(x=>x.visual_review='provisional');reject(x=>x.review_independent=false);reject(x=>x.rights.scope='metadata');reject(x=>x.rights.reviewed=false);reject(x=>x.rights.url='https://example.org/fake');reject(x=>x.image_sha256='bad');reject(x=>x.page_url='javascript:alert(1)');reject(x=>x.normalized_date='1867-01-15');reject(x=>x.printed_date=null);reject(x=>x.printed_issue=null);reject(x=>x.automatic_ocr='guess');reject(x=>x.raw_ocr='guess');reject(x=>x.kind='automatic_ocr');reject(x=>x.text='guess');reject(x=>x.issue_boundary_verified=false);
check(()=>assert.throws(()=>run([r,r])));check(()=>assert.throws(()=>run([r,{...r,id:'p2'}])));check(()=>assert.throws(()=>run([r],{...c,count:2})));
const page={...clone(),kind:'verified_page',issue_boundary_verified:false,printed_date:null,printed_issue:null,source_year:null};check(()=>assert.equal(run([page])[0].year,null));
const tr={...clone(),kind:'manual_transcription',issue_boundary_verified:false,text:'χειροκίνητο δείγμα',text_method:'manual_visual',text_verified:true,region:[1,2,20,30]};check(()=>assert.match(run([tr])[0].detail,/χειροκίνητο δείγμα/));check(()=>assert.throws(()=>run([{...tr,text_verified:false}])));check(()=>assert.throws(()=>run([{...tr,rights:{...tr.rights,text_reuse:false}}])));
// TB071: distinguish object-level PDM from general API noncommercial terms.
reject(x=>{x.rights.code='NoC-NC-1.0';x.rights.url='https://rightsstatements.org/vocab/NoC-NC/1.0/'});
reject(x=>x.review_independent=null);
reject(x=>x.page_url='https://a:b@example.org/page');
reject(x=>x.calendar='guess');
reject(x=>x.source_year=1867.5);
reject(x=>x.review_manifest_sha256='x'.repeat(64));
reject(x=>x.rights.attribution=' ');
reject(x=>x.rights.scope='work');
check(()=>assert.throws(()=>run([{...tr,region:[-1,2,20,30]}])));
console.log('TB059 candidate adapter: '+checks+' synthetic assertions PASS; not production QA');
