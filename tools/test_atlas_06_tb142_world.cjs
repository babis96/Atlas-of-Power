"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),crypto=require("node:crypto");
module.exports=function(root){
 const read=p=>JSON.parse(fs.readFileSync(path.join(root,"..",p),"utf8"));
 const m=read("research/pwt/tb142-world-aggregate-manifest.json"),e=read("research/pwt/tb142-world-conflicts.json"),inst=read(m.membership_source.path);
 let n=0;const ok=(b,msg)=>{assert.ok(b,msg);n++};const eq=(a,b)=>{assert.deepEqual(a,b);n++};
 const cols=["rgdpe","rgdpo","ccon","cda","cgdpe","cgdpo","cn","rgdpna","rconna","rdana","rnna"];
 eq(m.selected_columns,cols);eq(m.state,"quarantined_candidate_not_indexed");eq(m.parts.length,14);
 const rows=new Map(),loc=new Set(),countries=new Set();let values=0,blanks=0,negative=0;
 for(const p of m.parts){const d=read(p.path);eq(d.columns,["countrycode","year","csv_row",...cols]);eq(d.rows.length,p.rows);
 for(const a of d.rows){const key=a[0]+":"+a[1];ok(a.length===14&&/^[A-Z]{3}$/.test(a[0])&&Number.isInteger(a[1])&&a[1]>=1950&&a[1]<=2023&&Number.isInteger(a[2])&&a[2]>=2&&a[2]<=13694&&!rows.has(key)&&!loc.has(a[2]),"row identity");rows.set(key,a);loc.add(a[2]);countries.add(a[0]);for(const x of a.slice(3)){ok(typeof x==="string"&&(x===""||(/^[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$/.test(x)&&Number.isFinite(+x))),"raw cell");if(x==="")blanks++;else{values++;if(+x<0)negative++}}}}
 eq([rows.size,countries.size,values,blanks,negative],[13687,185,122832,27725,0]);eq([m.counts.retained_rows,m.counts.countries,m.counts.observations,m.counts.blank_cells,m.counts.negative_values],[rows.size,countries.size,values,blanks,negative]);
 eq(m.counts.source_rows,13693);eq(m.counts.unique_country_years,13690);eq(m.duplicates.length,3);eq(e.records.length,3);eq(e.source_blob,m.source.blob);
 for(let i=0;i<3;i++){const a=m.duplicates[i],b=e.records[i];eq(a.id,"ZWE:"+(2021+i));ok(m.conflicts.includes(a.id)&&!rows.has(a.id)&&!loc.has(a.first_row)&&!loc.has(a.duplicate_row),"quarantine");ok(b.id===a.id&&b.first_row===a.first_row&&b.duplicate_row===a.duplicate_row&&b.first_raw!==b.duplicate_raw&&b.first_raw.startsWith("ZWE,")&&b.duplicate_raw.startsWith("ZWE,"),"raw conflict");}
 const gr=["tb135-pwt-fred-greece","tb136-pwt-factors-greece","tb137-pwt-greece","tb138-pwt-consumption","tb139-pwt-xlsx-greece"].flatMap(s=>read("docs/atlas-06/"+s+".json").series).filter(s=>cols.includes(s.original_code));eq(gr.length,11);
 for(const s of gr){let max=0,count=0;for(const o of s.observations){const x=rows.get("GRC:"+o.year)[3+cols.indexOf(s.original_code)];ok(x!==""&&Math.abs(+x-o.value)<=0.500001,"Greek rounding check");max=Math.max(max,Math.abs(+x-o.value));count++;}const a=m.overlap_greece.find(x=>x.code===s.original_code);eq(a.compared,count);eq(a.max_abs_delta,max);eq(a.above_half_unit,0);}
 const raw=fs.readFileSync(path.join(root,"..",m.membership_source.path));eq(crypto.createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex"),m.membership_source.blob);
 const keys=new Set();eq(m.comparison.length,144);for(const r of m.comparison){const key=r.code+":"+r.year;ok(!keys.has(key)&&Object.hasOwn(m.country_map,r.code),"cohort identity");keys.add(key);const a=rows.get(key),b=rows.get(r.code+":2000"),v=a?.[10]||null,w=b?.[10]||null;eq(r.gdp_national_raw,v);eq(r.base_2000_raw,w);eq(r.source_row,a?.[2]??null);eq(r.real_gdp_index_2000,v&&w&&+w>0?100*(+v)/(+w):null);const date=r.year+"-12-31";eq(r.membership_edges,r.year<=2020?inst.records.filter(e=>e.entity[0]===m.country_map[r.code]&&e.start<=date&&(!e.end_exclusive||date<e.end_exclusive)).map(e=>e.id):null)}
 return n;
};
