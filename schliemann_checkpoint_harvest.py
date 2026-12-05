"""Resumable OAI metadata collection, atomic page checkpoints."""
import argparse,json,hashlib,urllib.request,urllib.parse,xml.etree.ElementTree as ET,time
from pathlib import Path
from pandektis_industrial_harvest import BASE,NS
def save(p,d):
    tmp=p.with_suffix(".tmp");tmp.write_text(json.dumps(d,ensure_ascii=False),encoding="utf-8");tmp.replace(p)
def main():
    p=argparse.ArgumentParser();p.add_argument("--dir",type=Path,required=True);p.add_argument("--pages",type=int,default=50);a=p.parse_args()
    a.dir.mkdir(parents=True,exist_ok=True)
    state=a.dir/"checkpoint.json"
    d=json.loads(state.read_text()) if state.exists() else {"collection":"DigASKSA","token":None,"complete":False,"pages":0,"tokens":[]}
    ids=set()
    for i in range(d["pages"]):
        page=json.loads((a.dir/f"page-{i:04d}.json").read_text())
        for row in page["records"]:
            if row["id"] in ids:raise ValueError("duplicate checkpoint")
            ids.add(row["id"])
    for _ in range(a.pages):
        if d["complete"]:break
        params={"verb":"ListRecords","resumptionToken":d["token"]} if d["token"] else {"verb":"ListRecords","metadataPrefix":"edm","set":"DigASKSA"}
        for attempt in range(3):
            try:
                with urllib.request.urlopen(BASE+"?"+urllib.parse.urlencode(params),timeout=60) as res:
                    if urllib.parse.urlparse(res.geturl()).hostname!="aggregator.ekt.gr":raise ValueError("host")
                    raw=res.read(12*1024*1024+1)
                break
            except OSError:
                if attempt==2:raise
                time.sleep(2**attempt)
        if len(raw)>12*1024*1024 or b"<!DOCTYPE" in raw.upper():raise ValueError("XML bound")
        root=ET.fromstring(raw)
        if root.find("o:error",NS) is not None:raise ValueError("OAI error; preserve checkpoint")
        rows=[]
        for rec in root.findall("o:ListRecords/o:record",NS):
            h=rec.find("o:header",NS)
            if h.get("status")=="deleted":continue
            key=h.findtext("o:identifier",namespaces=NS)
            if not key or key in ids:raise ValueError("duplicate or missing ID")
            ids.add(key);m=rec.find("o:metadata",NS)
            fields={k:sorted({(x.text or "").strip() for x in m.findall(".//"+k,NS) if (x.text or "").strip()}) for k in ("dc:title","dc:date","dct:created","dct:temporal","dc:type","dct:spatial")}
            rows.append({"id":key,"fields":fields,"source":BASE+"?"+urllib.parse.urlencode({"verb":"GetRecord","metadataPrefix":"edm","identifier":key})})
        token=root.findtext("o:ListRecords/o:resumptionToken",namespaces=NS)
        if token and token in d["tokens"]:raise ValueError("repeated token")
        save(a.dir/f'page-{d["pages"]:04d}.json',{"page_sha256":hashlib.sha256(raw).hexdigest(),"records":rows})
        d["pages"]+=1;d["token"]=token;d["complete"]=not token
        if token:d["tokens"].append(token)
        save(state,d)
        time.sleep(0.25)
    print(json.dumps({"pages":d["pages"],"count":len(ids),"complete":d["complete"],"source":"https://data-admin.ekt.gr/dataset/digasksa","license":"CC0-1.0"}))
if __name__=="__main__":main()
