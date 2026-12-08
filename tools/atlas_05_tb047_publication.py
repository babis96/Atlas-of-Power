#!/usr/bin/env python3
"""TB047: publish Sami, mining facts and nonduplicate Clio observations; no original scan distribution."""
import json,hashlib,subprocess,sys,collections,zipfile,xml.etree.ElementTree as ET,re,math
from pathlib import Path
R=Path("docs/atlas-02");A=Path("docs/atlas-05")
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p47_sami.json")
M=A/"gounaris_mining_report_1910_002.json"
N=A/"clio_total_population_greece.json"
def read(p):return json.loads(Path(p).read_bytes())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def obs(ind,title,unit,year,value,raw,source,rights,terms,attribution,scope,attrs):
    assert isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0
    return dict(indicator=ind,title=title,unit=unit,frequency="annual" if attrs.get("dataset")!="Clio" else "50-year observations",source=source,attribution=attribution,rights=rights,terms=terms,scope=scope,dimensions=attrs,observations=[dict(year=year,period=str(year),value=value,raw=raw,state="reported_value",attributes=attrs)])
def normalize(pdf,diag,clio,meta,registry):
    assert not any(p.exists() for p in (C,M,N))
    e=read(A/"tb047-refugees-sami-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=[0,0,0];seen=set();series=[];excluded=[];checks=0
    assert [g["community_number"] for g in e["groups"]]==list(range(1,24))
    for g in e["groups"]:
        num,page=g["community_number"],g["pdf_page"]
        assert page==47
        if g["printed_subtotal"] is not None:
            assert [sum((r[i] or 0) for r in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];checks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=page,printed_page=page-21,prefecture="Κεφαλληνίας",province="Σάμης",community_number=num,administrative_heading=g["heading"],administrative_kind="community",settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if v is None:
                    assert num in (6,19) and col==1;excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                totals[col-1]+=v
                series.append(obs(f"ELSTAT:REF1923:IV:SAMI47:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, Σάμης (1923)","persons",1923,v,str(v),e["source"]["url"]+f"#page={page}","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms",f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","Settlement leaf; alternative measures not additive; printed dash excluded.",attr))
                series[-1]["frequency"]="census"
                if num==12 and col==2:
                    assert (name,m,v,t)==("Κομιτάτα",8,32,40)
                    series[-1]["observations"][0]["state"]="inferred_from_printed_total"
                    series[-1]["observations"][0]["raw"]="faint numeral; 40 minus 8"
    assert totals==e["printed_province_total"]==[407,1111,1518] and (len(seen),len(series),len(excluded),checks)==(46,134,4,6)
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[47]),series=series,excluded=excluded,counts=dict(rows=134,series=134,settlements=46,excluded_cells=4),printed_province_total=totals,printed_prefecture_total=e["printed_prefecture_total"],policy=e["policy"]))
    prior=read(A/"tb046-gounaris-1910-staged.json");m=read(A/"tb047-gounaris-1910-staged.json");old=read(A/"tb044-gounaris-mining-staged.json")
    assert old["rights"]["death_year"]==1954 and old["rights"]["term_end"]=="2024-12-31"
    dd={x["key"]:x for x in read(diag)}
    assert all(dd["gounaris-"+i]["sha256"]==h and dd["gounaris-"+i]["http"]==200 for i,h in m["source_fingerprints"].items())
    assert len(m["rows"])==66 and len({(x["entity"],x["measure"],x["year"]) for x in m["rows"]})==66
    assert not ({(x["entity"],x["measure"],x["year"]) for x in m["rows"]}&{(x["entity"],x["measure"],x["year"]) for x in prior["rows"]})
    ss=[]
    for x in m["rows"]:
        i=str(x["item"]);p=x["printed_page"];y=x["year"];v=x["value"]
        assert i in m["source_fingerprints"] and x["pdf_page"]==p-(26 if i=="1073" else 60)
        attr=dict(dataset="Gounaris1910",entity=x["entity"],measure=x["measure"],item=int(i),printed_page=p,pdf_page=x["pdf_page"],source_sha256=m["source_fingerprints"][i],author=prior["author"],original_status=x["status"])
        attr.update({k:v for k,v in x.items() if k in ("printed_table_row","printed_table_column","date_basis")})
        src="https://dspace.lib.ntua.gr/xmlui/handle/123456789/"+i
        s=obs(x["id"],x["measure"]+" — "+x["entity"]+" ("+str(y)+")",x["unit"],y,v,x["raw"],src,"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",old["rights"]["law"],prior["publication"]+", σ. "+str(p),m["scope"],attr)
        s["observations"][0]["state"]=x["status"]
        ss.append(s)
    assert sum(x["entity"]=="ANGLOGREEK_BOTH_MINES" for x in m["rows"])==32
    write(M,dict(schema=1,acquisition=dict(artifact=16116647886,source_sha256=m["source_fingerprints"]),series=ss,rights_evidence=old["rights"],scope=m["scope"],checks=m["checks"]))
    # Verify both public files against independently acquired official metadata.
    clio=Path(clio);meta=Path(meta)
    dataset=read(meta/"dataset.json")["data"]["latestVersion"]
    assert dataset["license"]["rightsIdentifier"]=="CC0-1.0"
    assert read(meta/"datacite.json")["data"]["id"].lower()=="10.34894/hw27bu"
    files={f["dataFile"]["id"]:f["dataFile"] for f in dataset["files"]}
    for fid,name,h in [(576061,"Total_Population.docx","40efce9ddd94d66639eb48235c39f1b33afc6a076912ca5e132d97f94b6cece5"),(576062,"Total_Population-historical.xlsx","6f886743fba78e8409c02e9961e35504bded6e1bfe438f60f84bd86537d76f0a")]:
        p=clio/name;f=files[fid];assert f["filename"]==name and f["checksum"]["type"]=="SHA-1"
        assert hashlib.sha1(p.read_bytes()).hexdigest()==f["checksum"]["value"] and digest(p)==h
    ns={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(clio/"Total_Population-historical.xlsx") as z:
        strings=["".join(t.text or "" for t in x.iter("{"+ns["s"]+"}t")) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        root=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        rr={}
        for row in root.findall(".//s:row",ns):
            cells={}
            for c in row.findall("s:c",ns):
                v=c.find("s:v",ns)
                if v is not None and v.text is not None:
                    assert c.find("s:f",ns) is None
                    cells[re.fullmatch(r"([A-Z]+)[0-9]+",c.attrib["r"]).group(1)]=strings[int(v.text)] if c.attrib.get("t")=="s" else v.text
            rr[int(row.attrib["r"])]=cells
    assert rr[1]["A"]=="Total Population" and rr[2]["A"]=="in thousands"
    gr=[(i,r) for i,r in rr.items() if r.get("D")=="Greece"]
    populated=[(i,r) for i,r in gr if any(k not in "ABCDEF" for k in r)]
    assert len(populated)==1 and populated[0][0]==1267
    r=populated[0][1];assert r["A"]=="cshapes/1503" and r["C"]=="300"
    values=sorted((int(rr[3][k]),float(v),k,v) for k,v in r.items() if k not in "ABCDEF")
    assert len(values)==23
    economy=Path("docs/economy-data.js").read_text()
    mad=json.loads(economy.split("window.ATLAS_ECONOMY=",1)[1].strip().rstrip(";"))
    prev={int(x["year"]):x["population_thousands"] for x in mad["records"]}
    rows=[];overlap=[]
    scope="Historical estimates harmonized to modern country geography; not contemporary political territory. Shared Maddison lineage, non-independent. No interpolation."
    for year,value,col,raw in values:
        attrs=dict(dataset="Clio",file_id=576062,sheet="Data",cell=col+"1267",country="Greece",ccode=300,geography="modern country reference",map_validity="1946–2012",maddison_2023_value=prev.get(year))
        if prev.get(year) is not None and math.isclose(value,prev[year],rel_tol=0,abs_tol=1e-8):
            overlap.append(dict(year=year,value=value,raw=raw,cell=attrs["cell"],maddison_value=prev[year],reason="numerical overlap; retained provenance only"));continue
        row=obs(f"CLIO:TOTALPOP:GRC:{year}",f"Clio — συνολικός πληθυσμός Ελλάδας ({year})","thousand persons",year,value,raw,"https://doi.org/10.34894/HW27BU","CC0-1.0","https://creativecommons.org/publicdomain/zero/1.0/","Clio Infra, Total Population; Fink-Jensen, 2015 methodology",scope,attrs)
        row["frequency"]="irregular historical observations";rows.append(row)
    assert len(overlap)==17 and [x["observations"][0]["year"] for x in rows]==[1500,1600,1700,1800,1820,2000]
    write(N,dict(schema=1,acquisition=dict(artifact=16119144777,metadata_artifact=16119416857,doi="10.34894/HW27BU",file_ids=[576061,576062],workbook_sha256=digest(clio/"Total_Population-historical.xlsx"),methodology_sha256=digest(clio/"Total_Population.docx")),series=rows,overlapping_observations=overlap,empty_map_rows=len(gr)-1,scope=scope))
    r=read(registry);assert digest(registry)=="9fef77c9ce088a88f2d6aae61020b1fa2ec7b8e63bbd24b70643374fb1579b97"
    assert len(r["manifest_sha256"])==12 and len(r["hashes"])==107
    for name,h in r["manifest_sha256"].items():assert digest(A/name)==h
    write(A/"ocr_reference_exclusion_registry_002.json",r)
    p=read(Path("docs/atlas-04/elstat_refugees_1923_table_iv_p46_47_pali.json"))["printed_province_total"]
    ik=read(Path("docs/atlas-04/elstat_refugees_1923_table_iv_p46_ithaca_kranaia.json"))["printed_province_totals"]
    assert [totals[i]+p[i]+sum(v[i] for v in ik.values()) for i in range(3)]==e["printed_prefecture_total"]==[2766,4205,6971]
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(286,527559,16211,197)
    for p,label,domain,n,kind,coverage in [(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Σάμης","social",134,"official_statistical_source","1923"),(M,"Γούναρης — μεταλλευτική έκθεση 1910","economy",66,"historical_primary_statistics","1873–1910"),(N,"Clio Infra — συνολικός πληθυσμός Ελλάδας","social",6,"historical_demographic_estimates","1500–2000")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-047"},retrieval="Pinned artifacts and source verification",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]) )==(289,527765,16417,200)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
