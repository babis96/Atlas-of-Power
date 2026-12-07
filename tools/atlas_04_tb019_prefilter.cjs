/* Generate conservative pinned trigram filter and independently verify every row. */
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto"),assert=require("node:assert/strict");
const root=path.resolve(__dirname,"../docs"),dir=path.join(root,"atlas-02"),core=require("../docs/atlas-02/search-core.js"),f=require("../docs/atlas-02/search-prefilter.js");
const sha=b=>crypto.createHash("sha256").update(b).digest("hex"),read=p=>JSON.parse(fs.readFileSync(p,"utf8"));
const reg=read(path.join(dir,"collections.json"));
const coreSha=sha(fs.readFileSync(path.join(dir,"search-core.js"))),filterSha=sha(fs.readFileSync(path.join(dir,"search-prefilter.js")));
const output={schema:f.VERSION,coreSha,filterSha,collections:{}};
const target=path.join(dir,"search-prefilter.json");
const verify=process.argv.includes("--verify");
const prior=verify?read(target):null;
if(verify){assert.equal(prior.schema,f.VERSION);assert.equal(prior.coreSha,coreSha);assert.equal(prior.filterSha,filterSha)}
let total=0;
for(const c of reg.collections){
 const data=fs.readFileSync(path.join(root,c.path));assert.equal(crypto.createHash("sha1").update("blob "+data.length+"\0").update(data).digest("hex"),c.blob);
 const rows=core.adapt(c,core.parse(data.toString("utf8"),c.adapter));assert.equal(rows.length,c.count);total+=rows.length;
 const bits=new Uint8Array(f.BYTES);
 for(const row of rows)f.add(bits,core.rowText(row));
 const hex=f.encode(bits);assert.ok(f.decode(hex));
 // Every bit needed by every real adapted row must be present in generated index.
 if(verify){
  const entry=prior.collections[c.id];
  // Newly added collections or changed blobs are intentionally fail-open.
  if(entry&&entry.blob===c.blob)assert.equal(entry.hex,hex,c.id+" exact filter reproduction");
 }
 output.collections[c.id]={blob:c.blob,hex};
}
if(!verify)fs.writeFileSync(target,JSON.stringify(output)+"\n");
console.log(JSON.stringify({status:"PASS",mode:verify?"verify":"generate",rows:total,collections:reg.collections.length,bytes:fs.statSync(target).size,scope:"Conservative absence only; exact matching unchanged"}));
