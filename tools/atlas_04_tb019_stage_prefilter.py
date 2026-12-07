#!/usr/bin/env python3
"""Stage candidate worker changes only inside CI checkout; original remains baseline."""
from pathlib import Path
import shutil
p=Path("docs/atlas-02")
core=p/"search-core.js";worker=p/"search-worker.js"
s=core.read_text();old="const api={fold,parse,adapt,search,searchPage,prepareSearch};"
assert s.count(old)==1
core.write_text(s.replace(old,"const api={fold,parse,adapt,search,searchPage,prepareSearch,rowText};"))
shutil.copyfile(worker,p/"search-worker-baseline.js")
s=worker.read_text()
old='importScripts("search-core.js");'
assert s.count(old)==1
s=s.replace(old,'''importScripts("search-core.js","search-prefilter.js");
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
''')
old='   const item=await load(collection);'
assert s.count(old)==1
s=s.replace(old,'''   if(await skipCollection(collection,query,options)){
    self.postMessage({id,page:{total:0,results:[]},cache:cacheInfo(),prefilterSkipped:true});return;
   }
   const item=await load(collection);''')
worker.write_text(s)
