"""Count explicit historical ship classes from the licensed SeaLiT ship archive.
Only aggregate vessel-class counts are exported. No owner, person or crew records.
Regional scope is not inferred from ship names or language.
"""
import collections, hashlib, io, json, urllib.request, zipfile
from rdflib import Dataset, URIRef, RDF
from sealit_archive_inspect import URL, MD5, MAX_DOWNLOAD, inspect
EXPECTED_SHA256="2fa5b9e694b0fb93aa0ce27072f5d7e522d16ef9d33fbdd0c26947e28e981786"
SHIP=URIRef("http://www.sealitproject.eu/ontology/Ship")
MAX_MEMBER=12*1024*1024

def ship_subjects(raw):
    dataset=Dataset()
    dataset.parse(data=raw.decode("utf-8-sig"),format="trig")
    ships={str(s) for s,_,_,_ in dataset.quads((None,RDF.type,SHIP,None)) if isinstance(s,URIRef)}
    if any(not s.startswith(("http://","https://")) for s in ships):
        raise ValueError("unexpected vessel identifier scheme")
    return ships

def summarize(raw,expected_groups=None):
    inventory=inspect(raw)
    if expected_groups is not None and inventory["files_by_kind"].get("ships.trig")!=expected_groups:
        raise ValueError("ship file count mismatch")
    unique=set();occurrences=0;distribution=collections.Counter();processed=0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for member in sorted(z.infolist(),key=lambda m:m.filename):
            if member.is_dir() or member.filename.rsplit("/",1)[-1]!="ships.trig":continue
            if member.file_size>MAX_MEMBER:raise ValueError("member exceeds bound")
            ids=ship_subjects(z.read(member))
            occurrences+=len(ids);unique.update(ids);distribution[len(ids)]+=1;processed+=1
    if not unique:raise ValueError("no explicit Ship instances; review ontology mapping")
    if processed!=inventory["files_by_kind"]["ships.trig"]:raise ValueError("incomplete")
    return {"ship_files":processed,"within_file_distinct_ship_occurrences":occurrences,
            "distinct_ship_uris":len(unique),"repeated_uri_occurrences":occurrences-len(unique),
            "files_by_ship_count":{str(k):v for k,v in sorted(distribution.items())}}

def main():
    req=urllib.request.Request(URL,headers={"User-Agent":"Atlas-of-Power/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response:
        if not response.geturl().startswith("https://zenodo.org/"):raise ValueError("unexpected host")
        raw=response.read(MAX_DOWNLOAD+1)
    if len(raw)>MAX_DOWNLOAD or hashlib.md5(raw).hexdigest()!=MD5 or hashlib.sha256(raw).hexdigest()!=EXPECTED_SHA256:
        raise ValueError("archive version mismatch")
    result=summarize(raw,71)
    result.update({"schema":1,"source":"https://doi.org/10.5281/zenodo.6460841",
      "attribution":"Athina Kritsotaki, Yannis Marketakis, Pavlos Fafalios (2022), SeaLiT Knowledge Graphs",
      "license":"CC BY 4.0","archive_sha256":EXPECTED_SHA256,"class":str(SHIP),
      "note":"Explicit URI-identified Ship instances in ships.trig only; no identity reconciliation, no personal data, no Greek-only filter. Counts are for the archive's regional scope."})
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
