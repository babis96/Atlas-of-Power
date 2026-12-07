/* Read-only search in a worker; keep at most four adapted collections.
   Raw JSON is not retained and only requested result pages cross the boundary. */
"use strict";
importScripts("search-core.js");
const cache=new Map(),MAX_COLLECTIONS=4,MAX_ROWS=24000;
let cachedRows=0;
async function load(c){
 if(cache.has(c.id)){
  const rows=cache.get(c.id);cache.delete(c.id);cache.set(c.id,rows);return rows;
 }
 const response=await fetch("../"+c.path);
 if(!response.ok)throw Error(c.id+" HTTP "+response.status);
 const rows=Atlas02.adapt(c,Atlas02.parse(await response.text(),c.adapter));
 if(rows.length!==c.count)throw Error(c.id+" count mismatch");
 if(rows.length<=MAX_ROWS){
  while(cache.size&&(cache.size>=MAX_COLLECTIONS||cachedRows+rows.length>MAX_ROWS)){
   const key=cache.keys().next().value;cachedRows-=cache.get(key).length;cache.delete(key);
  }
  cache.set(c.id,rows);cachedRows+=rows.length;
 }
 return rows;
}
let queue=Promise.resolve();
self.onmessage=event=>{
 const {id,collection,query,options}=event.data;
 queue=queue.then(async()=>{
  try{
   const rows=await load(collection);
   const page=Atlas02.searchPage(rows,query,options);
   self.postMessage({id,page,cache:{collections:cache.size,rows:cachedRows}});
  }catch(error){self.postMessage({id,error:String(error.message||error)})}
 });
};
