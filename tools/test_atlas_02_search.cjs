"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),crypto=require("node:crypto");
const {fold,parse,adapt,search,searchPage}=require("../docs/atlas-02/search-core.js");
const root=path.resolve(__dirname,"../docs");
const reg=JSON.parse(fs.readFileSync(path.join(root,"atlas-02/collections.json"),"utf8"));
const all=[],counts={};
function gitBlob(buf){return crypto.createHash("sha1").update("blob "+buf.length+"\0").update(buf).digest("hex")}
assert.equal(reg.schema,1);
assert.equal(new Set(reg.collections.map(c=>c.id)).size,reg.collections.length);
for(const c of reg.collections){
 const bytes=fs.readFileSync(path.join(root,c.path));
 assert.equal(gitBlob(bytes),c.blob,c.id+" blob integrity");
 assert.match(c.commit,/^[a-f0-9]{40}$/);assert.ok(c.rights);
 const rows=adapt(c,parse(bytes.toString("utf8"),c.adapter));
 assert.equal(rows.length,c.count,c.id+" count");
 assert.equal(new Set(rows.map(x=>x.id)).size,rows.length,c.id+" duplicate IDs");
 for(const r of rows){assert.ok(r.id.startsWith(c.id+":"));assert.ok(r.rights);assert.match(r.source,/^https?:\/\//);assert.match(r.origin,/^https:\/\/github\.com\//)}
 all.push(...rows);counts[c.id]=rows.length;
}
assert.equal(new Set(all.map(x=>x.id)).size,all.length);
const p=reg.press_qa,bytes=fs.readFileSync(path.join(root,p.local_path));
assert.equal(gitBlob(bytes),p.blob);const qa=JSON.parse(bytes);
assert.equal(qa.whole_issue_count,null);assert.equal(qa.unique_page_urls,23400);
assert.equal(fold("Ελλάς"),fold("ελλασ"));
assert.ok(search(all,"εθνικη τραπεζα",{collection:"institutions"}).length);
assert.ok(search(all,"ΑΕΠ",{collection:"economy",from:1950,to:1950}).every(x=>x.year===1950));
assert.equal(search(all,"ΑΕΠ",{collection:"economy",from:1950,to:1950}).length,1);
assert.ok(search(all,"εφημεριδα",{collection:"press"}).length);
assert.ok(search(all,"ναυτιλια",{collection:"sealit"}).length);
assert.ok(search(all,"δημοκρατια",{collection:"democracy",from:1974,to:1974}).length);
assert.ok(search(all,"βουλευτης",{collection:"eie",limit:5}).length===5);
assert.ok(search(all,"reported",{collection:"history",status:"reported"}).length);
assert.equal(search(all,"zzzzzz-no-record").length,0);
assert.equal(search(all,"a").length,0);
assert.throws(()=>search(all,"ΑΕΠ",{from:2000,to:1900}));
assert.equal(search(all,"θεσμος",{collection:"ekt",from:1900,to:2000}).length,0);
console.log(JSON.stringify({status:"PASS",counts,total_search_rows:all.length,warning:"Not unique people or comparable units"},null,2));

const sources=JSON.parse(fs.readFileSync(path.join(root,"atlas-02/sources.json"),"utf8"));
assert.equal(sources.entries.length,Object.values(sources.counts).reduce((a,b)=>a+b,0));
assert.equal(new Set(sources.entries.map(x=>x.id)).size,sources.entries.length);
for(const s of sources.entries){assert.ok(reg.collections.some(c=>c.id===s.collection));assert.ok(s.id.startsWith(s.collection+":"));assert.ok(s.rights);assert.match(s.url,/^https?:\/\//)}
const history=JSON.parse(fs.readFileSync(path.join(root,"military-political-1941-1974.json"),"utf8"));
const historySources=new Map(sources.entries.filter(x=>x.collection==="history").map(x=>[x.id.slice(8),x]));
assert.equal(historySources.size,Object.keys(history.sources).length);
for(const [id,s] of Object.entries(history.sources)){assert.equal(historySources.get(id).url,s.url)}
console.log("Source registry: "+sources.entries.length+" source-local references PASS");

assert.equal(counts.history_nodes,JSON.parse(fs.readFileSync(path.join(root,"military-political-1941-1974.json"),"utf8")).nodes.length);
assert.equal(counts.institution_nodes,31);
assert.equal(counts.ekt_relations,8197);
assert.ok(search(all,"Νευροφυσιολογίας",{collection:"ekt_relations"}).length);
assert.ok(search(all,"Βενιζέλος",{collection:"history_nodes"}).length);
assert.equal(search(all,"θεσμική σχέση",{collection:"ekt_relations",from:1900,to:2000}).length,0);

const pressRows=reg.collections.filter(c=>c.adapter==="press").flatMap(c=>parse(fs.readFileSync(path.join(root,c.path),"utf8"),c.adapter).items);
assert.equal(pressRows.length,qa.manifest_count);
assert.equal(new Set(pressRows.map(x=>x.manifest_url)).size,53);
assert.equal(pressRows.reduce((n,x)=>n+x.canvas_count,0),qa.page_records);
assert.ok(pressRows.every(x=>x.issue_count===null));
assert.ok(search(all,"Ημερήσια",{collection:"press_013",from:1986,to:1986}).length===1);

const page1=searchPage(all,"βουλευτης",{collection:"eie",limit:30});
const page2=searchPage(all,"βουλευτης",{collection:"eie",limit:30,offset:30});
assert.equal(page1.total,page2.total);assert.ok(page1.total>60);assert.equal(page1.results.length,30);assert.equal(page2.results.length,30);assert.ok(page2.results.every(x=>!page1.results.some(y=>x.id===y.id)));
assert.throws(()=>searchPage(all,"βουλευτης",{offset:-1}));

// Exact source-local identifiers must remain discoverable (alternate branch parity).
const sample=all.find(x=>x.collection==="history_nodes" && x.id.length>15);
assert.ok(sample);
assert.ok(searchPage(all,sample.id,{collection:"history_nodes",limit:100}).results.some(x=>x.id===sample.id));

// Atlas 0.3 collection: distinct programme envelope and disbursements.
assert.ok(counts.geopolitics>=12);
assert.ok(searchPage(all,"ΝΑΤΟ",{collection:"geopolitics",from:1952,to:1952,limit:100}).results.some(x=>x.id==="geopolitics:nato-1952"));
const esmRows=searchPage(all,"ESM",{collection:"geopolitics",from:2015,to:2018,limit:100}).results;
for(const id of ["esm-envelope","esm-disbursed","efsf-2012","imf-2012"])assert.ok(esmRows.some(x=>x.id==="geopolitics:"+id),id);
assert.ok(search(all,"400000000",{collection:"geopolitics"}).some(x=>x.label.includes("Τουρκία")));

const geo=JSON.parse(fs.readFileSync(path.join(root,"atlas-03/geopolitics.json"),"utf8"));
assert.equal(counts.geopolitics,geo.records.length);
const geoSources=new Map(sources.entries.filter(x=>x.collection==="geopolitics").map(x=>[x.id.slice("geopolitics:".length),x.url]));
assert.equal(geoSources.size,Object.keys(geo.sources).length);
for(const [id,url] of Object.entries(geo.sources))assert.equal(geoSources.get(id),url);
assert.ok(searchPage(all,"δάνειο",{collection:"geopolitics",from:1824,to:1825,limit:100}).results.some(x=>x.id==="geopolitics:loan-1824"));
assert.ok(searchPage(all,"Διεθνής Οικονομική Επιτροπή",{collection:"geopolitics",from:1898,to:1898,limit:100}).results.some(x=>x.id==="geopolitics:ifc-1898"));
assert.ok(searchPage(all,"TIAS 1786",{collection:"geopolitics",from:1948,to:1948,limit:100}).results.some(x=>x.id==="geopolitics:erp-agreement-1948"));

const fiscal=JSON.parse(fs.readFileSync(path.join(root,"atlas-03/eurostat-fiscal.json"),"utf8"));
assert.equal(counts.eurostat_fiscal,62);
for(const s of fiscal.series){
 assert.equal(s.observations.length,31);
 assert.equal(new Set(s.observations.map(x=>x.year)).size,31);
 assert.ok(s.observations.every(x=>Number.isFinite(x.value)&&x.state==="reported_value"));
 const ref=sources.entries.find(x=>x.id==="eurostat_fiscal:"+s.indicator);
 assert.equal(ref.url,s.source);
}
assert.ok(searchPage(all,"χρέος",{collection:"eurostat_fiscal",from:2020,to:2020,limit:100}).results.some(x=>x.detail.includes("209.4")));
assert.ok(searchPage(all,"gov_10dd_edpt1:B9:2025",{collection:"eurostat_fiscal",limit:100}).results.some(x=>x.detail.startsWith("2 ")));

const expanded=JSON.parse(fs.readFileSync(path.join(root,"atlas-03/seemhn-expanded-manifest.json"),"utf8"));
assert.equal(expanded.collections.reduce((sum,c)=>sum+c.rows,0),expanded.counts.rows);
const historicalCollections=reg.collections.filter(c=>c.id.startsWith("seemhn_"));
assert.equal(historicalCollections.length,8);
const historicalRows=all.filter(x=>x.collection.startsWith("seemhn_"));
assert.equal(historicalRows.length,20362);
assert.equal(historicalRows.filter(x=>x.detail.includes("ρητή εκτίμηση")).length,315);
assert.equal(historicalRows.filter(x=>x.status==="numeric_zero").length,28);
assert.ok(searchPage(historicalRows,"GR7A_M:1949-12",{limit:100}).results.some(x=>x.detail.includes("1858613000")));
const bisRows=all.filter(x=>x.collection==="bis_credit"),oecdRows=all.filter(x=>x.collection==="oecd_national_accounts");
assert.equal(bisRows.length,567);assert.equal(oecdRows.length,124);
assert.equal(oecdRows.filter(x=>x.status==="provisional_value").length,8);
assert.ok(searchPage(bisRows,"Q.GR.G.A.N.770.A:2026-Q1",{limit:100}).results.some(x=>x.detail.includes("143.6")));
assert.ok(searchPage(all,"ICSID",{collection:"geopolitics",from:1969,to:1969,limit:100}).results.some(x=>x.id==="geopolitics:icsid-force-1969"));
console.log("Expanded economic and institutional regression QA PASS");

const wdiBulk=JSON.parse(fs.readFileSync(path.join(root,"atlas-03/wdi-bulk-manifest.json"),"utf8"));
const wdiBulkCollections=reg.collections.filter(c=>c.id.startsWith("wdi_bulk_"));
assert.equal(wdiBulkCollections.length,wdiBulk.collections.length);
assert.equal(wdiBulkCollections.reduce((n,c)=>n+c.count,0),wdiBulk.counts.rows);
const wdiBulkRows=all.filter(x=>x.collection.startsWith("wdi_bulk_"));
assert.equal(wdiBulkRows.filter(x=>x.status==="blank_cell").length,wdiBulk.counts.blank_cell);
assert.equal(wdiBulkRows.filter(x=>x.status==="numeric_zero").length,wdiBulk.counts.numeric_zero);
assert.equal(wdiBulkRows.filter(x=>x.status==="reported_value").length,wdiBulk.counts.non_null-wdiBulk.counts.numeric_zero);
for(const [id,n] of Object.entries({bis_credit_expanded:3474,oecd_accounts_expanded:124,eurostat_external:516,worldbank_projects:17}))assert.equal(counts[id],n);
assert.ok(searchPage(all,"P008434",{collection:"worldbank_projects",limit:100}).results.some(x=>x.detail.includes("όχι εκταμιεύσεις")));
assert.ok(searchPage(all,"gatt-1950",{collection:"geopolitics",limit:100}).results.some(x=>x.id==="geopolitics:gatt-1950"));
console.log("TB007 persistent economic and institutional QA PASS");

if(fs.existsSync(path.join(root,"atlas-04/wdi-social-manifest.json"))){
 const m=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/wdi-social-manifest.json"),"utf8"));
 const cs=reg.collections.filter(c=>c.id.startsWith("wdi_social_"));
 const rs=all.filter(x=>x.collection.startsWith("wdi_social_"));
 assert.equal(cs.length,m.collections.length);
 assert.equal(rs.length,25469);
 assert.equal(rs.filter(x=>x.status==="numeric_zero").length,171);
 assert.ok(rs.every(x=>["reported_value","numeric_zero"].includes(x.status)));
 const ids=new Set();
 for(const c of cs){
  const d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8"));
  for(const s of d.series){
   assert.ok(!ids.has(s.indicator));ids.add(s.indicator);
   assert.equal(s.observations.length+s.blank_years.length,66);
   assert.equal(s.license_type,"CC BY-4.0");
   assert.equal(new Set([...s.observations.map(x=>x.year),...s.blank_years]).size,66);
  }
 }
 assert.equal(ids.size,716);
 assert.equal(m.counts.blank_years,21787);
 assert.ok(searchPage(rs,"SP.POP.TOTL",{limit:100}).results.length>0);
 console.log("Atlas 0.4 social numeric and blank integrity PASS");
}

if(fs.existsSync(path.join(root,"atlas-04/tb008-external-manifest.json"))){
 const m=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/tb008-external-manifest.json"),"utf8"));
 for(const c of m.collections)assert.equal(counts[c.id],c.id==="elstat_census_historical"?83:c.rows,c.id);
 assert.equal(m.collections.reduce((n,c)=>n+c.rows,0),9268);
 const fdi=all.filter(x=>x.collection.startsWith("oecd_fdi_"));
 assert.equal(fdi.length,6980);
 assert.equal(fdi.filter(x=>x.status==="numeric_zero").length,4149);
 const loans=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/ibrd_loans.json"),"utf8")).records;
 assert.equal(new Set(loans.map(x=>x.original.project_id)).size,17);
 const cancelled=loans.find(x=>x.original.project_id==="P008433").original;
 assert.equal(Number(cancelled.disbursed_amount),0);
 assert.equal(Number(cancelled.cancelled_amount),60000000);
 assert.ok(searchPage(all,"IBRD15390",{collection:"ibrd_loans",limit:100}).results.length>0);
 const census=all.filter(x=>x.collection==="elstat_census_historical");
 assert.equal(census.filter(x=>x.status==="historical_estimate").length,2);
 const original=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/elstat_census_historical.json"),"utf8"));
 assert.equal(original.series.length,4);
 const pop=original.series.find(s=>s.indicator==="census_1930_table1");
 const delta=original.series.find(s=>s.indicator==="census_1930_difference");
 assert.equal(pop.observations.find(x=>x.year===1845).value,960236);
 for(let j=1;j<pop.observations.length;j++)assert.equal(pop.observations[j].value-pop.observations[j-1].value,delta.observations[j-1].value);
 assert.ok(searchPage(census,"1821",{limit:100}).results.length>0);
 console.log("TB008 persistent external source regression QA PASS");
}

if(fs.existsSync(path.join(root,"atlas-04/tb009-social-manifest.json"))){
 const m=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/tb009-social-manifest.json"),"utf8"));
 for(const c of m.collections)assert.equal(counts[c.id],c.rows,c.id);
 assert.equal(m.collections.reduce((n,c)=>n+c.rows,0),28977);
 const fao=all.filter(x=>x.collection.startsWith("faostat_qcl_"));
 assert.equal(fao.length,25948);
 assert.equal(fao.filter(x=>x.status==="reported_value").length,20522);
 assert.equal(fao.filter(x=>x.status==="estimated_value").length,3610);
 assert.equal(fao.filter(x=>x.status==="imputed_value").length,1816);
 const un=all.filter(x=>x.collection==="un_wpp_estimates");
 assert.equal(un.length,1184);
 assert.ok(un.every(x=>x.status==="modeled_estimate"));
 const u=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/un_wpp_estimates.json"),"utf8"));
 assert.ok(u.series.every(s=>s.observations.every(x=>x.year<=2023)));
 assert.equal(counts.who_health_estimates,588);
 assert.equal(counts.eurostat_esspros,1257);
 assert.ok(searchPage(all,"WPP2024:TPopulation1July:1950",{collection:"un_wpp_estimates",limit:100}).results.length>0);
 console.log("TB009 persistent agricultural, health and ESSPROS source-state QA PASS");
}

if(fs.existsSync(path.join(root,"atlas-04/tb009-education-history-manifest.json"))){
 const m=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/tb009-education-history-manifest.json"),"utf8"));
 for(const c of m.collections)assert.equal(counts[c.id],c.rows,c.id);
 assert.equal(m.collections.reduce((n,c)=>n+c.rows,0),17930);
 const u=all.filter(x=>x.collection.startsWith("unesco_"));
 assert.equal(u.length,17797);
 for(const [status,n] of Object.entries({reported_value:12283,national_estimate:4445,uis_estimate:1069}))assert.equal(u.filter(x=>x.status===status).length,n);
 const keys=new Set();
 for(const c of reg.collections.filter(x=>x.id.startsWith("unesco_"))){
  const d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8"));
  for(const s of d.series)for(const x of s.observations){
   const key=s.original_indicator+":"+x.year;
   assert.ok(!keys.has(key));keys.add(key);
   assert.ok(Number.isFinite(x.value)&&x.year<=2025&&x.attributes.MAGNITUDE==="");
   assert.ok(s.unit_label&&x.source_metadata.some(v=>v.TYPE==="Source:Data sources"));
  }
 }
 assert.equal(keys.size,17797);
 const refugees=all.filter(x=>x.collection==="elstat_refugees_1923_1928");
 assert.equal(refugees.length,133);
 assert.ok(refugees.every(x=>x.year===1923||x.year===1928));
 assert.ok(searchPage(refugees,"refugee-t2-r15-c1",{limit:100}).results.length>0);
 console.log("TB009 persistent education and historical refugee QA PASS");
}

if(fs.existsSync(path.join(root,"atlas-04/ilostat-bulk-manifest.json"))){
 const m=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/ilostat-bulk-manifest.json"),"utf8"));
 const cs=reg.collections.filter(c=>c.adapter==="ilostat_compact");
 assert.equal(cs.length,74);
 assert.equal(cs.reduce((n,c)=>n+c.count,0),328185);
 const rr=all.filter(x=>x.collection.startsWith("ilostat_bulk_"));
 assert.equal(rr.length,328185);
 for(const [status,n] of Object.entries({unreliable_value:13850,break_in_series:2591,source_record:311744}))assert.equal(rr.filter(x=>x.status===status).length,n);
 assert.equal(counts.ilostat_census_1951_1971,480);
 const keys=new Set();
 for(const x of m.collections){
  const c=cs.find(v=>v.id===x.id);
  assert.ok(c);assert.equal(c.count,x.rows);
  const bytes=fs.readFileSync(path.join(root,c.path));
  assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"),x.sha256);
  const d=JSON.parse(bytes);
  assert.ok(d.rows.every(v=>v[0]!=="AA:1186"));
  for(const v of d.rows){const key=JSON.stringify(v.slice(0,6));assert.ok(!keys.has(key));keys.add(key);}
 }
 assert.equal(keys.size,328185);
 const pilot=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/ilostat_census_1951_1971.json"),"utf8"));
 assert.equal(Object.keys(pilot.metadata.note_classif).length,7);
 assert.equal(Object.keys(pilot.metadata.note_indicator).length,1);
 assert.ok(pilot.series.flatMap(s=>s.observations).some(x=>x.flag.includes("C6:1502")&&x.flag.includes("Including ages 40-44")));
 console.log("TB018 persistent ILO checksum, note, deduplication and flag QA PASS");
}
if(counts.elstat_refugees_1923_table_iv_p26_27_boeotia){
 assert.equal(counts.elstat_refugees_1923_table_iv_p26_27_boeotia,105);
 const d=JSON.parse(fs.readFileSync(path.join(root,"atlas-04/elstat_refugees_1923_table_iv_p26_27_boeotia.json"),"utf8"));
 assert.equal(d.counts.settlements,36);assert.equal(d.excluded.length,3);
 for(const [province,expected] of [["Θηβών",1494],["Λεβαδείας",576]]){
  assert.equal(d.series.filter(s=>s.dimensions.province===province&&s.dimensions.measure==="Σύνολο").reduce((n,s)=>n+s.observations[0].value,0),expected);
 }
 console.log("TB018 persistent refugee province reconciliation PASS");
}
if(fs.existsSync(path.join(root,"atlas-02/search-prefilter.json"))){
  require("node:child_process").execFileSync(process.execPath,[path.join(__dirname,"atlas_04_tb019_prefilter.cjs"),"--verify"],{stdio:"inherit"});
}

{
 const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
 const h=read("military-political-1941-1974.json"),g=read("atlas-03/geopolitics.json"),f=read("atlas-03/eurostat-fiscal.json"),p=read("atlas-05/press_europeana_greek_issues_094.json");
 const r=a.historical(h,"bog2006:bank",1967,1967);assert.ok(r.rows.some(x=>x.subject==="bog2006:zolotas"));assert.ok(r.rows.some(x=>x.subject==="bog2006:galanis"));assert.ok(r.rows.every(x=>x.status==="documented"&&x.source.startsWith("http")));
 assert.equal(a.yearRange("1944-02-30"),null);assert.equal(a.windowOf({start:"1944",end:"bad"}),null);assert.equal(a.windowOf({start:"1945",end:"1944"}),null);assert.deepEqual(a.windowOf({start:"1944",end:null}).range,[1944,1944]);
 const ge=a.geo(g,2015,2018);assert.ok(ge.some(x=>x.id==="esm-envelope"&&x.amount===86000000000));assert.ok(ge.some(x=>x.id==="esm-disbursed"&&x.amount===61900000000));
 const cmp=a.compare(f.series,1995,2025);assert.equal(cmp.rows.length,31);assert.equal(cmp.rows[0].values[0].value,100.4);assert.throws(()=>a.compare([f.series[0],{...f.series[1],unit:"EUR"}],1995,2025));
 assert.equal(a.compare([{...f.series[0],observations:[{year:2000,value:1},{year:2002,value:2}]},{...f.series[1],observations:[{year:2001,value:0}]}],2000,2002).rows[1].values[0].value,null);
 assert.ok(a.press(p,1821,1821).length>0);assert.equal(a.press(p,1941,1974).length,0);
 console.log("TB118_ATLAS06_ANALYSIS_CORE_PASS");
}

{
 const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),i=read("institutional-relation-graph.json"),g=read("atlas-03/geopolitics.json"),x=read("atlas-06/tb119-nato-context.json");
 assert.equal(i.nodes.length,31);assert.equal(i.edges.length,19);
 const n=a.institutional(i,"finance_maritime:nbg",1821,2026);assert.equal(n.rows.length,5);assert.ok(n.rows.some(r=>r.year===1928&&r.object==="finance_maritime:bog"));assert.ok(n.rows.every(r=>r.sources.length));
 const u=a.institutional(i,"development_finance:ate",1821,2026);assert.equal(u.rows.length,0);assert.equal(u.excluded.undated,2);
 assert.equal(a.institutional(i,"development_finance:ate",1821,2026,true).rows.length,2);
 assert.equal(a.geoEvidence(g,x,1974,1974,"military_command_withdrawal")[0].start,"1974-08-14");
 assert.equal(a.geoEvidence(g,x,1980,1980,"military_command_reintegration")[0].publication,"research_sidecar_not_indexed");
 assert.equal(g.records.length,75);
 console.log("TB119_INSTITUTION_GEO_EVIDENCE_PASS");
}

{
 const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
 const n=require("./test_atlas_06_tb121.cjs")(a,read("institutional-relation-graph.json"),read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"));assert.equal(n,23);console.log("TB121_ATLAS06_NETWORK_REGRESSION_PASS "+n);
}

{const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const n=require("./test_atlas_06_tb122.cjs")(a,read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"),read("atlas-05/tb112-elstat-edp-2026-10.json"),read("atlas-03/eurostat-fiscal.json"),read("atlas-06/tb122-fiscal-rules.json").rules);assert.equal(n,13);console.log("TB122_FISCAL_CONTEXT_PASS "+n);}

{const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const n=require("./test_atlas_06_tb123.cjs")(a,read("atlas-05/tb112-elstat-edp-2026-10.json").series,read("atlas-03/eurostat-fiscal.json").series);assert.equal(n,15);console.log("TB123_FISCAL_RATIO_PASS "+n);}

{const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const n=require("./test_atlas_06_tb124.cjs")(a,read("institutional-relation-graph.json"),read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"));assert.equal(n,9);console.log("TB124_INSTITUTION_TRACE_PASS "+n);}

{const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const n=require("./test_atlas_06_tb125.cjs")(a,read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"),read("atlas-06/tb125-source-audit.json"));assert.equal(n,14);console.log("TB125_GEO_SOURCE_REVIEW_PASS "+n);}

{const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const n=require("./test_atlas_06_tb126.cjs")(a,read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"),read("atlas-06/tb126-european-integration.json"),read("atlas-06/tb126-source-audit.json"));assert.equal(n,19);console.log("TB126_EU_INTEGRATION_PASS "+n);}

{const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const n=require("./test_atlas_06_tb127.cjs")(a,read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"),read("atlas-06/tb126-european-integration.json"),read("atlas-06/tb127-schengen-emu.json"),read("atlas-06/tb127-source-audit.json"));assert.equal(n,13);console.log("TB127_SCHENGEN_EMU_PASS "+n);}

{const a=require("../docs/atlas-06/analysis-core.js"),sc=require("../docs/atlas-02/search-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const c=reg.collections.find(c=>c.id==="geopolitics_europe_verified_tb128");const n=require("./test_atlas_06_tb128.cjs")(a,sc,read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"),read("atlas-06/tb126-european-integration.json"),read("atlas-06/tb127-schengen-emu.json"),read(c.path),c);assert.equal(n,17);console.log("TB128_VERIFIED_GEO_INDEX_PASS "+n);}

{const a=require("../docs/atlas-06/analysis-core.js"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));const o=read("atlas-02/sources-tb129.json"),c=reg.collections.find(c=>c.id==="geopolitics_europe_verified_tb128");const n=require("./test_atlas_06_tb129.cjs")(a,read("atlas-03/geopolitics.json"),read("atlas-06/tb119-nato-context.json"),read("atlas-06/tb126-european-integration.json"),read("atlas-06/tb127-schengen-emu.json"),read(c.path),read("atlas-06/tb129-monetary-institutions.json"),o,c);assert.equal(n,13);const oldIds=new Set(sources.entries.map(r=>r.id));assert.ok(o.entries.every(r=>!oldIds.has(r.id)));console.log("TB129_MONETARY_SOURCE_REGISTRY_PASS "+n);}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(c=>c.id==="geopolitics_europe_verified_tb128");const n=require("./test_atlas_06_tb130.cjs")(read("atlas-06/tb130-parliament-source-profile.json"),read(c.path),read("atlas-06/tb130-source-audit.json"),c,require("./atlas_06_tb130_parliament_profile.cjs"));assert.equal(n,19);console.log("TB130_PARLIAMENT_SOURCE_PROFILE_PASS "+n);}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(c=>c.id==="eia_oil_benchmarks_tb131"),o=read("atlas-02/sources-tb131.json");const n=require("./test_atlas_06_tb131.cjs")(read(c.path),read("atlas-06/tb131-source-audit.json"),c,o,require("../docs/atlas-02/search-core.js"),require("./atlas_06_tb131_oil.cjs"),require("../docs/atlas-06/analysis-core.js"));assert.equal(n,20);const ids=new Set([...sources.entries,...read("atlas-02/sources-tb129.json").entries].map(x=>x.id));assert.ok(o.entries.every(x=>!ids.has(x.id)));console.log("TB131_EIA_BENCHMARK_INDEX_PASS "+n);}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),a=read("atlas-06/tb132-energy-audit.json"),cs=a.parts.map(p=>reg.collections.find(c=>c.id===p.id)),o=read("atlas-02/sources-tb133.json");const n=require("./test_atlas_06_tb133.cjs")(a,cs.map(c=>read(c.path)),cs,o,require("../docs/atlas-02/search-core.js"),require("./atlas_06_tb132_energy.cjs"));assert.equal(n,70);const old=new Set([...sources.entries,...read("atlas-02/sources-tb129.json").entries,...read("atlas-02/sources-tb131.json").entries].map(x=>x.id));assert.ok(o.entries.every(e=>!old.has(e.id)));console.log("TB133_ENERGY_DAILY_WEEKLY_INDEX_PASS "+n);}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(c=>c.id==="pwt11_greece_fred_tb135"),o=read("atlas-02/sources-tb135.json");const n=require("./test_atlas_06_tb135.cjs")(read(c.path),read("atlas-06/tb135-pwt-source-audit.json"),c,o,require("../docs/atlas-02/search-core.js"),require("../docs/atlas-06/analysis-core.js"));assert.equal(n,16);console.log("TB135_PWT_PRECISION_INDEX_PASS "+n);}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(c=>c.id==="pwt11_greece_factors_tb136"),o=read("atlas-02/sources-tb136.json");const n=require("./test_atlas_06_tb136.cjs")(read(c.path),read("atlas-06/tb136-pwt-source-audit.json"),c,o,require("../docs/atlas-02/search-core.js"),require("../docs/atlas-06/analysis-core.js"),read("atlas-06/tb135-pwt-fred-greece.json"));assert.equal(n,20);console.log("TB136_PWT_FACTOR_INDEX_PASS "+n);}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),cs=["unga_greece_recorded_votes_tb137","unga_roll_calls_tb137","pwt11_greece_additional_tb137"].map(id=>reg.collections.find(c=>c.id===id));const n=require("./test_atlas_06_tb137.cjs")(...cs.map(c=>read(c.path)),read("atlas-06/tb137-pwt-audit.json"),cs,require("../docs/atlas-02/search-core.js"),read("atlas-02/sources-tb137.json"),[...read("atlas-06/tb135-pwt-fred-greece.json").series,...read("atlas-06/tb136-pwt-factors-greece.json").series]);assert.equal(n,16);console.log("TB137_UNGA_PWT_INDEX_PASS "+n);require("node:child_process").execFileSync("python3",[path.join(__dirname,"atlas_06_tb137_unga_verify.py")],{stdio:"inherit"});}

{const n=require("./test_atlas_06_tb138_unga.cjs")(root);assert.ok(n>=28);console.log("TB138_UNGA_ANALYSIS_PASS "+n);require("node:child_process").execFileSync("python3",[path.join(__dirname,"atlas_06_tb138_unga_matrix_verify.py")],{stdio:"inherit"});}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),cs=["unga_topic_associations_tb138","pwt11_greece_consumption_tb138"].map(id=>reg.collections.find(c=>c.id===id));const n=require("./test_atlas_06_tb138_index.cjs")(...cs.map(c=>read(c.path)),read("atlas-06/tb137-unga-roll-calls.json"),read("atlas-06/tb138-unga-topics.json"),read("atlas-06/tb138-pwt-audit.json"),cs,require("../docs/atlas-02/search-core.js"),read("atlas-02/sources-tb138.json"),[...read("atlas-06/tb135-pwt-fred-greece.json").series,...read("atlas-06/tb136-pwt-factors-greece.json").series,...read("atlas-06/tb137-pwt-greece.json").series]);assert.equal(n,16);console.log("TB138_UNGA_TOPIC_PWT_INDEX_PASS "+n);}

{const n=require("./test_atlas_06_tb139_context.cjs")(root);assert.equal(n,30);console.log("TB139_UNGA_CONTEXT_PWT_AUDIT_PASS "+n);}

{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(c=>c.id==="pwt11_greece_xlsx_tb139"),n=require("./test_atlas_06_tb139_pwt.cjs")(read(c.path),read("atlas-06/tb139-pwt-xlsx-audit.json"),read("../research/pwt/tb139-xlsx-greece-cells.json"),read("../research/pwt/tb139-alternate-greece.json"),[...read("atlas-06/tb135-pwt-fred-greece.json").series,...read("atlas-06/tb136-pwt-factors-greece.json").series,...read("atlas-06/tb137-pwt-greece.json").series,...read("atlas-06/tb138-pwt-consumption.json").series],c,read("atlas-02/sources-tb139.json"),require("../docs/atlas-02/search-core.js"));assert.equal(n,31);console.log("TB139_PWT_XLSX_INDEX_PASS "+n);}

{const n=require("./test_atlas_06_tb141_pwt_history.cjs")(root);assert.equal(n,5167);console.log("TB141_PWT_HISTORY_REPLAY_PASS "+n);}

{const n=require("./test_atlas_06_tb142_world.cjs")(root);assert.ok(n>165000);console.log("TB142_PWT_WORLD_CANDIDATE_PASS "+n);}

{const n=require("./test_atlas_06_tb143_dta.cjs")(root);assert.ok(n>153000);console.log("TB143_PWT_FULL_PRECISION_REPLAY_PASS "+n);}

{const {execFileSync}=require("node:child_process");const s=execFileSync(process.execPath,[path.join(__dirname,"atlas_06_tb145_pwt_access.cjs"),"verify"],{encoding:"utf8"});const d=JSON.parse(s);assert.equal(d.marker,"TB145_PWT_CANONICAL_ACCESS_PASS");assert.equal(d.n,418397);console.log(d.marker+" "+d.n);}
{const d=require("./test_atlas_06_tb146_world.cjs")(root);assert.equal(d.net,415420);console.log("TB146_PWT_WORLD_MOBILE_DATA_PASS "+JSON.stringify(d));}

require("node:child_process").execFileSync(process.execPath,[path.join(__dirname,"test_atlas_06_tb147_access.cjs")],{stdio:"inherit"});

for(const [file,args] of [["atlas_06_tb148_supplements.cjs",["selftest"]],["test_atlas_06_tb148_trade.cjs",[]]])require("node:child_process").execFileSync(process.execPath,[path.join(__dirname,file),...args],{stdio:"inherit"});

require("node:child_process").execFileSync(process.execPath,[path.join(__dirname,"test_atlas_06_tb149_institutions.cjs")],{stdio:"inherit"});

require("node:child_process").execFileSync(process.execPath,[path.join(__dirname,"test_atlas_06_tb150_finance.cjs")],{stdio:"inherit"});

require("node:child_process").execFileSync(process.execPath,[path.join(__dirname,"test_atlas_06_tb151_finance.cjs")],{stdio:"inherit"});

// TB155: distinct voting rights, dated snapshots and historical source coverage.
{const c=reg.collections.find(x=>x.id==="bis_historical_governance_tb155"),d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8")),r=d.records,v=r.filter(x=>x.votes!=null),s00=r.filter(x=>x.source==="profile2000"),s15=r.filter(x=>x.source==="report2015");assert.equal(r.length,142);assert.equal(v.length,33);assert.equal(v.reduce((a,x)=>a+x.votes,0),200000);assert.equal(v.filter(x=>x.predicate==="historical_reserved_vote_allocation").length,7);assert.equal(s00.length,49);assert.equal(s15.length,60);assert.ok(s00.every(x=>s15.some(y=>y.code===x.code)));assert.ok(s00.concat(s15).every(x=>x.status==="documented_snapshot_not_accession"&&x.end===null));assert.equal(v.find(x=>x.code==="GRC").start,"1930-06-25");assert.ok(v.some(x=>x.code==="DEU_HIST_REICHSBANK"));assert.ok(s15.some(x=>x.code==="SRB"));const a=adapt(c,d);assert.equal(a.length,142);assert.ok(a.every(x=>x.source.startsWith("https://www.bis.org/")));const o=JSON.parse(fs.readFileSync(path.join(root,"atlas-02/sources-tb155.json"),"utf8"));assert.equal(o.entries.length,4);assert.ok(o.entries.every(x=>x.collection===c.id&&x.rights));console.log("TB155_BIS_HISTORICAL_INDEX_PASS 142 33 49 60 200000");}

// TB156: two treaty schedules, no inference of actual membership or paid-in capital.
{const c=reg.collections.find(x=>x.id==="bretton_woods_schedules_tb156"),d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8")),r=d.records;assert.equal(r.length,90);assert.equal(r.filter(x=>x.amount!==null).length,88);assert.equal(new Set(r.map(x=>x.id)).size,90);for(const [org,total] of [["IMF",8800],["IBRD",9100]]){const a=r.filter(x=>x.object===org);assert.equal(a.length,45);assert.equal(a.reduce((s,x)=>s+Math.round((x.amount??0)*10),0)/10,total);assert.equal(a.find(x=>x.historical_code==="DNK").amount,null);assert.equal(a.find(x=>x.historical_code==="SUN_HIST").status,"documented_schedule_not_actual_membership");}assert.equal(r.find(x=>x.id==="BW1944:IMF:NOR").amount,50);assert.equal(r.find(x=>x.id==="BW1944:IMF:GRC").amount,40);assert.equal(r.find(x=>x.id==="BW1944:IBRD:GRC").amount,25);assert.ok(r.every(x=>x.raw===null?x.amount===null:Number(x.raw)===x.amount));assert.equal(adapt(c,d).length,90);console.log("TB156_BRETTON_WOODS_SCHEDULES_PASS 90 88 8800 9100");}

// TB157: replay source tables and distinguish stocks, flows and membership counts.
{const c=reg.collections.find(x=>x.id==="imf_quota_history_tb157"),d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8")),t=d.raw_tables,cent=x=>Math.round(Number(x??0)*100);assert.equal(t.aggregate.length,15);assert.equal(t.country.length,54);assert.equal(t.reviews.length,15);assert.equal(new Set(t.country.map(x=>x.code)).size,54);for(let i=1;i<t.aggregate.length;i++){const x=t.aggregate[i],p=t.aggregate[i-1];assert.equal(cent(x.proposed_quota)-cent(p.proposed_quota),cent(x.total_change));assert.equal(cent(x.new_member_quota)+cent(x.general_review)+cent(x.ad_hoc_other)-cent(x.withdrawals_or_successions_quota),cent(x.total_change));assert.equal(Number(p.members)+Number(x.new_members??0)-Number(x.withdrawals_or_successions_count??0),Number(x.members));}for(const x of t.reviews.filter(x=>x.equi!=="-"&&x.equi!=="variable"))assert.equal(cent(x.equi)+cent(x.selective)+cent(x.adhoc),cent(x.overall));assert.equal(t.country.find(x=>x.code==="GRC").raw,"1101.8");assert.equal(t.aggregate.at(-1).proposed_quota,"477023.60");assert.equal(t.reviews.at(-1).effective,"2016-01-26");assert.equal(d.audit.bis_1935.matched_rows,33);assert.equal(d.records.length,171);assert.equal(adapt(c,d).length,171);assert.equal(new Set(d.records.map(x=>x.id)).size,171);assert.ok(d.records.every(x=>x.raw==="-"?x.amount===null:Number(x.raw)===x.amount));console.log("TB157_IMF_QUOTA_HISTORY_PASS 171 15 54 15 33");}

// TB158: preserve textual source precision and projected reform semantics.
{const c=reg.collections.find(x=>x.id==="imf_voting_shares_tb158"),d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8")),r=d.raw_rows;assert.equal(r.length,84);assert.equal(new Set(r.map(x=>x.code)).size,84);assert.equal(d.records.length,664);assert.equal(r.flatMap(x=>x.raw).filter(x=>x==="--").length,8);for(const x of r){assert.equal(x.raw.length,8);for(const k of [2,3])assert.ok(Math.abs(Number(x.raw[k+4])-(Number(x.raw[k])*.94498+5.502/188))<.0012);for(let i=0;i<8;i++){const a=d.records.find(y=>y.id==="IMF2013:"+x.code+":"+i);if(x.raw[i]==="--")assert.equal(a,undefined);else{assert.equal(a.raw,x.raw[i]);assert.equal(a.amount,Number(x.raw[i]));if(i%4>=2)assert.equal(a.status,"projected_reform_share");}}}assert.equal(r.find(x=>x.code==="GRC").raw[7],"0.510");assert.equal(r.find(x=>x.code==="MDV").raw[0],"0.00384");assert.ok(!r.some(x=>x.code==="COD"));assert.equal(adapt(c,d).length,664);console.log("TB158_IMF_VOTING_SHARES_PASS 84 664 168 8");}

// TB159: nonoverlapping extension and cross-batch source precision.
{const c=reg.collections.find(x=>x.id==="imf_voting_shares_tb159"),d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8")),p=JSON.parse(fs.readFileSync(path.join(root,"atlas-06/tb158-imf-voting-shares.json"),"utf8")),r=[...p.raw_rows,...d.raw_rows],a=[...p.records,...d.records];assert.equal(d.raw_rows.length,103);assert.equal(d.records.length,824);assert.equal(new Set(r.map(x=>x.code)).size,187);assert.equal(new Set(a.map(x=>x.id)).size,1488);assert.ok(!r.some(x=>x.code==="COD"));assert.equal(d.audit.quarantine.code,"COD");for(const x of d.raw_rows){for(const k of [2,3])assert.ok(Math.abs(+x.raw[k+4]-(+x.raw[k]*.94498+5.502/188))<.0012);for(let i=0;i<8;i++){const q=d.records.find(y=>y.id==="IMF2013:"+x.code+":"+i);assert.equal(q.raw,x.raw[i]);assert.equal(q.amount,+x.raw[i]);}}for(let i=0;i<8;i++)assert.ok(Math.abs(r.reduce((s,x)=>s+Number(x.raw[i]==="--"?0:x.raw[i]),0)-d.audit.combined_column_sums[i])<1e-8);assert.equal(adapt(c,d).length,824);console.log("TB159_IMF_VOTING_EXTENSION_PASS 103 824 187 1488 206");}

// TB160: preserve effective dates and source units; do not merge agreed quota with actual quota.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_history_tb160"),d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8")),q=JSON.parse(fs.readFileSync(path.join(root,"atlas-06/tb157-imf-quota-history.json"),"utf8"));assert.equal(d.raw_rows.length,9);assert.equal(d.records.length,97);assert.equal(new Set(d.records.map(x=>x.id)).size,97);for(const g of d.raw_rows){for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,Number(r.raw));assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(d.crosswalk.length,6);for(const x of d.crosswalk){assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));}assert.equal(d.records.find(x=>x.id==="IMF-EFFECTIVE-QUOTA:COD:2002-06-12").amount,533000);assert.equal(d.records.find(x=>x.id==="IMF-EFFECTIVE-QUOTA:COD:2016-02-25").amount,1066000);assert.equal(d.audit.cod.status,"suspect_2013_extraction_retained_in_quarantine");assert.equal(d.audit.bis.matched_rows,33);assert.equal(adapt(c,d).length,97);console.log("TB160_IMF_EFFECTIVE_QUOTA_PASS 9 97 6 33");}

// TB161: distinct effective quota events and explicit links to prior source schedules.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb161"),d=JSON.parse(fs.readFileSync(path.join(root,c.path),"utf8")),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),p=read("atlas-06/tb160-imf-effective-quota-history.json"),q=read("atlas-06/tb157-imf-quota-history.json"),w=read("atlas-06/tb156-bretton-woods-schedules.json");assert.equal(d.raw_rows.length,10);assert.equal(d.records.length,106);assert.equal(new Set([...p.records,...d.records].map(x=>x.id)).size,203);assert.equal(new Set([...p.raw_rows,...d.raw_rows].map(x=>x.code)).size,19);for(const g of d.raw_rows)for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}assert.equal(d.crosswalk.length,6);for(const x of d.crosswalk)assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));assert.equal(d.initialLinks.length,6);for(const x of d.initialLinks)assert.equal(w.records.find(y=>y.id===x.schedule_id).amount*1000,d.records.find(y=>y.id===x.effective_id).amount);assert.equal(adapt(c,d).length,106);console.log("TB161_IMF_EFFECTIVE_EXTENSION_PASS 10 106 19 203 6 6");}

// TB162: historical quota observations, source precision, and discontinuous membership.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb162"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),d=read(c.path),p=read("atlas-06/tb160-imf-effective-quota-history.json"),e=read("atlas-06/tb161-imf-effective-quota-extension.json"),q=read("atlas-06/tb157-imf-quota-history.json"),w=read("atlas-06/tb156-bretton-woods-schedules.json"),h=read("atlas-06/tb153-financial-history.json");assert.equal(d.raw_rows.length,10);assert.equal(d.records.length,96);assert.equal(new Set([...p.records,...e.records,...d.records].map(x=>x.id)).size,299);assert.equal(new Set([...p.raw_rows,...e.raw_rows,...d.raw_rows].map(x=>x.code)).size,29);for(const g of d.raw_rows){assert.ok(h.imf.some(x=>x.code===g.code&&x.start===g.rows[0].date));for(const [i,r] of g.rows.entries()){assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(d.crosswalk.length,6);for(const x of d.crosswalk)assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));assert.equal(d.initialLinks.length,3);for(const x of d.initialLinks)assert.equal(w.records.find(y=>y.id===x.schedule_id).amount*1000,d.records.find(y=>y.id===x.effective_id).amount);const s=d.membershipDiscontinuities[0].spells;assert.equal(s[0].end_exclusive,"1950-03-14");assert.equal(s[1].start,"1986-06-12");assert.ok(d.records.filter(x=>x.code==="POL").every(x=>s.some(y=>y.id===x.membership_spell&&y.start<=x.start&&(!y.end_exclusive||x.start<y.end_exclusive))));assert.equal(adapt(c,d).length,96);console.log("TB162_IMF_EFFECTIVE_EXTENSION_PASS 10 96 29 299 6 3");}

// TB163: effective quotas, source precision, cross-batch uniqueness and withdrawal.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb163"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),d=read(c.path),prior=["tb160-imf-effective-quota-history.json","tb161-imf-effective-quota-extension.json","tb162-imf-effective-quota-extension.json"].map(x=>read("atlas-06/"+x)),q=read("atlas-06/tb157-imf-quota-history.json"),w=read("atlas-06/tb156-bretton-woods-schedules.json"),h=read("atlas-06/tb153-financial-history.json");assert.equal(d.raw_rows.length,8);assert.equal(d.records.length,100);assert.equal(new Set([...prior.flatMap(x=>x.records),...d.records].map(x=>x.id)).size,399);assert.equal(new Set([...prior.flatMap(x=>x.raw_rows),...d.raw_rows].map(x=>x.code)).size,37);for(const g of d.raw_rows){assert.ok(h.imf.some(x=>x.code===g.code&&x.start===g.rows[0].date));for(const [i,r] of g.rows.entries()){assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(d.crosswalk.length,1);for(const x of d.crosswalk)assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));assert.equal(d.initialLinks.length,5);for(const x of d.initialLinks)assert.equal(w.records.find(y=>y.id===x.schedule_id).amount*1000,d.records.find(y=>y.id===x.effective_id).amount);const s=d.membershipDiscontinuities[0].spells;assert.equal(s[0].end_exclusive,"1965-08-17");assert.equal(s[1].start,"1967-02-21");assert.ok(d.records.filter(x=>x.code==="IDN").every(x=>s.some(y=>y.id===x.membership_spell&&y.start<=x.start&&(!y.end_exclusive||x.start<y.end_exclusive))));assert.equal(adapt(c,d).length,100);console.log("TB163_IMF_EFFECTIVE_EXTENSION_PASS 8 100 37 399 1 5");}

// TB164: effective quotas, source precision, historical schedule links and coverage inventory.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb164"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),d=read(c.path),prior=["tb160-imf-effective-quota-history.json","tb161-imf-effective-quota-extension.json","tb162-imf-effective-quota-extension.json","tb163-imf-effective-quota-extension.json"].map(x=>read("atlas-06/"+x)),q=read("atlas-06/tb157-imf-quota-history.json"),w=read("atlas-06/tb156-bretton-woods-schedules.json"),h=read("atlas-06/tb153-financial-history.json"),v=read("atlas-06/tb164-imf-quota-coverage.json");assert.equal(d.raw_rows.length,10);assert.equal(d.records.length,105);assert.equal(new Set([...prior.flatMap(x=>x.records),...d.records].map(x=>x.id)).size,504);const codes=new Set([...prior.flatMap(x=>x.raw_rows),...d.raw_rows].map(x=>x.code));assert.equal(codes.size,47);for(const g of d.raw_rows){assert.ok(h.imf.some(x=>x.code===g.code&&x.start===g.rows[0].date));for(const [i,r] of g.rows.entries()){assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(d.crosswalk.length,4);for(const x of d.crosswalk)assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));assert.equal(d.initialLinks.length,3);for(const x of d.initialLinks)assert.equal(w.records.find(y=>y.id===x.schedule_id).amount*1000,d.records.find(y=>y.id===x.effective_id).amount);assert.equal(v.covered_count,47);assert.equal(v.observation_count,504);assert.equal(v.covered.reduce((s,x)=>s+x.count,0),504);assert.equal(v.covered.length+v.uncovered.length,v.roster_count);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,v.roster_count);assert.ok(v.covered.every(x=>codes.has(x.code)));assert.ok(v.uncovered.every(x=>!codes.has(x.code)));assert.equal(adapt(c,d).length,105);console.log("TB164_IMF_EFFECTIVE_EXTENSION_PASS 10 105 47 504 4 3");}

// TB165: effective quota histories and state succession without retroactive identity joins.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb165"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),d=read(c.path),prior=["tb160-imf-effective-quota-history.json","tb161-imf-effective-quota-extension.json","tb162-imf-effective-quota-extension.json","tb163-imf-effective-quota-extension.json","tb164-imf-effective-quota-extension.json"].map(x=>read("atlas-06/"+x)),q=read("atlas-06/tb157-imf-quota-history.json"),w=read("atlas-06/tb156-bretton-woods-schedules.json"),h=read("atlas-06/tb153-financial-history.json"),v=read("atlas-06/tb165-imf-quota-coverage.json");assert.equal(d.raw_rows.length,10);assert.equal(d.records.length,72);assert.equal(new Set([...prior.flatMap(x=>x.records),...d.records].map(x=>x.id)).size,576);const codes=new Set([...prior.flatMap(x=>x.raw_rows),...d.raw_rows].map(x=>x.code));assert.equal(codes.size,57);for(const g of d.raw_rows){assert.ok(h.imf.some(x=>x.code===g.code&&x.start===g.rows[0].date));for(const [i,r] of g.rows.entries()){assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(d.crosswalk.length,6);for(const x of d.crosswalk)assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));assert.equal(d.initialLinks.length,2);for(const x of d.initialLinks)assert.equal(w.records.find(y=>y.id===x.schedule_id).amount*1000,d.records.find(y=>y.id===x.effective_id).amount);assert.equal(d.succession.length,4);for(const s of d.succession){const x=d.records.find(y=>y.code===s.code&&y.start===s.date);assert.equal(x.event,"successor_quota_allocation");assert.equal(x.predecessor,s.predecessor);}assert.equal(v.covered_count,57);assert.equal(v.observation_count,576);assert.equal(v.uncovered_count,134);assert.equal(v.covered.reduce((s,x)=>s+x.count,0),576);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,v.roster_count);assert.ok(v.covered.every(x=>codes.has(x.code)));assert.ok(v.uncovered.every(x=>!codes.has(x.code)));assert.equal(adapt(c,d).length,72);console.log("TB165_IMF_EFFECTIVE_EXTENSION_PASS 10 72 57 576 6 2 4");}

// TB166: post-Soviet membership, source chronology and unmatched agreed quotas.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb166"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),d=read(c.path),prior=["tb160-imf-effective-quota-history.json","tb161-imf-effective-quota-extension.json","tb162-imf-effective-quota-extension.json","tb163-imf-effective-quota-extension.json","tb164-imf-effective-quota-extension.json","tb165-imf-effective-quota-extension.json"].map(x=>read("atlas-06/"+x)),q=read("atlas-06/tb157-imf-quota-history.json"),h=read("atlas-06/tb153-financial-history.json"),v=read("atlas-06/tb166-imf-quota-coverage.json");assert.equal(d.raw_rows.length,15);assert.equal(d.records.length,64);assert.equal(new Set([...prior.flatMap(x=>x.records),...d.records].map(x=>x.id)).size,640);const codes=new Set([...prior.flatMap(x=>x.raw_rows),...d.raw_rows].map(x=>x.code));assert.equal(codes.size,72);for(const g of d.raw_rows){assert.ok(h.imf.some(x=>x.code===g.code&&x.start===g.rows[0].date));for(const [i,r] of g.rows.entries()){assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,"SDR");}}assert.equal(d.crosswalk.length,4);for(const x of d.crosswalk)assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));assert.equal(d.unmatched.length,1);assert.equal(d.unmatched[0].code,"TKM");assert.ok(!d.records.some(x=>x.code==="TKM"&&x.amount===Number(d.unmatched[0].agreed_million_sdr)*1000));assert.equal(v.covered_count,72);assert.equal(v.observation_count,640);assert.equal(v.uncovered_count,119);assert.equal(v.covered.reduce((s,x)=>s+x.count,0),640);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,v.roster_count);assert.ok(v.covered.every(x=>codes.has(x.code)));assert.ok(v.uncovered.every(x=>!codes.has(x.code)));assert.equal(adapt(c,d).length,64);console.log("TB166_IMF_EFFECTIVE_EXTENSION_PASS 15 64 72 640 4 1");}

// TB167: effective quota histories and documentary consent evidence.
{const c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb167"),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),d=read(c.path),prior=["tb160-imf-effective-quota-history.json","tb161-imf-effective-quota-extension.json","tb162-imf-effective-quota-extension.json","tb163-imf-effective-quota-extension.json","tb164-imf-effective-quota-extension.json","tb165-imf-effective-quota-extension.json","tb166-imf-effective-quota-extension.json"].map(x=>read("atlas-06/"+x)),q=read("atlas-06/tb157-imf-quota-history.json"),h=read("atlas-06/tb153-financial-history.json"),v=read("atlas-06/tb167-imf-quota-coverage.json"),e=read("atlas-06/tb167-imf-consent-evidence.json");assert.equal(d.raw_rows.length,5);assert.equal(d.records.length,42);assert.equal(new Set([...prior.flatMap(x=>x.records),...d.records].map(x=>x.id)).size,682);const codes=new Set([...prior.flatMap(x=>x.raw_rows),...d.raw_rows].map(x=>x.code));assert.equal(codes.size,77);for(const g of d.raw_rows){assert.ok(h.imf.some(x=>x.code===g.code&&x.start===g.rows[0].date));for(const [i,r] of g.rows.entries()){assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(d.crosswalk.length,1);for(const x of d.crosswalk)assert.equal(Number(q.raw_tables.country.find(y=>y.code===x.code).raw)*1000,Number(d.records.find(y=>y.id===x.effective_id).raw));assert.equal(d.unmatched.length,1);assert.equal(d.unmatched[0].code,"BTN");assert.equal(e.consent.length,10);for(const date of ["2015-12-14","2016-03-22"]){const a=e.consent.filter(x=>x.as_of===date);assert.deepEqual(a.map(x=>x.code).sort(),["BHR","BTN","CRI","PLW","TKM"]);assert.ok(a.every(x=>x.consented===false&&x.resolution==="63-2"&&e.sources[x.source]));}for(const x of e.resolutions){assert.equal(q.raw_tables.country.find(y=>y.code===x.code).raw,x.agreed_million_sdr);const a=[...prior.flatMap(y=>y.records),...d.records].filter(y=>y.code===x.code);assert.ok(a.some(y=>y.start===x.effective_next_date&&y.raw===x.effective_next_thousand_sdr));assert.ok(!a.some(y=>y.amount===Number(x.agreed_million_sdr)*1000));}assert.equal(v.covered_count,77);assert.equal(v.observation_count,682);assert.equal(v.uncovered_count,114);assert.equal(v.covered.reduce((s,x)=>s+x.count,0),682);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,v.roster_count);assert.ok(v.covered.every(x=>codes.has(x.code)));assert.ok(v.uncovered.every(x=>!codes.has(x.code)));assert.equal(adapt(c,d).length,42);console.log("TB167_IMF_EFFECTIVE_EXTENSION_PASS 5 42 77 682 1 10 2");}

// TB168: effective quota coverage, nonconsent evidence and audited IDB voting weights.
{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb168"),d=read(c.path),prior=["tb160-imf-effective-quota-history.json","tb161-imf-effective-quota-extension.json","tb162-imf-effective-quota-extension.json","tb163-imf-effective-quota-extension.json","tb164-imf-effective-quota-extension.json","tb165-imf-effective-quota-extension.json","tb166-imf-effective-quota-extension.json","tb167-imf-effective-quota-extension.json"].map(x=>read("atlas-06/"+x)),q=read("atlas-06/tb157-imf-quota-history.json"),h=read("atlas-06/tb153-financial-history.json"),v=read("atlas-06/tb168-imf-quota-coverage.json"),e=read("atlas-06/tb167-imf-consent-evidence.json");assert.equal(d.raw_rows.length,10);assert.equal(d.records.length,104);assert.equal(new Set([...prior.flatMap(x=>x.records),...d.records].map(x=>x.id)).size,786);const codes=new Set([...prior.flatMap(x=>x.raw_rows),...d.raw_rows].map(x=>x.code));assert.equal(codes.size,87);for(const g of d.raw_rows){assert.ok(h.imf.some(x=>x.code===g.code&&x.start===g.rows[0].date));for(const [i,r] of g.rows.entries()){assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);if(i)assert.ok(r.date>g.rows[i-1].date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(d.crosswalk.length,0);assert.deepEqual(d.unmatched.map(x=>x.code).sort(),["BHR","CRI","PLW"]);for(const x of d.unmatched){assert.ok(e.consent.some(y=>y.code===x.code&&y.consented===false));assert.equal(q.raw_tables.country.find(y=>y.code===x.code).raw,x.agreed_million_sdr);assert.ok(!d.records.some(y=>y.code===x.code&&y.amount===Number(x.agreed_million_sdr)*1000));}assert.equal(v.covered_count,87);assert.equal(v.uncovered_count,104);assert.equal(v.observation_count,786);assert.equal(v.covered.reduce((s,x)=>s+x.count,0),786);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,v.roster_count);assert.ok(v.covered.every(x=>codes.has(x.code)));assert.ok(v.uncovered.every(x=>!codes.has(x.code)));assert.equal(adapt(c,d).length,104);const ci=reg.collections.find(x=>x.id==="idb_voting_2024_tb168"),b=read(ci.path);assert.equal(b.raw_rows.length,48);assert.equal(b.records.length,144);assert.equal(new Set(b.raw_rows.map(x=>x.code)).size,48);assert.equal(new Set(b.records.map(x=>x.id)).size,144);const total=(i,group)=>b.raw_rows.filter(x=>!group||x.group===group).reduce((s,x)=>s+Number(x.raw[i]),0);assert.equal(total(0),14170108);assert.equal(total(1),14176588);assert.equal(total(0,"regional_developing"),7086841);assert.equal(total(1,"regional_developing"),7090351);assert.equal(total(0,"nonregional"),2262564);assert.equal(total(1,"nonregional"),2265264);assert.ok(Math.abs(total(2)-100.001)<1e-8);const measures=["subscribed_voting_shares","number_of_votes","voting_power_percent"];for(const r of b.raw_rows){assert.equal(+r.raw[1],+r.raw[0]+135);assert.ok(Math.abs(+r.raw[2]-100*Number(r.raw[1])/14176588)<=.00051);for(const [i,m] of measures.entries()){const x=b.records.find(y=>y.id==="IDB:2024-12-31:"+r.code+":"+m);assert.equal(x.raw,r.raw[i]);assert.equal(x.amount,+r.raw[i]);assert.equal(x.start,"2024-12-31");}}assert.equal(adapt(ci,b).length,144);console.log("TB168_IMF_IDB_PASS 10 104 87 786 3 48 144 14170108 14176588");}

// TB169: historical IDB snapshots independently checked against each year's source totals.
{const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),prev=read("atlas-06/tb168-idb-voting-2024.json"),specs=[[2010,8367448,8373928,4184669,4188179,1335363,1338063],[2015,13009464,13015944,6506321,6509831,2077099,2079799],[2022,14170108,14176588,7086841,7090351,2262564,2265264]],all=[...prev.records];for(const [year,shares,votes,rs,rv,ns,nv] of specs){const c=reg.collections.find(x=>x.id==="idb_voting_"+year+"_tb169"),d=read(c.path);assert.equal(d.raw_rows.length,48);assert.equal(d.records.length,144);assert.equal(new Set(d.raw_rows.map(x=>x.code)).size,48);assert.deepEqual(d.raw_rows.map(x=>x.code),prev.raw_rows.map(x=>x.code));const sum=(i,g)=>d.raw_rows.filter(x=>!g||x.group===g).reduce((a,r)=>a+Number(r.raw[i]),0);assert.equal(sum(0),shares);assert.equal(sum(1),votes);assert.equal(sum(0,"regional_developing"),rs);assert.equal(sum(1,"regional_developing"),rv);assert.equal(sum(0,"nonregional"),ns);assert.equal(sum(1,"nonregional"),nv);for(const r of d.raw_rows){assert.equal(+r.raw[1],+r.raw[0]+135);assert.ok(Math.abs(+r.raw[2]-100*+r.raw[1]/votes)<=.00051);for(const [i,m] of ["subscribed_voting_shares","number_of_votes","voting_power_percent"].entries()){const x=d.records.find(y=>y.id==="IDB:"+year+"-12-31:"+r.code+":"+m);assert.equal(x.raw,r.raw[i]);assert.equal(x.amount,+r.raw[i]);assert.equal(x.start,year+"-12-31");}}if(year===2022)assert.deepEqual(d.raw_rows.map(x=>x.raw),prev.raw_rows.map(x=>x.raw));if(year===2010)assert.ok(d.audit.source_note.includes("334887"));assert.equal(adapt(c,d).length,144);all.push(...d.records);}assert.equal(all.length,576);assert.equal(new Set(all.map(x=>x.id)).size,576);console.log("TB169_IDB_HISTORY_PASS 3 48 432 576 144");}


 // TB170: three ADB point-in-time snapshots and effective IMF quotas.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),ac=reg.collections.find(x=>x.id==="adb_voting_history_tb170"),ic=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb170"),a=read(ac.path),m=read(ic.path),v=read("atlas-06/tb170-imf-quota-coverage.json"),prior=read("atlas-06/tb168-imf-quota-coverage.json");assert.equal(a.records.length,404);assert.equal(new Set(a.records.map(x=>x.id)).size,404);assert.ok(a.qa.every(x=>x.pass));for(const [year,n,totals] of [[2010,67,[71.361,71.417,28.639,28.583]],[2014,67,[63.480,65.112,36.520,34.888]],[2023,68,[63.390,65.124,36.610,34.876]]]){const rows=a.records.filter(x=>x.start===year+"-12-31"),codes=new Set(rows.map(x=>x.code));assert.equal(codes.size,n);assert.equal(rows.length,2*n);for(const code of codes){const c=rows.find(x=>x.code===code&&x.measure==="subscribed_capital_percent"),p=rows.find(x=>x.code===code&&x.measure==="voting_power_percent");assert.ok(c&&p);assert.ok(Math.abs(p.amount-.8*c.amount-20/n)<=.001);assert.ok(c.membership_year<=year);for(const x of [c,p]){assert.match(x.raw,/^\d+\.\d{3}$/);assert.equal(x.amount,+x.raw);assert.ok(a.sources[x.source]);}}let j=0;for(const g of ["regional","nonregional"])for(const measure of ["subscribed_capital_percent","voting_power_percent"]){const sub=rows.filter(x=>x.group===g&&x.measure===measure);assert.ok(Math.abs(sub.reduce((s,x)=>s+x.amount,0)-totals[j++])<=(sub.length+1)*.0005);}}assert.equal(a.records.find(x=>x.id==="ADB:2023-12-31:MHL:voting_power_percent").raw,"0.296");assert.equal(adapt(ac,a).length,404);assert.equal(m.records.length,13);assert.equal(new Set(m.records.map(x=>x.id)).size,13);assert.equal(m.raw_rows.length,3);for(const g of m.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);const x=m.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(v.covered_count,90);assert.equal(v.uncovered_count,101);assert.equal(v.observation_count,799);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),799);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(ic,m).length,13);const sc=read("atlas-02/sources-tb170.json");assert.equal(sc.entries.length,6);for(const x of sc.entries)assert.ok(reg.collections.some(c=>c.id===x.collection));console.log("TB170_ADB_IMF_HISTORY_PASS 404 3 13 90 799 101");}

 // TB171: absolute ADB figures independently reconcile with published percentages; IMF effective histories; quarantine AfDB.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),ac=reg.collections.find(x=>x.id==="adb_absolute_2023_tb171"),ic=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb171"),a=read(ac.path),m=read(ic.path),prev=read("atlas-06/tb170-adb-voting-history.json"),p=read("atlas-06/tb170-imf-quota-coverage.json"),v=read("atlas-06/tb171-imf-quota-coverage.json"),f=read("atlas-06/tb171-afdb-voting-candidate.json");assert.equal(a.raw_rows.length,68);assert.equal(a.records.length,136);assert.equal(new Set(a.records.map(x=>x.id)).size,136);assert.equal(a.raw_rows.reduce((s,x)=>s+Number(x.shares),0),10639083);assert.equal(a.raw_rows.reduce((s,x)=>s+Number(x.votes),0),13298835);for(const r of a.raw_rows){assert.equal(+r.votes-+r.shares,39114);for(const [metric,k,denom,percent] of [["subscribed_shares","shares",10639083,"subscribed_capital_percent"],["number_of_votes","votes",13298835,"voting_power_percent"]]){const x=a.records.find(y=>y.code===r.code&&y.measure===metric),y=prev.records.find(y=>y.code===r.code&&y.start==="2023-12-31"&&y.measure===percent);assert.equal(x.raw,r[k]);assert.equal(x.amount,+r[k]);assert.ok(Math.abs(y.amount-100*x.amount/denom)<=.00051);}}assert.equal(adapt(ac,a).length,136);assert.equal(m.records.length,14);assert.equal(m.raw_rows.length,2);assert.equal(new Set(m.records.map(x=>x.id)).size,14);for(const g of m.raw_rows){assert.ok(p.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);const x=m.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(v.covered_count,92);assert.equal(v.uncovered_count,99);assert.equal(v.observation_count,813);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),813);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(ic,m).length,14);assert.equal(f.raw_rows.length,81);assert.equal(f.status,"candidate_not_published");assert.equal(f.audit.calculated_regional_votes-f.audit.published_regional_votes,1);assert.equal(f.audit.rounding_matches,81);assert.ok(!reg.collections.some(c=>c.path.endsWith("tb171-afdb-voting-candidate.json")));const sc=read("atlas-02/sources-tb171.json");assert.equal(sc.entries.length,4);for(const x of sc.entries)assert.ok(reg.collections.some(c=>c.id===x.collection));console.log("TB171_ADB_ABSOLUTE_IMF_PASS 136 68 14 92 813 99 81 1");}


 // TB172: four additional source-local quota histories and coverage reconciliation.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb172"),d=read(c.path),v=read("atlas-06/tb172-imf-quota-coverage.json"),prior=read("atlas-06/tb171-imf-quota-coverage.json");assert.equal(d.records.length,34);assert.equal(new Set(d.records.map(x=>x.id)).size,34);assert.deepEqual(d.raw_rows.map(x=>x.code),["ARE","ATG","BDI","BEN"]);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(v.covered_count,96);assert.equal(v.uncovered_count,95);assert.equal(v.observation_count,847);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),847);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,34);assert.equal(read("atlas-06/tb172-afdb-source-discovery.json").status,"discovery_only_not_ingested");console.log("TB172_IMF_COVERAGE_PASS 4 34 96 847 95");}


 // TB173: seven source-local IMF histories, succession caveat and AfDB quarantine.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb173"),d=read(c.path),v=read("atlas-06/tb173-imf-quota-coverage.json"),prior=read("atlas-06/tb172-imf-quota-coverage.json"),a=read("atlas-06/tb173-afdb-may-voting-candidate.json");assert.equal(d.records.length,60);assert.equal(new Set(d.records.map(x=>x.id)).size,60);assert.deepEqual(d.raw_rows.map(x=>x.code),["BFA","BLZ","BHS","BIH","BRB","CAF","BOL"]);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.ok(d.audit.notes.BIH.includes("succession"));assert.equal(v.covered_count,103);assert.equal(v.uncovered_count,88);assert.equal(v.observation_count,907);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),907);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,60);assert.equal(a.status,"candidate_not_published");assert.equal(a.raw_rows.length,81);assert.equal(new Set(a.raw_rows.map(x=>x.code)).size,81);assert.equal(a.raw_rows.filter(x=>x.group==="regional").reduce((n,x)=>n+Number(x.votes),0)-a.audit.published_regional_votes,1);assert.equal(a.raw_rows.filter(x=>x.group==="nonregional").reduce((n,x)=>n+Number(x.votes),0),a.audit.published_nonregional_votes);assert.ok(!reg.collections.some(x=>x.origin_path?.endsWith("tb173-afdb-may-voting-candidate.json")));console.log("TB173_IMF_AFDB_QUARANTINE_PASS 7 60 103 907 88 81 1");}


 // TB174: eight additional source-local quota histories and bounded comparisons.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb174"),d=read(c.path),v=read("atlas-06/tb174-imf-quota-coverage.json"),prior=read("atlas-06/tb173-imf-quota-coverage.json"),a=read("atlas-06/tb174-imf-quota-comparison.json");assert.equal(d.records.length,80);assert.equal(new Set(d.records.map(x=>x.id)).size,80);assert.equal(d.raw_rows.length,8);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}const z=a.rows.find(x=>x.code===g.code);assert.deepEqual(z.pre,g.rows.filter(r=>r.date<"2016-01-01").at(-1));assert.deepEqual(z.post,g.rows.find(r=>r.date>="2016-01-01"));assert.ok(z.pre.date>="1972-01-01");assert.equal(z.ratio,+(+z.post.raw/+z.pre.raw).toFixed(6));assert.equal(z.source,d.sources[g.code]);}assert.equal(v.covered_count,111);assert.equal(v.uncovered_count,80);assert.equal(v.observation_count,987);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),987);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,80);assert.equal(a.status,"derived_not_registered");assert.ok(!reg.collections.some(x=>x.origin_path?.endsWith("tb174-imf-quota-comparison.json")));console.log("TB174_IMF_COMPARISON_PASS 8 80 111 987 80 8");}


 // TB175: ten additional source-local quota histories; distinguish missing effective increases from zero.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb175"),d=read(c.path),v=read("atlas-06/tb175-imf-quota-coverage.json"),prior=read("atlas-06/tb174-imf-quota-coverage.json"),a=read("atlas-06/tb175-imf-quota-comparison.json");assert.equal(d.records.length,86);assert.equal(new Set(d.records.map(x=>x.id)).size,86);assert.equal(d.raw_rows.length,10);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);assert.ok(r.date<=d.audit.source_cutoffs[g.code]);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}const z=a.rows.find(x=>x.code===g.code);assert.deepEqual(z.pre,g.rows.filter(r=>r.date<"2016-01-01").at(-1));assert.deepEqual(z.post,g.rows.find(r=>r.date>="2016-01-01")??null);assert.ok(z.pre.date>="1972-01-01");assert.equal(z.ratio,z.post?+(+z.post.raw/+z.pre.raw).toFixed(6):null);assert.equal(z.source,d.sources[g.code]);}assert.equal(a.rows.filter(x=>x.post).length,9);assert.equal(a.rows.find(x=>x.code==="ERI").ratio,null);assert.equal(a.rows.find(x=>x.code==="ERI").pre.raw,"15900");assert.equal(a.rows.find(x=>x.code==="FSM").post.date,"2020-11-25");assert.equal(v.covered_count,121);assert.equal(v.uncovered_count,70);assert.equal(v.observation_count,1073);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),1073);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,86);assert.equal(a.status,"derived_not_registered");assert.ok(!reg.collections.some(x=>x.origin_path?.endsWith("tb175-imf-quota-comparison.json")));console.log("TB175_IMF_CONSENT_AWARE_PASS 10 86 121 1073 70 9 1");}


 // TB176: six independent source histories and cross-check of live Worker returns.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb176"),d=read(c.path),v=read("atlas-06/tb176-imf-quota-coverage.json"),prior=read("atlas-06/tb175-imf-quota-coverage.json"),a=read("atlas-06/tb176-imf-quota-comparison.json");assert.equal(d.records.length,58);assert.equal(new Set(d.records.map(x=>x.id)).size,58);assert.equal(d.raw_rows.length,6);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);assert.ok(r.date<=d.audit.source_cutoffs[g.code]);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}const z=a.rows.find(x=>x.code===g.code);assert.deepEqual(z.pre,g.rows.filter(r=>r.date<"2016-01-01").at(-1));assert.deepEqual(z.post,g.rows.find(r=>r.date>="2016-01-01"));assert.equal(z.ratio,+(+z.post.raw/+z.pre.raw).toFixed(6));assert.equal(z.source,d.sources[g.code]);}assert.equal(v.covered_count,127);assert.equal(v.uncovered_count,64);assert.equal(v.observation_count,1131);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),1131);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,58);assert.equal(a.status,"derived_not_registered");for(const k of ["GRD","GTM"]){const z=d.audit.worker_crosscheck[k];assert.equal(z.status,"exact_row_match");assert.match(z.html_sha256,/^[a-f0-9]{64}$/);assert.equal(z.raw_html_transfer,"not acquired");}console.log("TB176_IMF_WORKER_CROSSCHECK_PASS 6 58 127 1131 64 2");}


 // TB177: five independently checked Worker source histories, preserve decreases and distinct dates.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb177"),d=read(c.path),v=read("atlas-06/tb177-imf-quota-coverage.json"),prior=read("atlas-06/tb176-imf-quota-coverage.json"),a=read("atlas-06/tb177-imf-quota-comparison.json");assert.equal(d.records.length,67);assert.equal(new Set(d.records.map(x=>x.id)).size,67);assert.equal(d.raw_rows.length,5);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);assert.ok(r.date<=d.audit.source_cutoffs[g.code]);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}const z=a.rows.find(x=>x.code===g.code);assert.deepEqual(z.pre,g.rows.filter(r=>r.date<"2016-01-01").at(-1));assert.deepEqual(z.post,g.rows.find(r=>r.date>="2016-01-01"));assert.equal(z.ratio,+(+z.post.raw/+z.pre.raw).toFixed(6));const w=d.audit.worker_crosscheck[g.code];assert.equal(w.status,"exact_row_match");assert.match(w.html_sha256,/^[a-f0-9]{64}$/);assert.equal(w.raw_html_transfer,"not acquired");}assert.equal(v.covered_count,132);assert.equal(v.uncovered_count,59);assert.equal(v.observation_count,1198);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),1198);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,67);assert.equal(d.records.find(x=>x.id==="IMF-EFFECTIVE-QUOTA:HND:1948-11-04").raw,"500");assert.equal(d.records.filter(x=>x.code==="IRQ"&&x.start.startsWith("2004-09")).length,2);assert.equal(read("atlas-06/tb177-ekt-campaign-diagnostic.json").worker_result.result.http_status,301);assert.equal(a.status,"derived_not_registered");console.log("TB177_IMF_WORKER_CROSSCHECK_PASS 5 67 132 1198 59 5");}


 // TB178: eight source-local histories; no fabricated pre-membership comparison.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb178"),d=read(c.path),v=read("atlas-06/tb178-imf-quota-coverage.json"),prior=read("atlas-06/tb177-imf-quota-coverage.json"),a=read("atlas-06/tb178-imf-quota-comparison.json");assert.equal(d.records.length,54);assert.equal(new Set(d.records.map(x=>x.id)).size,54);assert.equal(d.raw_rows.length,8);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);assert.ok(r.date<=d.audit.source_cutoffs[g.code]);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}const z=a.rows.find(x=>x.code===g.code);assert.deepEqual(z.pre,g.rows.filter(r=>r.date<"2016-01-01").at(-1)??null);assert.deepEqual(z.post,g.rows.find(r=>r.date>="2016-01-01")??null);assert.equal(z.ratio,z.pre&&z.post?+(+z.post.raw/+z.pre.raw).toFixed(6):null);assert.equal(z.source,d.sources[g.code]);}assert.equal(a.rows.find(x=>x.code==="LIE").ratio,null);assert.equal(a.rows.filter(x=>x.ratio!==null).length,7);assert.equal(v.covered_count,140);assert.equal(v.uncovered_count,51);assert.equal(v.observation_count,1252);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),1252);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,54);assert.equal(d.audit.worker_crosscheck.KHM.status,"exact_row_match");assert.match(d.audit.worker_crosscheck.KHM.html_sha256,/^[a-f0-9]{64}$/);assert.equal(a.status,"derived_not_registered");const e=read("atlas-06/tb178-ekt-alternative-discovery.json");assert.equal(e.records,0);assert.equal(e.alternate.requires_api_key,true);console.log("TB178_IMF_EKT_DISCOVERY_PASS 8 54 140 1252 51 1 7");}


 // TB179: six official quota histories and reconciliation of three previously registered series.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb179"),d=read(c.path),v=read("atlas-06/tb179-imf-quota-coverage.json"),prior=read("atlas-06/tb178-imf-quota-coverage.json"),a=read("atlas-06/tb179-imf-quota-comparison.json"),w=read("atlas-06/tb179-worker-reconciliation.json"),p=read("atlas-06/tb178-imf-effective-quota-extension.json");assert.equal(d.records.length,26);assert.equal(new Set(d.records.map(x=>x.id)).size,26);assert.equal(d.raw_rows.length,6);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);assert.ok(r.date<=d.audit.source_cutoffs[g.code]);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}const z=a.rows.find(x=>x.code===g.code);assert.deepEqual(z.pre,g.rows.filter(r=>r.date<"2016-01-01").at(-1));assert.deepEqual(z.post,g.rows.find(r=>r.date>="2016-01-01"));assert.equal(z.ratio,+(+z.post.raw/+z.pre.raw).toFixed(6));assert.equal(z.source,d.sources[g.code]);}assert.equal(a.rows.find(x=>x.code==="MHL").post.date,"2021-07-19");assert.equal(v.covered_count,146);assert.equal(v.uncovered_count,45);assert.equal(v.observation_count,1278);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),1278);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,26);assert.equal(a.status,"derived_not_registered");assert.equal(w.status,"crosschecked_not_new_observations");assert.equal(w.checks.length,3);assert.equal(w.checks.reduce((n,x)=>n+x.rows,0),15);for(const x of w.checks){assert.equal(x.status,"exact_row_match");assert.equal(x.rows,p.raw_rows.find(y=>y.code===x.code).rows.length);assert.equal(x.atlas_url.toLowerCase(),x.worker_url.toLowerCase());assert.match(x.html_sha256,/^[a-f0-9]{64}$/);assert.equal(x.raw_html_transfer,"not acquired");}console.log("TB179_IMF_RECONCILIATION_PASS 6 26 146 1278 45 3 15");}


 // TB180: eight official quota histories; effective dates are not review dates.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb180"),d=read(c.path),v=read("atlas-06/tb180-imf-quota-coverage.json"),prior=read("atlas-06/tb179-imf-quota-coverage.json"),a=read("atlas-06/tb180-imf-quota-comparison.json");assert.equal(d.records.length,83);assert.equal(new Set(d.records.map(x=>x.id)).size,83);assert.equal(d.raw_rows.length,8);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);assert.ok(r.date<=d.audit.source_cutoffs[g.code]);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}const z=a.rows.find(x=>x.code===g.code);assert.deepEqual(z.pre,g.rows.filter(r=>r.date<"2016-01-01").at(-1));assert.deepEqual(z.post,g.rows.find(r=>r.date>="2016-01-01"));assert.equal(z.ratio,+(+z.post.raw/+z.pre.raw).toFixed(6));assert.equal(z.source,d.sources[g.code]);}assert.equal(a.rows.find(x=>x.code==="PNG").post.date,"2019-12-09");assert.equal(v.covered_count,154);assert.equal(v.uncovered_count,37);assert.equal(v.observation_count,1361);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),1361);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,83);assert.equal(a.status,"derived_not_registered");console.log("TB180_IMF_EFFECTIVE_DATES_PASS 8 83 154 1361 37 8");}


 // TB181: quota history and explicitly provisional concentration, computed from pinned source transcriptions.
 {const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8")),c=reg.collections.find(x=>x.id==="imf_effective_quota_extension_tb181"),d=read(c.path),v=read("atlas-06/tb181-imf-quota-coverage.json"),prior=read("atlas-06/tb180-imf-quota-coverage.json"),a=read("atlas-06/tb181-imf-share-concentration.json");assert.equal(d.records.length,66);assert.equal(new Set(d.records.map(x=>x.id)).size,66);assert.equal(d.raw_rows.length,8);for(const g of d.raw_rows){assert.ok(prior.uncovered.some(x=>x.code===g.code&&x.membership_entry===g.rows[0].date));assert.ok(d.sources[g.code]);for(const [i,r] of g.rows.entries()){if(i)assert.ok(r.date>g.rows[i-1].date);assert.equal(new Date(r.date+"T00:00:00Z").toISOString().slice(0,10),r.date);assert.ok(r.date<=d.audit.source_cutoffs[g.code]);const x=d.records.find(y=>y.id==="IMF-EFFECTIVE-QUOTA:"+g.code+":"+r.date);assert.equal(x.raw,r.raw);assert.equal(x.amount,+r.raw);assert.equal(x.original_denomination,r.date<"1972-01-01"?"USD (per source footnote)":"SDR");}}assert.equal(v.covered_count,162);assert.equal(v.uncovered_count,29);assert.equal(v.observation_count,1427);assert.equal(v.covered.reduce((n,x)=>n+x.count,0),1427);assert.equal(new Set([...v.covered,...v.uncovered].map(x=>x.code)).size,191);assert.equal(adapt(c,d).length,66);const votes=a.inputs.flatMap(x=>read(x.path.replace(/^docs\//,"")).records);assert.equal(votes.length,1488);assert.equal(a.status,"derived_provisional_not_registered");assert.equal(a.groups.length,8);assert.equal(a.common_cohort.length,184);assert.ok(!a.common_cohort.includes("COD"));assert.equal(new Set(votes.map(x=>[x.predicate,x.phase,x.code].join(":"))).size,1488);const groups=a.groups.map(g=>votes.filter(x=>x.phase===g.phase&&x.predicate===g.predicate));const common=[...new Set(votes.map(x=>x.code))].filter(code=>groups.every(g=>g.some(x=>x.code===code))).sort();assert.deepEqual(common,a.common_cohort);const round=x=>+x.toFixed(8);for(const [i,g] of a.groups.entries()){assert.equal(g.phase_status,g.phase.startsWith("projected")?"source_projection":"source_historical_snapshot");for(const [rows,m] of [[groups[i],g.observed],[groups[i].filter(x=>common.includes(x.code)),g.common]]){const sum=rows.reduce((n,x)=>n+x.amount,0),sorted=rows.slice().sort((x,y)=>y.amount-x.amount||x.code.localeCompare(y.code));assert.equal(m.n,rows.length);assert.equal(m.observed_sum_percent,round(sum));assert.equal(m.unallocated_to_100_pp,round(100-sum));assert.equal(m.top5_reported_share,round(sorted.slice(0,5).reduce((n,x)=>n+x.amount,0)));assert.equal(m.top10_reported_share,round(sorted.slice(0,10).reduce((n,x)=>n+x.amount,0)));assert.equal(m.observed_hhi_renormalized,round(rows.reduce((n,x)=>n+(x.amount/sum*100)**2,0)));assert.deepEqual(m.top10,sorted.slice(0,10).map(x=>({code:x.code,amount:x.amount})));}}assert.equal(a.paired_changes.length,6);for(const p of a.paired_changes){assert.equal(p.n,184);assert.equal(p.status,p.to.startsWith("projected")?"scenario_difference":"historical_snapshot_difference");const rows=common.map(code=>({code,delta_pp:round(votes.find(x=>x.code===code&&x.predicate===p.predicate&&x.phase===p.to).amount-votes.find(x=>x.code===code&&x.predicate===p.predicate&&x.phase===p.from).amount)}));assert.deepEqual(p.largest_gains,rows.slice().sort((x,y)=>y.delta_pp-x.delta_pp||x.code.localeCompare(y.code)).slice(0,10));assert.deepEqual(p.largest_losses,rows.slice().sort((x,y)=>x.delta_pp-y.delta_pp||x.code.localeCompare(y.code)).slice(0,10));}assert.equal(a.source_retrieval.original_pdf,"unavailable");assert.equal(a.source_retrieval.alternate_pdf,"unavailable");console.log("TB181_IMF_CONCENTRATION_PASS 8 66 162 1427 29 1488 184 8 6");}
