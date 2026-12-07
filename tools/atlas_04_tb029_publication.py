#!/usr/bin/env python3
"""Normalize and register the two TB028 staged collections; no network writes."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
R=P("docs/atlas-02")
E="elstat_refugees_1923_table_iv_p34_evia"
L="usbm_lead_smelter_1924_1928"
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def path(cid):return P("docs/atlas-04/"+cid+".json")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def normalize(refugees,metals):
    e=read("docs/atlas-05/tb028-refugees-evia-staged.json")
    l=read("docs/atlas-05/tb028-lead-staged.json")
    assert digest(refugees)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    assert digest(metals)==l["acquisition"]["sha256"]=="b7c0a718fef430b2716f57cf58657bdcca27414a829d2a8ff56d5b2e29d74810"
    assert not path(E).exists() and not path(L).exists()
    src=e["source"];series=[];excluded=[];seen=set();ri=0
    for province,rows in e["groups"].items():
        sums=[0,0,0]
        for admin,name,m,f,t in rows:
            ri+=1;k=(province,admin,name);assert k not in seen;seen.add(k)
            assert (m or 0)+(f or 0)==t
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                a={"table":"IV","pdf_page":34,"printed_page":13,"prefecture":"Ευβοίας","province":province,"administrative_kind":"municipality_or_community","administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col,"printed_cells":[v if v is not None else "—" for v in (m,f,t)]}
                if value is None:excluded.append(dict(a,reason="printed_dash"));continue
                sums[col-1]+=value
                series.append({"indicator":f"ELSTAT:REF1923:IV:P34:EVIA:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":src["url"],"attribution":"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 34","rights":src["rights"],"terms":src["terms"],"scope":"Settlement leaf; historical spelling provisional; alternative measures not additive.","dimensions":a,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":a}]})
        assert sums==e["printed_province_totals"][province]
    assert (ri,len(series),len(excluded))==(37,104,7)
    write(path(E),{"schema":1,"acquisition":{"artifact":src["artifact"],"sha256":src["pdf_sha256"],"pdf_page":34},"series":series,"excluded":excluded,"counts":{"rows":104,"series":104,"settlements":37,"excluded_cells":7},"province_checks":e["printed_province_totals"],"prefecture_check":e["printed_prefecture_total"],"policy":e["policy"]})
    a=dict(country="Greece",commodity="lead",measure=l["measure"],unit=l["unit"],pdf_page=753,printed_page=623,edition="Mineral Resources, 1928, Part I",company=None,district=None,level="national",table=l["table"])
    v={k:l[k] for k in ("indicator","unit","source","attribution","rights","terms")}
    v.update(title="Μεταλλουργική παραγωγή μολύβδου — Ελλάδα",frequency="annual",scope=l["notes"],dimensions=a,observations=[dict(year=o["year"],period=str(o["year"]),value=o["value"],raw=str(o["value"]),state="reported_value",attributes=a) for o in l["observations"]])
    assert len(v["observations"])==5
    write(path(L),{"schema":1,"acquisition":l["acquisition"],"series":[v],"excluded":[],"counts":{"rows":5,"series":1}})
def register():
    ref=git("rev-parse","HEAD")
    c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert len(c["collections"])==252 and sum(x["count"] for x in c["collections"])==522405
    assert len(s["entries"])==11081 and len(i["entries"])==163
    for cid,label,domain,count in [(E,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Εύβοια","social",104),(L,"US Bureau of Mines — ελληνικός μόλυβδος 1924–1928","economic",5)]:
        p=path(cid);d=read(p);vs=d["series"];v=vs[0]
        assert cid not in {x["id"] for x in c["collections"]}
        assert not any(x.get("collection")==cid for x in s["entries"]+i["entries"])
        assert sum(len(x["observations"]) for x in vs)==count
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        c["collections"].append(dict(id=cid,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=v["rights"],count=count,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=cid+":"+x["indicator"],collection=cid,url=x["source"],rights=x["rights"],terms=x["terms"],kind="official_statistical_source") for x in vs);s["counts"][cid]=len(vs)
        i["entries"].append(dict(id=cid.replace("_","-"),title=label,url=v["source"],domain=domain,coverage="1923" if cid==E else "1924–1928",scope=v["scope"],status="integrated",rights=v["rights"],collection=cid,provenance={"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-029"},retrieval="Pinned PDF checksum; model visual transcription; independently checked arithmetic and source scope",evidence=dict(d["acquisition"],data_commit=ref,rows=count)))
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])==11186
    assert len(c["collections"])==254 and len(i["entries"])==165
    for n,d in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,d)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
