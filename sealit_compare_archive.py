"""Run both ontology versions against every bounded TriG member."""
import hashlib,io,json,tempfile,urllib.request,zipfile
from pathlib import Path
from sealit_archive_inspect import URL,MD5,MAX_DOWNLOAD,inspect as inventory
from sealit_semantic_audit import inspect
V1="https://zenodo.org/records/5964240/files/SeaLiT_Ontology_v1.0_RDFS.ttl?download=1"
V2="https://sealitproject.eu/ontology/SeaLiT_Ontology_v1.2.owl"
SHA="2fa5b9e694b0fb93aa0ce27072f5d7e522d16ef9d33fbdd0c26947e28e981786"
def fetch(url,limit,hosts):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Atlas-of-Power/1.0"}),timeout=60) as r:
        from urllib.parse import urlparse
        if urlparse(r.geturl()).hostname not in hosts:raise ValueError("unexpected host")
        raw=r.read(limit+1)
    if len(raw)>limit:raise ValueError("download bound")
    return raw
def main():
    raw=fetch(URL,MAX_DOWNLOAD,{"zenodo.org"})
    if hashlib.sha256(raw).hexdigest()!=SHA or hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("archive mismatch")
    inv=inventory(raw)
    v1=fetch(V1,2*1024*1024,{"zenodo.org"})
    if hashlib.md5(v1).hexdigest()!="cb2c90fd0fd27449cc9cb14b479b9a48":raise ValueError("ontology mismatch")
    v2=fetch(V2,4*1024*1024,{"sealitproject.eu","www.sealitproject.eu"})
    with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(io.BytesIO(raw)) as z:
        root=Path(tmp); paths=[]
        for i,m in enumerate(z.infolist()):
            if m.is_dir() or not m.filename.endswith(".trig"):continue
            if m.file_size>32*1024*1024:raise ValueError("member bound")
            p=root/f"{i}-{Path(m.filename).name}";p.write_bytes(z.read(m));paths.append(p)
        if len(paths)!=426:raise ValueError("incomplete TriG inventory")
        result={}
        for label,content,ext,url in (("1.0",v1,"ttl",V1),("1.2",v2,"owl",V2)):
            p=root/f"ontology.{ext}";p.write_bytes(content)
            d=inspect(p,paths)
            for row in d["rdf_files"]:row["file"]=Path(row["file"]).name
            result[label]={"url":url,"sha256":hashlib.sha256(content).hexdigest(),**d}
        print(json.dumps({"archive_sha256":SHA,"inventory":inv,"versions":result,"attribution":"Athina Kritsotaki, Yannis Marketakis, Pavlos Fafalios (2022), SeaLiT Knowledge Graphs, DOI 10.5281/zenodo.6460841, CC BY 4.0; aggregate audit only"},indent=2))
if __name__=="__main__":main()
