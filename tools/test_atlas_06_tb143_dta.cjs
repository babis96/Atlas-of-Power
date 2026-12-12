"use strict";
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict"),crypto=require("node:crypto");
const {parseDta,comparisons}=require("./atlas_06_tb143_dta.cjs");
module.exports=function(root){
 const raw=p=>fs.readFileSync(path.join(root,"..",p)),read=p=>JSON.parse(raw(p)),sha=(algo,b)=>crypto.createHash(algo).update(b).digest("hex");
 const blob=b=>sha("sha1",Buffer.concat([Buffer.from("blob "+b.length+"\0"),b]));
 const m=read("research/pwt/tb143-dta-manifest.json"),d=read("research/pwt/tb143-comparative-profiles.json");
 let n=0;const eq=(a,b)=>{assert.deepEqual(a,b);n++};const ok=(b,msg)=>{assert.ok(b,msg);n++};
 eq(m.state,"full_precision_mirror_candidate_not_indexed");eq(d.state,"derived_candidate_not_indexed");eq(m.parts.length,8);
 const chunks=m.parts.map(p=>{const b=raw(p.path);eq(b.length,p.bytes);eq(blob(b),p.blob);return b});const bytes=Buffer.concat(chunks);
 eq(bytes.length,m.source.bytes);eq(sha("sha256",bytes),m.source.sha256);eq(blob(bytes),m.source.git_blob);eq(m.source.sha256,"2a0d214958dd46ad6cb9966f5dfa2fc8ad546475c79ed70564caf7383777aaa1");
 const p=parseDta(bytes);eq([p.rows.size,p.countries.length,p.cols.length],[13690,185,42]);
 eq(p.stats,d.stats);eq(p.cols,d.columns);
 eq(Object.values(p.stats).reduce((a,s)=>a+s.present,0),418397);eq(Object.values(p.stats).reduce((a,s)=>a+s.missing,0),156583);
 for(const z of m.zimbabwe){const r=p.rows.get("ZWE:"+z.year);for(const k of ["rgdpo","rgdpna","pop","emp"])eq(r[k],z[k]);}
 const old=read("research/pwt/tb142-world-aggregate-manifest.json"),conf=read("research/pwt/tb142-world-conflicts.json");
 eq(conf.records.length,3);for(const e of conf.records){const row=p.rows.get(e.id),first=e.first_raw.split(","),second=e.duplicate_raw.split(",");for(const k of old.selected_columns){const j=p.names.indexOf(k);ok(Math.abs(row[k]-Number(first[j]))<=0.500001,"Zimbabwe first occurrence");}ok(Math.abs(row.rgdpo-Number(second[5]))>0.5,"conflicting second occurrence");}
 let cells=0,blanks=0;for(const f of old.parts){const part=read(f.path);for(const row of part.rows){const r=p.rows.get(row[0]+":"+row[1]);for(let j=3;j<row.length;j++){const v=r[part.columns[j]],x=row[j];if(x===""){eq(v,null);blanks++;}else{ok(v!==null&&Math.abs(Number(x)-v)<=0.500001,"rounded mirror");cells++;}}}}eq(cells,122832);eq(blanks,27725);
 const paths=["tb135-pwt-fred-greece","tb136-pwt-factors-greece","tb137-pwt-greece","tb138-pwt-consumption","tb139-pwt-xlsx-greece"];
 let greek=0,exact=0;for(const s of paths.flatMap(x=>read("docs/atlas-06/"+x+".json").series)){for(const o of s.observations){const x=p.rows.get("GRC:"+o.year)[s.original_code];ok(x!==null&&x!==undefined&&Math.abs(x-o.value)<=1e-6*Math.max(1,Math.abs(x)),"Greek prior series");greek++;if(x===o.value)exact++;}}eq(greek,2977);eq(exact,1118);
 const inst=read(d.membership_source.path);eq(blob(raw(d.membership_source.path)),d.membership_source.blob);eq(d.country_map,old.country_map);eq(d.rows,comparisons(p,d.country_map,inst));
 eq(d.rows.length,1332);eq(d.rows.filter(x=>x.real_gdp_index_2000!==null).length,1041);eq(d.rows.filter(x=>x.output_ppp_per_person!==null).length,1041);eq(d.rows.filter(x=>x.output_ppp_per_worker!==null).length,1041);eq(d.rows.filter(x=>x.membership_edges?.length).length,629);
 const bad=Buffer.from(bytes);bad[0]=0;assert.throws(()=>parseDta(bad));n++;
 return n;
};
