export function indexEvidence(docs){const seen=new Set(),rows=[];for(const d of docs)for(const r of d.rows){if(!r.id||seen.has(r.id)||!/^https:\/\//.test(r.source))throw Error("Invalid evidence: "+r.id);seen.add(r.id);rows.push({...r,file:d.file,blob:d.blob,kind:r.subject&&r.predicate&&r.object||r.person&&r.office?"relation":"document"});}return rows;}

export function fold(s){return String(s??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/ς/g,"σ");}

export function searchEvidence(rows,{query="",grade="",kind="",source=""}={}){const terms=fold(query).trim().split(/\s+/).filter(Boolean);return rows.filter(r=>(!grade||r.grade===grade)&&(!kind||r.kind===kind)&&(!source||r.source===source)&&terms.every(t=>fold(JSON.stringify(r)).includes(t)));}
