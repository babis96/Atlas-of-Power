/* Read-only search in a worker. Bound adapted collections and normalized text.
   Repeated queries can use exact normalized text without retaining raw JSON. */
"use strict";
importScripts("search-core.js","search-prefilter.js");
let filterPromise;
async function digest(url){
 const r=await fetch(url);if(!r.ok)throw Error("filter version fetch");
 const hash=await crypto.subtle.digest("SHA-256",await r.arrayBuffer());
 return Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,"0")).join("");
}
async function getFilter(){
 if(!filterPromise)filterPromise=(async()=>{
  try{
   if(!crypto.subtle)return null;
   const response=await fetch("search-prefilter.json");if(!response.ok)return null;
   const text=await response.text();if(text.length>2000000)return null;
   const d=JSON.parse(text);
   if(d.schema!==AtlasPrefilter.VERSION||!d.collections)return null;
   const [coreSha,filterSha]=await Promise.all([digest("search-core.js"),digest("search-prefilter.js")]);
   return d.coreSha===coreSha&&d.filterSha===filterSha?d.collections:null;
  }catch{return null}
 })();
 return filterPromise;
}
async function skipCollection(c,q,options){
 // Preserve validation and fail open on missing, stale or malformed filter.
 Atlas02.searchPage([],q,options);
 const index=await getFilter(),entry=index?.[c.id];
 if(!entry||entry.blob!==c.blob)return false;
 return !AtlasPrefilter.possible(AtlasPrefilter.decode(entry.hex),q,Atlas02.fold);
}
function cacheInfo(){return {collections:cache.size,rows:cachedRows,indexChars:cachedChars,indexedCollections:[...cache.values()].filter(x=>x.index).length}}

const cache=new Map(),MAX_COLLECTIONS=4,MAX_ROWS=24000,MAX_CHARS=4000000;
let cachedRows=0,cachedChars=0;
function evict(key){
 const item=cache.get(key);
 cachedRows-=item.rows.length;cachedChars-=item.index?.chars??0;cache.delete(key);
}
async function load(c){
 if(cache.has(c.id)){
  const item=cache.get(c.id);
  if(item.blob!==c.blob)evict(c.id);
  else{
   cache.delete(c.id);cache.set(c.id,item);
   if(!item.attempted){
    item.attempted=true;
    item.index=Atlas02.prepareSearch(item.rows,MAX_CHARS-cachedChars);
    cachedChars+=item.index?.chars??0;
   }
   return item;
  }
 }
 const response=await fetch("../"+c.path);
 if(!response.ok)throw Error(c.id+" HTTP "+response.status);
 const rows=Atlas02.adapt(c,Atlas02.parse(await response.text(),c.adapter));
 if(rows.length!==c.count)throw Error(c.id+" count mismatch");
 const item={rows,index:null,attempted:false,blob:c.blob};
 if(rows.length<=MAX_ROWS){
  while(cache.size&&(cache.size>=MAX_COLLECTIONS||cachedRows+rows.length>MAX_ROWS))evict(cache.keys().next().value);
  cache.set(c.id,item);cachedRows+=rows.length;
 }
 return item;
}
let queue=Promise.resolve();
self.onmessage=event=>{
 const {id,collection,query,options}=event.data;
 queue=queue.then(async()=>{
  try{
   if(await skipCollection(collection,query,options)){
    self.postMessage({id,page:{total:0,results:[]},cache:cacheInfo(),prefilterSkipped:true});return;
   }
   const item=await load(collection);
   const page=Atlas02.searchPage(item.rows,query,options,item.index);
   self.postMessage({id,page,cache:{collections:cache.size,rows:cachedRows,indexChars:cachedChars,indexedCollections:[...cache.values()].filter(x=>x.index).length}});
  }catch(error){self.postMessage({id,error:String(error.message||error)})}
 });
};
