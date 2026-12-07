#!/usr/bin/env python3
"""TB045: publish three verified collections; no original scan distribution."""
import json,hashlib,subprocess,sys,collections,zipfile,xml.etree.ElementTree as ET,re,math
from pathlib import Path
R=Path("docs/atlas-02");A=Path("docs/atlas-05")
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p46_ithaca_kranaia.json")
M=A/"gounaris_mining_1903_1913.json"
U=A/"clio_urban_population_greece.json"
N=A/"dfih_greek_catalogue_overlap_analysis.json"
def read(p):return json.loads(Path(p).read_bytes())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def obs(ind,title,unit,year,value,raw,source,rights,terms,attribution,scope,attrs):
    assert isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0
    return dict(indicator=ind,title=title,unit=unit,frequency="annual" if attrs.get("dataset")!="Clio" else "50-year observations",source=source,attribution=attribution,rights=rights,terms=terms,scope=scope,dimensions=attrs,observations=[dict(year=year,period=str(year),value=value,raw=raw,state="reported_value",attributes=attrs)])
def normalize(pdf,old_diag,xlsx,datacite,handle,rdf,network):
    assert not any(p.exists() for p in (C,M,U,N))
    e=read(A/"tb045-refugees-ithaca-kranaia-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=collections.defaultdict(lambda:[0,0,0]);seen=set();series=[];excluded=[];checks=0
    for g in e["groups"]:
        p,num=g["province"],g["community_number"]
        assert g["pdf_page"]==46
        if g["printed_subtotal"] is not None:
            assert [sum((r[i] or 0) for r in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];checks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(p,num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=46,printed_page=25,prefecture="Κεφαλληνίας",province=p,community_number=num,printed_number=g["printed_number"],administrative_heading=g["heading"],administrative_kind=g["administrative_kind"],settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if v is None:
                    assert (p,num,col)==("Κραναίας",3,2);excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                totals[p][col-1]+=v;code="ITH" if p=="Ιθάκης" else "KRA"
                series.append(obs(f"ELSTAT:REF1923:IV:{code}46:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, {p} (1923)","persons",1923,v,str(v),e["source"]["url"]+"#page=46","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms","ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 46","Settlement leaf; alternative measures not additive; printed dash excluded.",attr))
                series[-1]["frequency"]="census"
    assert dict(totals)==e["printed_province_totals"]=={"Ιθάκης":[369,606,975],"Κραναίας":[1808,2196,4004]}
    assert (len(seen),len(series),len(excluded),checks)==(26,77,1,6)
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[46]),series=series,excluded=excluded,counts=dict(rows=77,series=77,settlements=26,excluded_cells=1),printed_province_totals=dict(totals),policy=e["policy"]))
    # Fingerprints from prior independently retrieved public articles.
    diag={r["key"]:r for r in read(old_diag)}
    hashes={1236:"c4572079cb4b6362d839ab7cb1ef62c0edb7295f1130637fa387c799ca8b8e1d",1238:"f590ed7206ad10e29540a71af163bfcd5ba12ac4df76ce2c1dafaaea31783972"}
    assert all(diag[f"gounaris-{i}"]["sha256"]==h and diag[f"gounaris-{i}"]["http"]==200 for i,h in hashes.items())
    m=read(A/"tb044-gounaris-mining-staged.json")
    assert m["rights"]["death_year"]==1954 and m["rights"]["term_end"]=="2024-12-31"
    ss=[];ex=[]
    for s in m["series"]:
        i=s["item"];src=m["sources"][str(i)];assert i in hashes
        for o in s["observations"]:
            y,v=o["year"],o["value"]
            a=dict(item=i,printed_page=s["printed_page"],pdf_page=s["pdf_page"],source_sha256=hashes[i],original_indicator=s["indicator"],author=m["author"],dataset="Gounaris")
            if v is None:assert o["raw"]=="—";ex.append(dict(a,year=y,raw="—",reason="printed dash"));continue
            ss.append(obs(s["indicator"]+":"+str(y),s["label"]+" — "+str(y),s["unit"],y,v,o["raw"],src,"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",m["rights"]["law"],"Ηλίας Π. Γούναρης, Η μεταλλευτική κίνησις της Ελλάδος κατά το 1913, Αρχιμήδης 1915, σ. "+str(s["printed_page"]),"Original units and measures; sales, exports and operating enterprises are not production totals.",a))
    assert len(ss)==24 and len(ex)==2
    assert {s["indicator"]:s["observations"][0]["value"] for s in ss if "OPERATING" in s["indicator"]}=={"MIN:GOUNARIS:1913:OPERATING:ENTERPRISES:1913":52,"MIN:GOUNARIS:1913:OPERATING:MINES:1913":44,"MIN:GOUNARIS:1913:OPERATING:QUARRIES:1913":8}
    write(M,dict(schema=1,acquisition=dict(artifact=16116659519,source_sha256=hashes),series=ss,excluded=ex,rights_evidence=m["rights"],scope="24 primary-source factual values, no scans or full textual reproduction."))
    # Independent XLSX XML extraction, no invented dates or geographic interpolation.
    b=Path(xlsx).read_bytes();assert len(b)==73691 and hashlib.md5(b).hexdigest()=="73ffd29d6b8f2d6c6c43ea20824b0c52" and digest(xlsx)=="8035c03034d844292d1c4864cb4db4437c64524438992b13cc0f9de46d3610c2"
    dc=read(datacite)["data"]["attributes"]
    assert dc["doi"].lower()=="10.34894/vfbjnd" and dc["titles"][0]["title"]=="Total Urban Population"
    assert any(r.get("rightsIdentifier","").lower()=="cc0-1.0" for r in dc["rightsList"])
    assert "current list of existing world countries" in dc["descriptions"][0]["description"]
    hd=read(handle);assert "10.34894/VFBJND".lower() in json.dumps(hd).lower()
    triples={(r["s"]["value"],r["p"]["value"],r["o"]["value"]) for r in read(rdf)["results"]["bindings"]}
    doi="https://doi.org/10.34894/VFBJND";f=doi+"#file-576077";terms="https://creativecommons.org/publicdomain/zero/1.0/"
    assert (doi,"https://schema.org/license",terms) in triples and (doi,"https://schema.org/distribution",f) in triples and (f,"https://schema.org/contentSize","73691") in triples
    ns={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(xlsx) as z:
        strings=["".join(t.text or "" for t in s.findall(".//s:t",ns)) for s in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        sh=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    def cells(row):
        out={}
        for c in row.findall("s:c",ns):
            v=c.find("s:v",ns)
            if v is None:continue
            assert c.find("s:f",ns) is None
            col=re.match(r"^[A-Z]+",c.attrib["r"]).group()
            out[col]=strings[int(v.text)] if c.attrib.get("t")=="s" else v.text
        return out
    rr={int(r.attrib["r"]):cells(r) for r in sh.findall(".//s:row",ns)}
    assert rr[1]["A"]=="Total Urban Population" and rr[2]["A"]=="in thousands" and rr[3]["D"]=="country name"
    gr={i:r for i,r in rr.items() if r.get("D")=="Greece"}
    assert len(gr)==15 and list(i for i,r in gr.items() if set(r)-set("ABCDEF"))==[1267]
    row=gr[1267];assert row["A"]=="cshapes/1503" and row["C"]=="300"
    found={int(rr[3][c]):(c,float(v) if "." in v else int(v),v) for c,v in row.items() if c not in "ABCDEF"}
    assert {y:x[1] for y,x in found.items()}==dict(zip(range(1500,2001,50),[142,180,233,213,192,230,298,335.8,661,1873,3129]))
    us=[]
    for y,(c,v,raw) in sorted(found.items()):
        attr=dict(dataset="Clio",sheet="Data",cell=c+"1267",row=1267,webmapper_code=row["A"],ccode=300,geometry_start=1946,geometry_end=2012,geography="current country reference; mapping validity is not observation validity",file_id=576077)
        us.append(obs("CLIO:URBAN:GR:"+str(y),"Αστικός πληθυσμός Ελλάδας — "+str(y),"thousand persons",y,v,raw,doi,"CC0 1.0 dataset",terms,"Jonathan Fink-Jensen, Total Urban Population, Clio Infra, DOI 10.34894/VFBJND","Historical estimates in 50-year intervals; current country geography, not historical state borders. No interpolation.",attr))
    write(U,dict(schema=1,acquisition=dict(artifact=16117427447,md5=hashlib.md5(b).hexdigest(),sha256=digest(xlsx),metadata_artifacts=[16117625185,16116659519]),series=us,empty_map_rows=[i for i in gr if i!=1267],scope="Greece only, 11 nonblank observations, no interpolation."))
    n=read(network);assert digest(network)=="f71620c3fedbab855f4032e11aad3785c5eacbbf74cfb5fc46af300e1af4a9fd"
    assert n["stats"]["person_pairs_with_overlapping_catalogue_intervals"]==1903 and n["stats"]["person_pair_issuer_overlaps"]==2025
    for name,h in n["input_sha256"].items():assert digest(A/name)==h
    write(N,n)
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(281,527368,16020,192)
    for p,label,domain,n,kind,coverage in [(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Ιθάκης και Κραναίας","social",77,"official_statistical_source","1923"),(M,"Γούναρης — μεταλλευτική κίνηση 1903–1913","economy",24,"historical_primary_statistics","1903–1913"),(U,"Clio Infra — αστικός πληθυσμός Ελλάδας","social",11,"historical_demographic_estimate","1500–2000")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-045"},retrieval="Pinned artifacts and source verification",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(284,527480,16132,195)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
