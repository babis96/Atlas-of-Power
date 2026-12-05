"""Harvest CC0 archival metadata, not inferred company identities."""
import json, hashlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET
BASE="https://aggregator.ekt.gr/aggregator-oai/request"
NS={"o":"http://www.openarchives.org/OAI/2.0/","dc":"http://purl.org/dc/elements/1.1/","dct":"http://purl.org/dc/terms/","rdf":"http://www.w3.org/1999/02/22-rdf-syntax-ns#"}
def harvest(set_id="pandektis_industrial",catalog="https://data-admin.ekt.gr/dataset/pandektis-industrial"):
    params={"verb":"ListRecords","metadataPrefix":"edm","set":set_id}
    rows={}; tokens=set(); hashes=[]
    for page in range(500):
        with urllib.request.urlopen(BASE+"?"+urllib.parse.urlencode(params),timeout=60) as response:
            if urllib.parse.urlparse(response.geturl()).hostname!="aggregator.ekt.gr":raise ValueError("unexpected host")
            raw=response.read(12*1024*1024+1)
        if len(raw)>12*1024*1024 or b"<!DOCTYPE" in raw.upper():raise ValueError("XML bound")
        hashes.append(hashlib.sha256(raw).hexdigest())
        root=ET.fromstring(raw)
        if root.find("o:error",NS) is not None:raise ValueError("OAI error")
        for record in root.findall("o:ListRecords/o:record",NS):
            header=record.find("o:header",NS)
            if header.get("status")=="deleted":continue
            key=header.findtext("o:identifier",namespaces=NS)
            if not key or key in rows:raise ValueError("duplicate or missing identifier")
            metadata=record.find("o:metadata",NS)
            if metadata is None:raise ValueError("missing metadata")
            fields={}
            for name in ("dc:title","dc:date","dct:created","dct:temporal","dc:type","dct:spatial"):
                fields[name]=sorted({(x.text or "").strip() for x in metadata.findall(".//"+name,NS) if (x.text or "").strip()})
            rows[key]={"id":key,"fields":fields,"source":BASE+"?"+urllib.parse.urlencode({"verb":"GetRecord","metadataPrefix":"edm","identifier":key})}
        token=root.findtext("o:ListRecords/o:resumptionToken",namespaces=NS)
        if not token:break
        if token in tokens:raise ValueError("repeated token")
        tokens.add(token);params={"verb":"ListRecords","resumptionToken":token}
    else:raise ValueError("page budget exceeded")
    if not rows or not any(r["fields"]["dc:title"] for r in rows.values()):raise ValueError("no title metadata")
    return {"source":catalog,"collection":set_id,"license":"CC0-1.0","provider":"SearchCulture.gr / EKT; original provider identified in source catalogue","scope":"Archival item metadata, including dates outside 1821–1974; not distinct companies or evidence of relationships","page_sha256":hashes,"count":len(rows),"records":list(rows.values())}
if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--collection",choices=("pandektis_industrial","HELEXPO"),default="pandektis_industrial");a=p.parse_args()
    catalog={"pandektis_industrial":"pandektis-industrial","HELEXPO":"helexpo"}[a.collection]
    print(json.dumps(harvest(a.collection,"https://data-admin.ekt.gr/dataset/"+catalog),ensure_ascii=False,indent=2))
