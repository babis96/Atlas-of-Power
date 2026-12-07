/* Conservative collection filter: hashed UTF-16 trigrams. Absence only.
   No positive claim from a filter hit; exact search still required. */
(function(root){
"use strict";
const BITS=16384,BYTES=BITS/8,VERSION=1;
function hash(s,i){return ((Math.imul(s.charCodeAt(i),73856093)^Math.imul(s.charCodeAt(i+1),19349663)^Math.imul(s.charCodeAt(i+2),83492791))>>>0)&(BITS-1)}
function add(bits,s){for(let i=0;i+2<s.length;i++){const h=hash(s,i);bits[h>>>3]|=1<<(h&7)}}
function encode(bits){return Array.from(bits,b=>b.toString(16).padStart(2,"0")).join("")}
function decode(s){if(typeof s!=="string"||s.length!==BYTES*2||!/^[0-9a-f]+$/.test(s))return null;const b=new Uint8Array(BYTES);for(let i=0;i<BYTES;i++)b[i]=parseInt(s.slice(i*2,i*2+2),16);return b}
function possible(bits,query,fold){if(!bits)return true;for(const term of fold(query).split(/\s+/).filter(Boolean)){for(let i=0;i+2<term.length;i++){const h=hash(term,i);if(!(bits[h>>>3]&(1<<(h&7))))return false}}return true}
const api={BITS,BYTES,VERSION,add,encode,decode,possible};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasPrefilter=api;
})(globalThis);
