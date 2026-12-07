/* Read-only search in a worker. Bound adapted collections and normalized text.
   Repeated queries can use exact normalized text without retaining raw JSON. */
"use strict";
importScripts("search-core.js");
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
   const item=await load(collection);
   const page=Atlas02.searchPage(item.rows,query,options,item.index);
   self.postMessage({id,page,cache:{collections:cache.size,rows:cachedRows,indexChars:cachedChars,indexedCollections:[...cache.values()].filter(x=>x.index).length}});
  }catch(error){self.postMessage({id,error:String(error.message||error)})}
 });
};
