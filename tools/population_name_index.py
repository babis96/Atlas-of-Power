"""Audit persisted corpus files and build a cross-decade name-key index.
Keys are strings, never resolved identities. No inference of relationships.
"""
import argparse, collections, gzip, hashlib, json, pathlib
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def audit(root,out):
    groups=collections.defaultdict(lambda:{"count":0,"decades":set(),"forms":set(),"example":None})
    seen=set(); reports=[]; counts=collections.Counter()
    for folder in sorted(root.glob("[0-9][0-9][0-9][0-9]")):
        report=json.loads((folder/"report.json").read_text())
        data=folder/"mentions.jsonl.gz"
        assert sha(data)==report["output_sha256"]
        assert data.stat().st_size==report["output_bytes"]
        n=0; local=set()
        with gzip.open(data,"rt",encoding="utf-8") as f:
            for line in f:
                r=json.loads(line); ident=r["id"]
                assert ident not in seen and int(folder.name)<=r["year"]<int(folder.name)+10
                assert r["license"]=="CC-BY-4.0" and r["source"].startswith("https://eleni.ekke.gr/")
                seen.add(ident); n+=1
                k=(r["kind"],r["search_key"])
                local.add(k); counts[r["kind"]]+=1
                g=groups[k];g["count"]+=1;g["decades"].add(folder.name);g["forms"].add(r["name"])
                if g["example"] is None: g["example"]=r["source"]
        assert n==report["mentions"]
        if "distinct_name_keys_not_identities" in report: assert len(local)==report["distinct_name_keys_not_identities"]
        reports.append({"decade":folder.name,"mentions":n,"sha256":sha(data)})
    out.mkdir(parents=True,exist_ok=True)
    with (out/"name-keys.jsonl").open("w",encoding="utf-8") as f:
        for (kind,key),g in sorted(groups.items()):
            f.write(json.dumps({"kind":kind,"search_key":key,"mention_count":g["count"],"decades":sorted(g["decades"]),"forms":sorted(g["forms"]),"example_source":g["example"],"status":"unresolved_name_key"},ensure_ascii=False)+"\n")
    result={"decades":reports,"mentions":len(seen),"counts":dict(counts),"distinct_name_keys":len(groups),"qa":"PASS" if reports else "EMPTY"}
    assert sum(counts.values())==len(seen)
    (out/"index-report.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args();audit(a.root,a.out)
