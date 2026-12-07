/* Actual staged ILO corpus; no publishing, no production cache expansion. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const a=require('../docs/atlas-02/search-core.js'),base=process.argv[2],read=p=>JSON.parse(fs.readFileSync(p,'utf8')),sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const reg=read('docs/atlas-02/collections.json'),manifest=read(path.join(base,'manifest.json')),metadata=read(path.join(base,'metadata.json'));
assert.equal(sha(path.join(base,'metadata.json')),manifest.metadata_sha256);
const specs=reg.collections.map(c=>({c,file:path.join('docs',c.path),staged:false}));
for(const s of manifest.shards){
 if(s.source==='AA:1186')continue;
 const file=path.join(base,s.file);
 assert.equal(sha(file),s.sha256);assert.equal(fs.statSync(file).size,s.bytes);
 specs.push({c:{id:'staged_'+s.file.replace('.json',''),adapter:'ilostat_compact',domain:'social',count:s.rows,commit:'staged',origin_path:s.file,rights:'CC BY 4.0; ILO attribution, third-party exceptions'},file,staged:true});
}
const queries=[['NE.TRD.GNFS.ZS',{}],['Εθνικη Τραπεζα',{}],['BA:317',{}],['BB:319',{from:2020,to:2025}],['EAP_TEAP_SEX_AGE_NB',{}],['unreliable_value',{status:'unreliable_value'}],['break_in_series',{status:'break_in_series'}],['C6:1502',{}],['zzzz-no-match',{}]];
function load(s){
 const d=a.parse(fs.readFileSync(s.file,'utf8'),s.c.adapter);
 if(s.staged)d.metadata=metadata;
 const rows=a.adapt(s.c,d);assert.equal(rows.length,s.c.count);
 return {rows,d};
}
const fullCount=specs.reduce((n,x)=>n+x.c.count,0),stagedCount=specs.filter(x=>x.staged).reduce((n,x)=>n+x.c.count,0);
assert.equal(stagedCount,328185);assert.ok(fullCount>=493568);
let count=0,maxRows=0,maxStagedRows=0,stagedFlags={U:0,B:0,blank:0},stagedSourceCounts={},seen=new Set(),perQuery=queries.map(()=>({total:0,results:[]}));
global.gc();let startHeap=process.memoryUsage().heapUsed,peakHeap=startHeap,t=performance.now();
for(const s of specs){
 const {rows,d}=load(s);count+=rows.length;maxRows=Math.max(maxRows,rows.length);
 if(s.staged){
  maxStagedRows=Math.max(maxStagedRows,rows.length);
  d.rows.forEach((v,i)=>{
   const key=v.slice(0,6).join('|');assert.ok(!seen.has(key));seen.add(key);
   const flag=v[7];stagedFlags[flag||'blank']++;
   stagedSourceCounts[v[0]]=(stagedSourceCounts[v[0]]||0)+1;
   assert.equal(rows[i].status,flag==='U'?'unreliable_value':flag==='B'?'break_in_series':'source_record');
   assert.equal(rows[i].id,s.c.id+':'+v.slice(0,6).join(':'));
   assert.ok(rows[i].detail.startsWith(v[6]+' '));
  });
 }
 for(let i=0;i<queries.length;i++){
  const [q,o]=queries[i],p=a.searchPage(rows,q,{...o,limit:30}),agg=perQuery[i];agg.total+=p.total;
  agg.results.push(...p.results.slice(0,30-agg.results.length).map(x=>x.id));
 }
 peakHeap=Math.max(peakHeap,process.memoryUsage().heapUsed);
}
assert.equal(count,fullCount);assert.equal(seen.size,stagedCount);assert.deepEqual(stagedSourceCounts,{'BA:317':317557,'BB:319':10628});
const streamingMs=performance.now()-t;seen.clear();global.gc();
const heapBefore=process.memoryUsage().heapUsed,t2=performance.now(),resident=[];
for(const s of specs)resident.push(...load(s).rows);
global.gc();const residentHeap=process.memoryUsage().heapUsed-heapBefore,loadMs=performance.now()-t2;
let measures=[];
for(let i=0;i<queries.length;i++){
 const [q,o]=queries[i],t=performance.now(),p=a.searchPage(resident,q,{...o,limit:30}),ms=performance.now()-t;
 assert.deepEqual({total:p.total,results:p.results.map(x=>x.id)},perQuery[i]);
 measures.push({q,options:o,total:p.total,resident_ms:Math.round(ms)});
}
const result={published:fullCount-stagedCount,staged:stagedCount,total:fullCount,shards:specs.filter(x=>x.staged).length,maxRows,maxStagedRows,stagedFlags,stagedSourceCounts,streaming_all_nine_queries_ms:Math.round(streamingMs),streaming_peak_heap_delta_mib:Math.round((peakHeap-startHeap)/1048576),resident_heap_delta_mib:Math.round(residentHeap/1048576),resident_load_ms:Math.round(loadMs),measures,scope:'Node CI, sequential exact adapter, unpublished staged data; peak heap sampled, includes audit key Set; not device RAM'};
fs.mkdirSync('staged',{recursive:true});fs.writeFileSync('staged/benchmark.json',JSON.stringify(result,null,2));console.log('TB017_COMPACT_BENCHMARK',JSON.stringify(result));
