#!/usr/bin/env python3
"""Normalize verified TB040 Ioannina data; no network writes."""
import hashlib,json,pathlib,subprocess,sys,re,collections
P=pathlib.Path
R=P("docs/atlas-02")
K="elstat_refugees_1923_table_iv_p42_43_ioannina"
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def path(cid):return P("docs/atlas-04/"+cid+".json")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def normalize(refugees):
    assert not path(K).exists()
    e=read("docs/atlas-05/tb040-refugees-ioannina-staged.json")
    src=e["source"];assert digest(refugees)==src["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    assert len(e["groups"])==33 and [g["community_number"] for g in e["groups"]]==list(range(33))
    series=[];excluded=[];seen=set();sums=[0,0,0];checks=0
    for g in e["groups"]:
        page,admin,num=g["pdf_page"],g["heading"],g["community_number"]
        assert page in (42,43)
        if g["printed_subtotal"] is not None:
            assert [sum((r[i] or 0) for r in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"]
            checks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            assert (num,name) not in seen;seen.add((num,name))
            assert (m or 0)+(f or 0)==t
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                a={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Ιωαννίνων","province":"Ιωαννίνων","administrative_kind":g["administrative_kind"],"printed_number":g["printed_number"],"administrative_heading":admin,"community_number":num,"settlement":name,"level":"settlement","measure":measure,"row_in_community":ri,"column":col}
                if value is None:
                    assert (num,col) in {(1,2),(5,2),(13,1),(16,2),(17,2),(19,2),(21,2),(27,2)}
                    excluded.append(dict(a,raw="—",reason="printed dash; not reported zero"))
                    continue
                assert type(value) is int and value>=0
                sums[col-1]+=value
                series.append({"indicator":f"ELSTAT:REF1923:IV:IOAN42_43:{num}:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, Ιωαννίνων (1923)","unit":"persons","frequency":"census","source":src["url"]+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":"ELSTAT factual statistical data with attribution; no reproduced page images","terms":"https://www.statistics.gr/en/web/guest/european-statistics-terms","scope":"Settlement leaf; historical spelling provisional; alternative measures not additive; printed dash excluded.","dimensions":a,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":a}]})
    assert (len(seen),len(series),len(excluded),checks)==(34,94,8,1)
    assert sums==e["printed_province_total"]==[1145,1609,2754]
    write(path(K),{"schema":1,"acquisition":{"artifact":src["artifact"],"sha256":src["pdf_sha256"],"pdf_pages":[42,43]},"series":series,"excluded":excluded,"counts":{"rows":94,"series":94,"settlements":34,"excluded_cells":8},"partial_total":sums,"policy":e["policy"]})
def register():
    ref=git("rev-parse","HEAD")
    c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert len(c["collections"])==272 and sum(x["count"] for x in c["collections"])==525533
    assert len(s["entries"])==14185 and len(i["entries"])==183
    targets=[(K,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Ιωαννίνων","social",94,"1923","official_statistical_source")]
    for collection,label,domain,count,coverage,kind in targets:
        p=path(collection);d=read(p);vs=d["series"];v=vs[0]
        assert collection not in {x["id"] for x in c["collections"]}
        assert not any(x.get("collection")==collection for x in s["entries"]+i["entries"])
        assert sum(len(x["observations"]) for x in vs)==count
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        c["collections"].append(dict(id=collection,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=v["rights"],count=count,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=collection+":"+x["indicator"],collection=collection,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in vs);s["counts"][collection]=len(vs)
        i["entries"].append(dict(id=collection.replace("_","-"),title=label,url=v["source"],domain=domain,coverage=coverage,scope=v["scope"],status="integrated",rights=v["rights"],collection=collection,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-040"},retrieval="Pinned artifact and independent arithmetic reconciliation",evidence=dict(d["acquisition"],data_commit=ref,rows=count)))
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])==14279
    assert len(c["collections"])==273 and len(i["entries"])==184
    assert sum(x["count"] for x in c["collections"])==525627
    for n,d in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,d)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
