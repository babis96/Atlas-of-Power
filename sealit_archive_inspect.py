"""Bounded read-only inspection of licensed maritime archive structure.
No individual records, identifiers, labels or relationships are exported.
"""
import collections, hashlib, io, json, pathlib, urllib.request, zipfile
URL="https://zenodo.org/records/6460841/files/List%20of%20Ships.zip?download=1"
MD5="24fdc70b65f48f943b6457098733b82f"
MAX_DOWNLOAD=24*1024*1024
MAX_EXPANDED=400*1024*1024
ALLOWED={"ships.trig","organizations.trig","locations.trig","persons.trig","records.trig","vocabularies.trig","_file_ids.txt"}
def inspect(raw):
    if len(raw)>MAX_DOWNLOAD:raise ValueError("archive too large")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=[m for m in z.infolist() if not m.is_dir()]
        if len(members)>2000 or sum(m.file_size for m in members)>MAX_EXPANDED:
            raise ValueError("expansion budget exceeded")
        if len({m.filename for m in members})!=len(members):raise ValueError("duplicate paths")
        counts=collections.Counter();sizes=collections.Counter();groups=set()
        for m in members:
            p=pathlib.PurePosixPath(m.filename)
            if p.is_absolute() or ".." in p.parts:raise ValueError("unsafe path")
            if p.name not in ALLOWED:continue
            counts[p.name]+=1;sizes[p.name]+=m.file_size;groups.add(str(p.parent))
        if not counts["ships.trig"]:raise ValueError("no ship graph")
        return {"files_by_kind":dict(counts),"uncompressed_bytes_by_kind":dict(sizes),"record_directories":len(groups),"archive_members":len(members)}
def main():
    req=urllib.request.Request(URL,headers={"User-Agent":"Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req,timeout=60) as r:
        if not r.geturl().startswith("https://zenodo.org/"):raise ValueError("unexpected archive host")
        raw=r.read(MAX_DOWNLOAD+1)
    if hashlib.md5(raw).hexdigest()!=MD5:raise ValueError("publisher checksum mismatch")
    d=inspect(raw)
    d.update({"source":"https://doi.org/10.5281/zenodo.6460841","license":"CC BY 4.0","archive_md5":MD5,"archive_sha256":hashlib.sha256(raw).hexdigest(),"download_bytes":len(raw),"note":"Archive file inventory only; record directories are not ships or Greek entities. No RDF payloads published."})
    print(json.dumps(d,indent=2))
if __name__=="__main__":main()
