/* Mobile research helpers; source snapshots are never identity joins. */
(function(root){
"use strict";
function evidenceKey(row){return JSON.stringify([row.id,row.origin])}
function selectCollections(registry,selection){if(selection==="*")return registry.slice();if(selection.startsWith("domain:"))return registry.filter(c=>c.domain===selection.slice(7));return registry.filter(c=>c.id===selection)}
async function scanCollections(collections,load,search,query,options,notify=()=>{},stopped=()=>false){const summary={searched:0,total:0,failed:[],stopped:false};for(const c of collections){if(stopped()){summary.stopped=true;break}try{const rows=await load(c);if(rows.length!==c.count)throw Error("Count mismatch");if(stopped()){summary.stopped=true;break}const page=search(rows,query,{...options,offset:0,limit:5});summary.total+=page.total;summary.searched++;notify({collection:c,page,summary:{...summary,failed:summary.failed.slice()}})}catch(e){summary.failed.push({id:c.id,message:String(e.message??e)});notify({collection:c,error:String(e.message??e),summary:{...summary,failed:summary.failed.slice()}})}}return summary}
function cleanFolder(v){return typeof v==="string"?v.trim().replace(/\s+/g," ").slice(0,100):""}
function cleanNote(v){return typeof v==="string"?v.slice(0,4000):""}
function readAnnotations(raw){const result={folders:[],entries:{}};try{const d=JSON.parse(raw??"{}");if(!d||typeof d!=="object")return result;result.folders=[...new Set((Array.isArray(d.folders)?d.folders:[]).map(cleanFolder).filter(Boolean))].slice(0,50);for(const [k,v] of Object.entries(d.entries??{}).slice(0,200)){if(!v||typeof v!=="object")continue;let pair;try{pair=JSON.parse(k)}catch{continue}if(!Array.isArray(pair)||pair.length!==2||!pair.every(s=>typeof s==="string"))continue;result.entries[k]={folder:result.folders.includes(v.folder)?v.folder:"",note:cleanNote(v.note)}}}catch{}return result}
function setAnnotation(state,row,folder,note){if(folder&&!state.folders.includes(folder))throw Error("Unknown folder");return {...state,entries:{...state.entries,[evidenceKey(row)]:{folder,note:cleanNote(note)}}}}
function addFolder(state,name){name=cleanFolder(name);if(!name||state.folders.includes(name)||state.folders.length>=50)throw Error("Invalid or duplicate folder");return {...state,folders:[...state.folders,name]}}
function removeAnnotation(state,row){const entries={...state.entries};delete entries[evidenceKey(row)];return {...state,entries}}
const api={evidenceKey,selectCollections,scanCollections,cleanFolder,cleanNote,readAnnotations,setAnnotation,addFolder,removeAnnotation};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.AtlasMobile=api;
})(globalThis);
