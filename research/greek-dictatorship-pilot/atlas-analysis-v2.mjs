export function normalize(s){return String(s??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/ς/g,"σ");}

export function dateKey(r){const value=r.date??r.start??null;if(typeof value!=="string")return null;const m=value.match(/^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$/);if(!m)return null;const year=Number(m[1]),month=m[2]?Number(m[2]):null,day=m[3]?Number(m[3]):null;if(month!==null&&(month<1||month>12))return null;if(day!==null&&(day<1||day>new Date(Date.UTC(year,month,0)).getUTCDate()))return null;return {value,year,precision:day!==null?"day":month!==null?"month":"year",sort:year*10000+(month??0)*100+(day??0)};}

export function queryRows(rows,{query="",kind="",grade="",year="",primary=false}={}){const terms=normalize(query).trim().split(/\s+/).filter(Boolean);return rows.filter(r=>(!kind||r.kind===kind)&&(!grade||r.grade===grade)&&(!primary||["primary_document","contemporary_intelligence_report","indexed_primary_text","official_document_metadata"].includes(r.grade))&&(!year||String(dateKey(r)?.year??"")===String(year))&&terms.every(t=>normalize(JSON.stringify(r)).includes(t)));}

export function timeline(rows){return rows.map(r=>({row:r,key:dateKey(r)})).filter(x=>x.key).sort((a,b)=>a.key.sort-b.key.sort||a.row.id.localeCompare(b.row.id));}

export function edgeOf(r){if(r.kind!=="relation")return null;if(r.subject&&r.predicate&&r.object)return {id:r.id,from:r.subject.normalize("NFC").trim(),to:r.object.normalize("NFC").trim(),predicate:r.predicate,grade:r.grade,row:r};if(r.person&&r.office)return {id:r.id,from:r.person.normalize("NFC").trim(),to:r.office.normalize("NFC").trim(),predicate:r.event==="resigned"?"resigned_from":r.event==="appointed"?"appointed_to":"office_recorded",grade:r.grade,row:r};return null;}

export function network(rows,label){const q=String(label??"").normalize("NFC").trim();return rows.map(edgeOf).filter(e=>e&&(!q||e.from===q||e.to===q));}

export function nodeLabels(rows){return [...new Set(network(rows,"").flatMap(e=>[e.from,e.to]))].sort((a,b)=>a.localeCompare(b,"el"));}

export function sourceGroups(rows){const out=new Map();for(const r of rows){const m=String(r.source??"").match(/^https:\/\/([^\/?#]+)(?:[\/?#]|$)/i);if(!m)continue;const host=m[1].toLowerCase();out.set(host,(out.get(host)||0)+1);}return [...out].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));}
