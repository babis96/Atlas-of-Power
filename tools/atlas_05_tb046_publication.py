#!/usr/bin/env python3
"""TB046: publish Pali and mining facts; no original scan distribution."""
import json,hashlib,subprocess,sys,collections,zipfile,xml.etree.ElementTree as ET,re,math
from pathlib import Path
R=Path("docs/atlas-02");A=Path("docs/atlas-05")
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p46_47_pali.json")
M=A/"gounaris_mining_report_1910.json"
N=A/"dfih_greek_catalogue_period_analysis.json"
def read(p):return json.loads(Path(p).read_bytes())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def obs(ind,title,unit,year,value,raw,source,rights,terms,attribution,scope,attrs):
    assert isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0
    return dict(indicator=ind,title=title,unit=unit,frequency="annual" if attrs.get("dataset")!="Clio" else "50-year observations",source=source,attribution=attribution,rights=rights,terms=terms,scope=scope,dimensions=attrs,observations=[dict(year=year,period=str(year),value=value,raw=raw,state="reported_value",attributes=attrs)])
def normalize(pdf,diag,network,registry):
    assert not any(p.exists() for p in (C,M,N))
    e=read(A/"tb046-refugees-pali-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=[0,0,0];seen=set();series=[];excluded=[];checks=0
    assert [g["community_number"] for g in e["groups"]]==list(range(1,11))
    for g in e["groups"]:
        num,page=g["community_number"],g["pdf_page"]
        assert page==(46 if num==1 else 47)
        if g["printed_subtotal"] is not None:
            assert [sum((r[i] or 0) for r in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"]==[4,8,12];checks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=page,printed_page=page-21,prefecture="Κεφαλληνίας",province="Πάλης",community_number=num,administrative_heading=g["heading"],administrative_kind="community",settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if v is None:
                    assert num in (7,8,10) and col==2;excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                totals[col-1]+=v
                series.append(obs(f"ELSTAT:REF1923:IV:PALI46_47:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, Πάλης (1923)","persons",1923,v,str(v),e["source"]["url"]+f"#page={page}","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms",f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","Settlement leaf; alternative measures not additive; printed dash excluded.",attr))
                series[-1]["frequency"]="census"
    assert totals==e["printed_province_total"]==[182,292,474] and (len(seen),len(series),len(excluded),checks)==(11,30,3,1)
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[46,47]),series=series,excluded=excluded,counts=dict(rows=30,series=30,settlements=11,excluded_cells=3),printed_province_total=totals,policy=e["policy"]))
    m=read(A/"tb046-gounaris-1910-staged.json");old=read(A/"tb044-gounaris-mining-staged.json")
    assert old["rights"]["death_year"]==1954 and old["rights"]["term_end"]=="2024-12-31"
    dd={x["key"]:x for x in read(diag)}
    assert all(dd["gounaris-"+i]["sha256"]==h and dd["gounaris-"+i]["http"]==200 for i,h in m["source_fingerprints"].items())
    assert len(m["rows"])==49 and len({(x["entity"],x["measure"],x["year"]) for x in m["rows"]})==49
    ss=[]
    for x in m["rows"]:
        i=str(x["item"]);p=x["printed_page"];y=x["year"];v=x["value"]
        assert i in m["source_fingerprints"] and x["pdf_page"]==p-(26 if i=="1073" else 60)
        attr=dict(dataset="Gounaris1910",entity=x["entity"],measure=x["measure"],item=int(i),printed_page=p,pdf_page=x["pdf_page"],source_sha256=m["source_fingerprints"][i],author=m["author"],original_status=x["status"])
        src="https://dspace.lib.ntua.gr/xmlui/handle/123456789/"+i
        s=obs(x["id"],x["measure"]+" — "+x["entity"]+" ("+str(y)+")",x["unit"],y,v,x["raw"],src,"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",old["rights"]["law"],m["publication"]+", σ. "+str(p),m["scope"],attr)
        s["observations"][0]["state"]=x["status"]
        ss.append(s)
    assert sum(x["value"] for x in m["rows"] if x["entity"]=="HERMIONI" and x["measure"]=="πωλήσεις μεταλλεύματος")==51898
    from decimal import Decimal as D
    f={x["measure"]:D(str(x["value"])) for x in m["rows"] if x["entity"]=="FUND"}
    assert f["συντάξεις και περιθάλψεις"]+f["άλλα έξοδα"]==f["σύνολο εξόδων"]==D("81562.72")
    assert f["έσοδα φόρων"]+f["έσοδα τόκων κ.λπ."]-f["σύνολο εσόδων (έντυπο)"]==D(".05")
    write(M,dict(schema=1,acquisition=dict(artifact=16116647886,source_sha256=m["source_fingerprints"]),series=ss,rights_evidence=old["rights"],scope=m["scope"],checks=m["checks"]))
    n=read(network);assert digest(network)=="52dbc8fb84bb03d27e35d70f5f37e12815241d734bc741c1de862516e7f67b9e" and len(n["periods"])==8
    for name,h in n["input_sha256"].items():assert digest(A/name)==h
    write(N,n)
    r=read(registry);assert len(r["manifest_sha256"])==12 and len(r["hashes"])==61
    for name,h in r["manifest_sha256"].items():assert digest(A/name)==h
    write(A/"ocr_reference_exclusion_registry.json",r)
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(284,527480,16132,195)
    for p,label,domain,n,kind,coverage in [(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Πάλης","social",30,"official_statistical_source","1923"),(M,"Γούναρης — μεταλλευτική έκθεση 1910","economy",49,"historical_primary_statistics","1908–1910")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-046"},retrieval="Pinned artifacts and source verification",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(286,527559,16211,197)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
