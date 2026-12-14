/* One collection at a time; verified immutable source blobs. */
"use strict";
importScripts("central-search-core.js","central-analysis.js","research-core.js");
const PIN="003a675b1f57ab6bbfd55c1650d88e2cff73495d",RAW="https://raw.githubusercontent.com/babis96/Atlas-of-Power/"+PIN+"/docs/";
let task=null,cache=null;
async function load(c,signal){
 if(!/^[A-Za-z0-9_./-]+$/.test(c.path)||c.path.startsWith("/")||c.path.split("/").includes("..")||!/^[a-f0-9]{40}$/.test(c.blob))throw Error("Invalid snapshot descriptor");
 let r;
 if(location.protocol!=="blob:"){try{r=await fetch("central-data/"+c.path,{signal})}catch(e){if(signal.aborted)throw e}}
 if(!r||r.status===404)r=await fetch(RAW+c.path,{signal,credentials:"omit",referrerPolicy:"no-referrer"});
 if(!r.ok)throw Error("HTTP "+r.status);
 const bytes=new Uint8Array(await r.arrayBuffer());
 const prefix=new TextEncoder().encode("blob "+bytes.length+"\0"),joined=new Uint8Array(prefix.length+bytes.length);
 joined.set(prefix);joined.set(bytes,prefix.length);
 const hash=[...new Uint8Array(await crypto.subtle.digest("SHA-1",joined))].map(x=>x.toString(16).padStart(2,"0")).join("");
 if(hash!==c.blob)throw Error("Snapshot hash mismatch");
 return Atlas02.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes),c.adapter);
}
async function loadRows(c,signal,retain=false){
 const key=JSON.stringify([c.id,c.blob,c.adapter,c.commit,c.origin_path,c.path,c.count]);
 if(cache?.key===key)return cache;
 cache=null;
 const rows=Atlas02.adapt(c,await load(c,signal));if(rows.length!==c.count)throw Error("Count mismatch");
 const result={key,rows,index:null};
 if(retain&&rows.length<=10000){const index=Atlas02.prepareSearch(rows,2000000);if(index){result.index=index;cache=result}}
 return result;
}
function send(id,type,value){postMessage({id,type,...value})}
onmessage=async({data:m})=>{
 if(m.type==="stop"){if(task?.id===m.id)task.controller.abort();return}
 if(task){send(m.id,"error",{message:"Worker busy"});return}
 const controller=new AbortController(),signal=controller.signal;task={id:m.id,controller};
 try{
  if(m.type==="scan"){
   let searched=0,total=0,failed=0;
   for(const c of m.collections){if(signal.aborted)break;
    try{const {rows,index}=await loadRows(c,signal,m.collections.length===1);
     const page=AtlasResearch.queryPage(rows,m.query,{...m.options,offset:0,limit:3},Atlas02,index);
     searched++;total+=page.total;send(m.id,"group",{collection:c.id,page,searched,total,failed});
    }catch(e){if(signal.aborted)break;failed++;send(m.id,"failure",{collection:c.id,message:String(e.message??e),searched,total,failed})}
   }
   send(m.id,"done",{searched,total,failed,stopped:signal.aborted});
  }else if(m.type==="discover"){
   const conceptual=["concept","semantic"].includes(m.options?.mode),spec=conceptual?AtlasResearch.conceptSpec(m.text,Atlas02.fold):AtlasResearch.discoverySpec(m.text,Atlas02.fold);let searched=0,failed=0,matched=0,best=[];
   for(const c of m.collections){if(signal.aborted)break;try{const {rows}=await loadRows(c,signal,m.collections.length===1);const result=(m.options?.mode==="semantic"?AtlasResearch.semanticRows:conceptual?AtlasResearch.conceptRows:AtlasResearch.relatedRows)(rows,spec,Atlas02,{...m.options,limit:10});best=AtlasResearch.mergeRelated(best,result.results,30);matched+=result.matched;searched++;send(m.id,"group",{collection:c.id,searched,failed,matched})}catch(e){if(signal.aborted)break;failed++;send(m.id,"failure",{collection:c.id,message:String(e.message??e),searched,failed,matched})}}
   send(m.id,"discovery",{searched,failed,matched,stopped:signal.aborted,results:best,terms:spec.terms,concepts:spec.concepts??[]});
  }else if(m.type==="page"){
   const c=m.collection,{rows,index}=await loadRows(c,signal,true);
   send(m.id,"page",{page:AtlasResearch.queryPage(rows,m.query,{...m.options,offset:m.offset,limit:20},Atlas02,index)});
  }else if(m.type==="clear-cache"){cache=null;send(m.id,"cache-cleared",{});
  }else if(m.type==="network"){
   const d=await load(m.collection,signal);send(m.id,"network",{network:AtlasResearch.networkWalk(m.collection,d,m.entityId,m.origin,m.depth,m.limit)});
  }else if(m.type==="entity"){
   const d=await load(m.collection,signal);send(m.id,"entity",{profile:AtlasResearch.entityProfile(m.collection,d,m.entityId,m.origin)});
  }else if(m.type==="series-list"||m.type==="series"){
   const d=await load(m.collection,signal),series=AtlasAnalysis.seriesList(m.collection,d);
   if(m.type==="series-list")send(m.id,"series-list",{series:series.map(({points,...meta})=>meta)});
   else{const s=series.find(s=>s.id===m.seriesId);if(!s)throw Error("Unknown series");send(m.id,"series",{series:s})}
  }else throw Error("Unknown request");
 }catch(e){send(m.id,"error",{message:signal.aborted?"Cancelled":String(e.message??e)})}
 finally{task=null}
};
