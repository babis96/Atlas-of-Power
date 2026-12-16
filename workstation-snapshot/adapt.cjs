// Run the exact hash-verified existing Atlas adapter in a restricted VM.
const fs=require('node:fs'),vm=require('node:vm');
const req=JSON.parse(fs.readFileSync(0,'utf8'));
const sandbox={module:{exports:{}},URL,collection:req.collection,raw:req.raw};
vm.createContext(sandbox,{codeGeneration:{strings:false,wasm:false}});
vm.runInContext(req.core,sandbox,{timeout:10000});
const result=vm.runInContext('JSON.stringify(module.exports.adapt(collection,module.exports.parse(raw,collection.adapter)))',sandbox,{timeout:120000});
process.stdout.write(result);
