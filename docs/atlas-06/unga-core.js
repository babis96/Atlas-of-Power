/* Source-local UNGA vote comparisons. Missing != abstention; agreement != alliance. */
(function(root,factory){const api=factory();if(typeof module==="object"&&module.exports)module.exports=api;else root.AtlasUNGA=api})(globalThis,function(){
"use strict";
const key=e=>JSON.stringify([e.code,e.name]);
function create(manifest,rollDoc,topicDoc,shards){
 if(manifest.schema!==1||rollDoc.source?.commit!==manifest.upstream_commit||rollDoc.source?.blob!==manifest.roll_blob||topicDoc.source?.commit!==manifest.upstream_commit||topicDoc.source?.blob!==manifest.topic_blob||rollDoc.count!==manifest.roll_calls||topicDoc.count!==manifest.topic_rows||shards.length!==manifest.shards.length)throw Error("Invalid pinned manifest");
 const rolls=rollDoc.rows.map(([id,date,res])=>({id,date,res,year:Number(date.slice(0,4))}));
 const ri=new Map(rolls.map((r,i)=>[r.id,i]));
 if(ri.size!==manifest.roll_calls||rolls.some(r=>!Number.isSafeInteger(r.id)||!/^\d{4}-\d{2}-\d{2}$/.test(r.date)||!Number.isFinite(Date.parse(r.date))||typeof r.res!=="string"))throw Error("Invalid roll calls");
 const entities=new Map(),topics=new Map(),topicPairs=new Set();let total=0;
 shards.forEach((s,j)=>{
  if(s.schema!==1||s.roll_count!==rolls.length||s.entities.length!==manifest.shards[j].entities)throw Error("Invalid shard");
  let count=0;for(const e of s.entities){
   if((e.code!==null&&typeof e.code!=="string")||typeof e.name!=="string"||!e.name||typeof e.votes!=="string"||e.votes.length!==rolls.length||/[^0123]/.test(e.votes)||entities.has(key(e)))throw Error("Invalid entity");
   const n=e.votes.length-(e.votes.match(/0/g)||[]).length;
   if(e.count!==n)throw Error("Invalid vote count");
   entities.set(key(e),Object.freeze({...e,id:key(e)}));count+=n;
  }
  if(count!==manifest.shards[j].count)throw Error("Invalid shard count");total+=count;
 });
 if(total!==manifest.source_rows||entities.size!==manifest.entities)throw Error("Invalid source totals");
 for(const [id,code,label] of topicDoc.rows){
  const k=JSON.stringify([id,code]);if(topicPairs.has(k)||!ri.has(id)||typeof code!=="string"||!code||typeof label!=="string"||!label)throw Error("Invalid topic record");topicPairs.add(k);
  if(!topics.has(code))topics.set(code,{code,label,indices:new Set()});
  const t=topics.get(code);if(t.label!==label)throw Error("Conflicting topic label");t.indices.add(ri.get(id));
 }
 if(topicPairs.size!==manifest.topic_rows)throw Error("Invalid topic totals");
 function filter(a,b,topic=""){
  if(!Number.isInteger(a)||!Number.isInteger(b)||a<1946||b>2020||a>b)throw Error("Invalid year range");
  if(topic!==""&&!topics.has(topic))throw Error("Unknown topic");
  const t=topics.get(topic),out=[];
  for(let i=0;i<rolls.length;i++)if(rolls[i].year>=a&&rolls[i].year<=b&&(!t||t.indices.has(i)))out.push(i);
  return out;
 }
 function get(id){const e=entities.get(id);if(!e)throw Error("Unknown source entity");return e}
 function blank(){return {eligible:0,aRecorded:0,bRecorded:0,common:0,same:0,opposite:0,partial:0,matrix:[[0,0,0],[0,0,0],[0,0,0]]}}
 function add(s,x,y){s.eligible++;if(x)s.aRecorded++;if(y)s.bRecorded++;if(!x||!y)return;s.common++;s.matrix[x-1][y-1]++;if(x===y)s.same++;else if(Math.abs(x-y)===2)s.opposite++;else s.partial++}
 function finish(s){return {...s,agreement:s.common?s.same/s.common:null,ordinal:s.common?(s.same+0.5*s.partial)/s.common:null,interpretation:"descriptive_vote_similarity_not_alliance"}}
 function compare(a,b,from,to,topic=""){
  const x=get(a),y=get(b);if(a===b)throw Error("Choose distinct source entities");
  const indices=filter(from,to,topic),s=blank(),annual=new Map();
  for(const i of indices){const v=Number(x.votes[i]),w=Number(y.votes[i]),year=rolls[i].year;add(s,v,w);if(!annual.has(year))annual.set(year,blank());add(annual.get(year),v,w)}
  return {...finish(s),annual:[...annual].sort((a,b)=>a[0]-b[0]).map(([year,v])=>({year,...finish(v)}))};
 }
 function compareDates(a,b,from,to,topic=""){
  const valid=d=>typeof d==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d;
  if(!valid(from)||!valid(to)||from<"1946-01-01"||to>"2021-01-01"||from>=to)throw Error("Invalid date range");
  const x=get(a),y=get(b);if(a===b)throw Error("Choose distinct source entities");
  if(topic!==""&&!topics.has(topic))throw Error("Unknown topic");
  const t=topics.get(topic),s=blank();
  for(let i=0;i<rolls.length;i++){const d=rolls[i].date;if(d>=from&&d<to&&(!t||t.indices.has(i)))add(s,Number(x.votes[i]),Number(y.votes[i]))}
  return finish(s);
 }
 function rank(a,from,to,topic="",minimum=30){
  const x=get(a);if(!Number.isInteger(minimum)||minimum<1)throw Error("Invalid minimum overlap");
  const indices=filter(from,to,topic),out=[];
  for(const y of entities.values()){if(y.id===a)continue;const s=blank();for(const i of indices)add(s,Number(x.votes[i]),Number(y.votes[i]));if(s.common>=minimum)out.push({id:y.id,name:y.name,code:y.code,...finish(s)})}
  return out.sort((a,b)=>b.agreement-a.agreement||b.common-a.common||(a.id<b.id?-1:a.id>b.id?1:0));
 }
 function evidence(a,b,from,to,topic="",offset=0,limit=25,kind="all"){
  const x=get(a),y=get(b);if(a===b||!Number.isInteger(offset)||offset<0||!Number.isInteger(limit)||limit<1||limit>100||!["all","same","opposite","partial"].includes(kind))throw Error("Invalid evidence selection");
  let total=0;const rows=[];
  for(const i of filter(from,to,topic)){const v=Number(x.votes[i]),w=Number(y.votes[i]);if(!v||!w)continue;const relation=v===w?"same":Math.abs(v-w)===2?"opposite":"partial";if(kind!=="all"&&kind!==relation)continue;if(total>=offset&&rows.length<limit)rows.push({...rolls[i],aVote:v,bVote:w,relation});total++}
  return {total,rows};
 }
 return {entities:[...entities.values()].map(({id,code,name,count})=>({id,code,name,count})),topics:[...topics.values()].map(({code,label,indices})=>({code,label,count:indices.size})),compare,compareDates,rank,evidence};
}
return {create,key};
});
