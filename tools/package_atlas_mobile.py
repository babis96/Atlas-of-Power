#!/usr/bin/env python3
"""Build a single HTML client, fetching only hash-verified existing public snapshots on demand.
No source corpus is copied into the downloadable file. No Pages settings are changed.
"""
import argparse,json,pathlib,re,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
def js_literal(s):
    return json.dumps(s,ensure_ascii=True).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
def build(src):
    read=lambda n:(src/n).read_text(encoding="utf-8")
    page=read("central-workspace.html")
    analysis=read("central-analysis.js")
    research=read("research-core.js")
    worker=read("central-worker.js")
    assert re.search(r'importScripts\([^\n]+\);',worker)
    worker=re.sub(r'importScripts\([^\n]+\);',"",worker,count=1)
    worker="\n".join([read("central-search-core.js"),analysis,research,worker])
    reg=json.loads(read("central-registry.json"))
    assert len(reg["collections"])==408
    reg_js=js_literal(reg)
    replacement="<script>\n"+analysis+"\n"+research+"\nconst ATLAS_PORTABLE_REGISTRY="+reg_js+";\nconst ATLAS_PORTABLE_WORKER="+js_literal(worker)+";\n</script>"
    anchor='<script src="central-analysis.js"></script><script src="research-core.js"></script>'
    assert anchor in page
    page=page.replace(anchor,replacement,1)
    anchor='new Worker("central-worker.js")'
    assert anchor in page
    page=page.replace(anchor,'new Worker(URL.createObjectURL(new Blob([ATLAS_PORTABLE_WORKER],{type:"text/javascript"})))',1)
    anchor='fetch("central-registry.json").then(r=>{if(!r.ok)throw Error("Μητρώο");return r.json()})'
    assert anchor in page
    page=page.replace(anchor,"Promise.resolve(ATLAS_PORTABLE_REGISTRY)",1)
    page=page.replace('<p id="coverage">','<p>Φορητή έκδοση · απαιτεί σύνδεση στο διαδίκτυο για τις συλλογές. Τα αρχεία προέρχονται από το ήδη δημόσιο, παγωμένο στιγμιότυπο του Atlas.</p><p id="coverage">',1)
    assert 'src="research-core.js"' not in page
    return page
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=pathlib.Path,required=True)
    args=p.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    data=build(ROOT/"docs/atlas-02").encode("utf-8")
    args.out.write_bytes(data)
    print(json.dumps({"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"file":str(args.out)}))
if __name__=="__main__":main()
