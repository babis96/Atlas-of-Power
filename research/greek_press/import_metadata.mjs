// PRESS-TB-003. Offline metadata import only; no downloading of content.
// GGE: extract contents pages 3-9 using pdftotext -layout, clean headers, retain title + destination page.
// ESIEA: export four columns (row number, title, place, year) as UTF-8 TSV.
// Check rejected rows and source rights before importing. No automated cross-source merges.
import { readFileSync, writeFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
export function parseGgeToc(input,source_url){
 const records=[], perPage=new Map(), rejected=[];
 for(const raw of input.split(/\r?\n/)){
  const line=raw.trim(); if(!line)continue;
  const m=line.match(/^(.+?)\s+(\d{2})$/u);
  if(!m||Number(m[2])<11||Number(m[2])>38){rejected.push(line);continue;}
  const page=Number(m[2]), n=(perPage.get(page)||0)+1;perPage.set(page,n);
  records.push({id:`gge-toc-${page}-${n}`,title_as_catalogued:m[1],pdf_page:page,source_url,status:"toc_attestation_only",identity_status:"unresolved"});
 }return {records,rejected};
}
export function parseEsieaTsv(input,source_url){
 const lines=input.replace(/^\uFEFF/,"").split(/\r?\n/).filter(x=>x.trim());
 const records=[],rejected=[],ids=new Set();
 for(const line of lines){
  const [number,title,place,year]=line.split("\t").map(x=>x.trim());
  if(!/^\d+$/.test(number)||!title||!year||ids.has(number)){rejected.push(line);continue;}
  ids.add(number);records.push({id:`esiea-2024-row-${number}`,catalogue_row:Number(number),title,place:place||null,holding_year_label:year,source_url,identity_status:"unresolved",access:"physical_holding"});
 }return {records,rejected};
}
export function validateBatch(records){return records.length>0&&new Set(records.map(r=>r.id)).size===records.length&&records.every(r=>typeof r.source_url==="string"&&r.source_url.startsWith("https://")&&r.identity_status==="unresolved");}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [kind,input,output,source,approval] = process.argv.slice(2);
  if (approval !== '--metadata-rights-reviewed' || !input || !output || !source) throw Error('Usage: node import_metadata.mjs gge-toc|esiea-tsv input output https://source --metadata-rights-reviewed');
  const parser = kind === 'gge-toc' ? parseGgeToc : kind === 'esiea-tsv' ? parseEsieaTsv : null;
  if (!parser) throw Error('Unsupported source format');
  const result = parser(readFileSync(input,'utf8'), source);
  if (!validateBatch(result.records)) throw Error('Batch validation failed');
  writeFileSync(output, JSON.stringify({schema_version:1, ...result},null,2)+'\n', {flag:'wx'});
  console.log(JSON.stringify({records:result.records.length,rejected:result.rejected.length}));
  if(result.rejected.length) process.exitCode=2;
}
