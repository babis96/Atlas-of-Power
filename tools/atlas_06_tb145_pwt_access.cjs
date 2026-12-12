"use strict";
// TB145: canonical read-only PWT analytical access, separate from legacy global search.
// Never sum legacy Greece entries and canonical observations. Mirror bytes remain pinned.
const PRIOR=["tb135-pwt-fred-greece","tb136-pwt-factors-greece","tb137-pwt-greece","tb138-pwt-consumption","tb139-pwt-xlsx-greece"];
const PERIODS=[[1950,1973],[1973,1989],[1989,2000],[2000,2008],[2008,2013],[2013,2019],[2019,2023]];
const SOURCE="https://doi.org/10.34894/FABVLR";
const RIGHTS="CC BY 4.0; Feenstra, Inklaar and Timmer; GGDC, Penn World Table 11.0";
function build(panel,legacy,legend,context,codeMap){
 const requireOk=(ok,msg)=>{if(!ok)throw Error(msg)};
 const known=new Set(panel.countries),cols=new Set(panel.cols),prior=new Map(),definitions=new Map(legend.map(x=>[x.cells.A,x.cells.B]));
 requireOk(panel.rows.size===13690&&known.size===185&&cols.size===42,"panel dimensions");
 for(const s of legacy.flatMap(x=>x.series))for(const o of s.observations){
  const key="GRC:"+o.year+":"+s.original_code,v=panel.rows.get("GRC:"+o.year)?.[s.original_code];
  requireOk(!prior.has(key)&&cols.has(s.original_code)&&Number.isFinite(v)&&Number.isFinite(o.value)&&Math.abs(v-o.value)<=1e-6*Math.max(1,Math.abs(v)),"legacy reconciliation "+key);
  prior.set(key,{indicator:s.indicator,raw:o.raw,value:o.value,source:s.source,source_cell:o.source_cell??null});
 }
 requireOk(prior.size===2977,"legacy size");
 let present=0,missing=0;
 for(const [key,r] of panel.rows)for(const c of cols){requireOk(typeof definitions.get(c)==="string"&&definitions.get(c).length>0,"definition "+c);if(r[c]===null)missing++;else{requireOk(Number.isFinite(r[c]),"numeric cell");present++}}
 requireOk(present===418397&&missing===156583,"cell counts");
 const flags=Object.keys(panel.rows.values().next().value).filter(c=>c.startsWith("i_"));
 function observation(code,year,variable){
  requireOk(known.has(code)&&Number.isInteger(year)&&year>=1950&&year<=2023&&cols.has(variable),"invalid selection");
  const r=panel.rows.get(code+":"+year),key=code+":"+year+":"+variable;
  return {id:"PWT11:"+key,code,year,variable,definition:definitions.get(variable),value:r[variable],state:r[variable]===null?"missing":"reported_value",country:r.country,currency_unit:r.currency_unit,flags:Object.fromEntries(flags.map(f=>[f,r[f]])),source:SOURCE,rights:RIGHTS,source_status:"pinned DTA mirror; official remote checksum unresolved",legacy:prior.get(key)??null};
 }
 function* series(code,variable,includeMissing=false){
  for(let y=1950;y<=2023;y++){const o=observation(code,y,variable);if(includeMissing||o.value!==null)yield o}
 }
 function membership(code,y){
  const iso=codeMap[code];if(!iso||y>2020)return null;
  const date=y+"-12-31";return context.records.filter(e=>e.entity[0]===iso&&e.start<=date&&(!e.end_exclusive||date<e.end_exclusive)).map(e=>e.id);
 }
 function profile(code,y){
  requireOk(known.has(code)&&Number.isInteger(y)&&y>=1950&&y<=2023,"invalid profile");
  const r=panel.rows.get(code+":"+y),base=panel.rows.get(code+":2000");
  const ratio=(n,d)=>n!==null&&d>0?n/d:null;
  return {code,year:y,gdp_index_2000:ratio(r.rgdpna,base.rgdpna)===null?null:100*ratio(r.rgdpna,base.rgdpna),output_ppp_per_person:ratio(r.rgdpo,r.pop),output_ppp_per_worker:ratio(r.rgdpo,r.emp),membership_edges:membership(code,y)};
 }
 function compare(code){
  requireOk(known.has(code),"invalid economy");
  return PERIODS.map(([start,end])=>{const a=panel.rows.get(code+":"+start),b=panel.rows.get(code+":"+end);
   return {code,start,end,real_gdp_cagr:a.rgdpna>0&&b.rgdpna>0?(Math.pow(b.rgdpna/a.rgdpna,1/(end-start))-1)*100:null,first:profile(code,start),last:profile(code,end),membership_scope:"selected treaty edges only, year-end through 2020; null=unmapped/outside scope, []=no mapped edge, not proof of nonmembership; no causal inference"}});
 }
 return {observation,series,profile,compare,summary:{present,missing,legacy_aliases:prior.size,net_new_relative_to_legacy_pwt:present-prior.size,countries:[...known],variables:[...cols]}};
}
function load(root){
 const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
 const raw=p=>fs.readFileSync(path.join(root,p)),read=p=>JSON.parse(raw(p)),sha=(a,b)=>crypto.createHash(a).update(b).digest("hex"),blob=b=>sha("sha1",Buffer.concat([Buffer.from("blob "+b.length+"\0"),b]));
 const m=read("research/pwt/tb143-dta-manifest.json"),p=read("research/pwt/tb143-comparative-profiles.json");
 const bytes=Buffer.concat(m.parts.map(q=>{const b=raw(q.path);if(b.length!==q.bytes||blob(b)!==q.blob)throw Error("part mismatch");return b}));
 if(bytes.length!==3739965||sha("sha256",bytes)!=="2a0d214958dd46ad6cb9966f5dfa2fc8ad546475c79ed70564caf7383777aaa1"||blob(bytes)!==m.source.git_blob)throw Error("source digest");
 const context=raw(p.membership_source.path);if(blob(context)!==p.membership_source.blob)throw Error("membership source digest");
 return build(require("./atlas_06_tb143_dta.cjs").parseDta(bytes),PRIOR.map(x=>read("docs/atlas-06/"+x+".json")),read("research/pwt/tb139-xlsx-greece-cells.json").legend,JSON.parse(context),p.country_map);
}
function verify(api){
 let n=0,missing=0,legacy=0;const ids=new Set();
 for(const c of api.summary.countries)for(const v of api.summary.variables)for(const o of api.series(c,v,true)){
  if(ids.has(o.id))throw Error("duplicate "+o.id);ids.add(o.id);
  if(o.value===null)missing++;else n++;
  if(o.legacy)legacy++;
 }
 if(n!==418397||missing!==156583||legacy!==2977||ids.size!==574980)throw Error("replay totals");
 let periods=0;for(const c of api.summary.countries)for(const p of api.compare(c)){if(p.real_gdp_cagr!==null&&!Number.isFinite(p.real_gdp_cagr))throw Error("growth");periods++}
 if(periods!==1295||api.profile("GRC",1951).membership_edges.length!==0||!api.profile("GRC",1952).membership_edges.includes("NATO:GR")||api.profile("GRC",2023).membership_edges!==null)throw Error("context");
 return {marker:"TB145_PWT_CANONICAL_ACCESS_PASS",n,missing,legacy,periods,unique_ids:ids.size};
}
module.exports={build,load,verify};
if(require.main===module){
 const path=require("node:path"),api=load(path.join(__dirname,"..")),[cmd,c,v]=process.argv.slice(2);
 let out;if(cmd==="verify")out=verify(api);else if(cmd==="summary")out=api.summary;else if(cmd==="series"&&c&&v)out=[...api.series(c,v)];else if(cmd==="compare"&&c)out=api.compare(c);else throw Error("usage: summary | verify | series COUNTRY VARIABLE | compare COUNTRY");
 console.log(JSON.stringify(out,null,2));
}
