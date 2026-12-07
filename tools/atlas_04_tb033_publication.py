#!/usr/bin/env python3
"""Normalize and register the TB032 staged Veroia collection; no network writes."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
R=P("docs/atlas-02")
E="elstat_refugees_1923_table_iv_p36_37_veroia"
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def path(cid):return P("docs/atlas-04/"+cid+".json")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def normalize(refugees):
    e=read("docs/atlas-05/tb032-refugees-veroia-staged.json")
    assert digest(refugees)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    assert not path(E).exists()
    src=e["source"];series=[];excluded=[];seen=set();sums=[0,0,0]
    for ri,(province,page,admin,name,m,f,t) in enumerate([(src['province'],row[0],admin,*row[1:]) for admin,rr in e['groups'].items() for row in rr],1):
        assert (province,admin,name) not in seen;seen.add((province,admin,name))
        assert page in (36,37) and (m or 0)+(f or 0)==t
        for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
            a={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Θεσσαλονίκης","province":province,"administrative_kind":"municipality_or_community","administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col,"printed_cells":[v if v is not None else "—" for v in (m,f,t)]}
            if value is None:excluded.append(dict(a,reason="printed_dash"));continue
            sums[col-1]+=value
            series.append({"indicator":f"ELSTAT:REF1923:IV:VER36_37:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, {province} (1923)","unit":"persons","frequency":"census","source":src["url"]+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":"ELSTAT factual statistical data with attribution; no reproduced page images","terms":"https://www.statistics.gr/en/web/guest/european-statistics-terms","scope":"Settlement leaf; historical spelling provisional; alternative measures not additive.","dimensions":a,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":a}]})
    assert (len(seen),len(series),len(excluded))==(35,105,0) and sums==[2786,2992,5778]
    write(path(E),{"schema":1,"acquisition":{"artifact":src["artifact"],"sha256":src["pdf_sha256"],"pdf_pages":[36,37]},"series":series,"excluded":excluded,"counts":{"rows":105,"series":105,"settlements":35,"excluded_cells":0},"partial_total":sums,"province_checks":e["printed_subtotals"],"policy":e["policy"]})
def register():
    ref=git("rev-parse","HEAD")
    c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert len(c["collections"])==259 and sum(x["count"] for x in c["collections"])==522815
    assert len(s["entries"])==11467 and len(i["entries"])==170
    for cid,label,domain,count in [(E,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Βέρροια, πλήρης υποδιοίκηση","social",105)]:
        p=path(cid);d=read(p);vs=d["series"];v=vs[0]
        assert cid not in {x["id"] for x in c["collections"]}
        assert not any(x.get("collection")==cid for x in s["entries"]+i["entries"])
        assert sum(len(x["observations"]) for x in vs)==count
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        c["collections"].append(dict(id=cid,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=v["rights"],count=count,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=cid+":"+x["indicator"],collection=cid,url=x["source"],rights=x["rights"],terms=x["terms"],kind="official_statistical_source") for x in vs);s["counts"][cid]=len(vs)
        i["entries"].append(dict(id=cid.replace("_","-"),title=label,url=v["source"],domain=domain,coverage="1923",scope=v["scope"],status="integrated",rights=v["rights"],collection=cid,provenance={"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-033"},retrieval="Pinned PDF checksum; model visual transcription; independently checked arithmetic and source scope",evidence=dict(d["acquisition"],data_commit=ref,rows=count)))
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])==11572
    assert len(c["collections"])==260 and len(i["entries"])==171
    for n,d in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,d)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
