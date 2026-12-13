#!/usr/bin/env python3
"""Verify the pinned central registry against immutable Git blobs, optionally materialize."""
import argparse, hashlib, json, pathlib, re, subprocess, shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]
PIN="003a675b1f57ab6bbfd55c1650d88e2cff73495d"
REG=ROOT/"docs/atlas-02/central-registry.json"
def git(*args):
    return subprocess.check_output(["git","-C",str(ROOT),*args])
def blobhash(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=pathlib.Path,required=True)
    args=p.parse_args()
    reg=json.loads(REG.read_text())
    collections=reg["collections"]
    assert len(collections)==408 and sum(c["count"] for c in collections)==591238
    assert len({c["id"] for c in collections})==len(collections)
    paths={}
    for c in collections:
        rel=c["path"]
        assert re.fullmatch(r"[A-Za-z0-9_./-]+",rel) and not pathlib.PurePosixPath(rel).is_absolute() and ".." not in pathlib.PurePosixPath(rel).parts
        assert re.fullmatch(r"[a-f0-9]{40}",c["blob"]) and c["rights"]
        if rel in paths: assert paths[rel]==c["blob"]
        paths[rel]=c["blob"]
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    total=0; largest=0
    for rel,expected in paths.items():
        data=git("show",f"{PIN}:docs/{rel}")
        assert blobhash(data)==expected,(rel,expected)
        dest=out/"central-data"/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        total+=len(data);largest=max(largest,len(data))
    for name in ["central-registry.json","central-search-core.js","central-worker.js","central-analysis.js","research-core.js","central-workspace.html"]:
        shutil.copyfile(REG.parent/name,out/name)
    report={"status":"PASS","pin":PIN,"collections":len(collections),"index_rows":sum(c["count"] for c in collections),"unique_files":len(paths),"bytes":total,"largest_file_bytes":largest}
    (out/"build-report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":main()
