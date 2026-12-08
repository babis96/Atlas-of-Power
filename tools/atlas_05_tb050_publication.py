#!/usr/bin/env python3
"""TB050: publish reconciled Kozani census, dated mining facts and pre-1950 Clio only."""
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
import json,sys,hashlib,zipfile,xml.etree.ElementTree as ET,re,math
from pathlib import Path
from decimal import Decimal as D
K=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p48_49_kailaria.json")
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p49_50_kozanis.json")
M=A/"gounaris_mining_report_1910_004.json"
L=A/"clio_life_expectancy_greece.json"
def census(pdf,filename,path,code,province,expected,n,ns,nd):
    e=read(A/filename);assert e["province"]==province
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=[0,0,0];seen=set();rows=[];excluded=[];inferred=[]
    flags={(x["community_number"],x["column"]):x for x in e.get("inferred",[])}
    for g in e["groups"]:
        num,page=g["community_number"],g["pdf_page"]
        assert page in e["source"]["pdf_pages"]
        if g.get("printed_subtotal") is not None:
            assert [sum(x[i] or 0 for x in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"]
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=page,printed_page=page-21,prefecture="Κοζάνης",province=province,community_number=num,printed_number=g.get("printed_number",num),administrative_heading=g.get("heading",g.get("settlement")),administrative_kind=g.get("administrative_kind","community"),settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if v is None:
                    excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                totals[col-1]+=v
                s=obs(f"ELSTAT:REF1923:IV:{code}:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, {province} (1923)","persons",1923,v,str(v),e["source"]["url"]+f"#page={page}","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms",f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","Settlement leaf; alternative measures not additive; printed dash excluded.",attr)
                s["frequency"]="census"
                if (num,col) in flags:
                    f0=flags[(num,col)];assert v==f0["value"] and col==1 and v==t-f
                    s["observations"][0]["state"]="inferred_from_printed_total";s["observations"][0]["raw"]=f0["reason"];inferred.append(f0)
                rows.append(s)
    assert totals==expected==e["printed_province_total"] and (len(rows),len(seen),len(excluded))==(n,ns,nd)
    assert len(inferred)==len(flags)
    write(path,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=e["source"]["pdf_pages"]),series=rows,excluded=excluded,inferred=inferred,counts=dict(rows=n,series=n,settlements=ns,excluded_cells=nd),printed_province_total=totals,policy=e["policy"]))
    return totals
def mining(source):
    m=read(A/"tb050-gounaris-1910-staged.json");old=read(A/"tb044-gounaris-mining-staged.json");prior=read(A/"tb046-gounaris-1910-staged.json")
    assert old["rights"]["death_year"]==1954 and old["rights"]["term_end"]=="2024-12-31"
    di={r["key"]:r for r in read(source)};h="5df6200d579af528c81d7738831f9e69af69bbd47b0ce293956116e8768d1b01"
    assert di["gounaris-1079"]["http"]==200 and di["gounaris-1079"]["sha256"]==h==m["source"]["sha256"]
    assert m["source"]["visual_review"] and len(m["rows"])==25
    def key(x):return (x["entity"],x["measure"],x["year"],x.get("destination"))
    prev=[x for n in ("tb046","tb047","tb048") for x in read(A/(n+"-gounaris-1910-staged.json"))["rows"]]
    assert len({key(x) for x in m["rows"]})==25 and not ({key(x) for x in prev}&{key(x) for x in m["rows"]})
    tab=[x for x in m["rows"] if x.get("printed_total_tonnes")]
    assert len(tab)==6 and sum(D(str(x["value"])) for x in tab)==D("307207.566")
    assert all(int(x["raw"].replace(".",""))==int(D(str(x["value"]))*1000) for x in tab)
    ss=[]
    for x in m["rows"]:
        p=x["printed_page"];y=x["year"];assert x["item"]==1079 and p in (51,52) and x["pdf_page"]==p-49
        attrs=dict(dataset="Gounaris1910",entity=x["entity"],measure=x["measure"],item=1079,printed_page=p,pdf_page=x["pdf_page"],source_sha256=h,author=prior["author"],original_status=x["status"])
        attrs.update({k:v for k,v in x.items() if k in ("date_basis","printed_total_tonnes","scope","unit_conversion")})
        s=obs(x["id"],x["measure"]+" — "+x["entity"]+" ("+str(y)+")",x["unit"],y,x["value"],x["raw"],m["source"]["url"]+"#page="+str(x["pdf_page"]),"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",old["rights"]["law"],prior["publication"]+", σ. "+str(p),m["checks"]["scope"],attrs)
        ss.append(s)
    write(M,dict(schema=1,acquisition=dict(artifact=16119373928,source_sha256=h,printed_pages=[51,52]),series=ss,rights_evidence=old["rights"],scope=m["checks"]["scope"],checks=m["checks"]))
def clio(folder,metadata):
    folder,metadata=Path(folder),Path(metadata);md=read(metadata/"report.json");r=read(folder/"report.json")
    assert len(r)==6 and all(x["state"]=="checksum_verified" for x in r)
    expected={"AFNO6I":("female","Female life expectancy at Birth",575911),"QJRBX9":("male","Male life Expectancy at Birth",575975),"RFRR6D":("total","Life Expectancy at Birth (Total)",576044)}
    wpp=read(Path("docs/atlas-04/un_wpp_estimates.json"))["series"];wdi=read(Path("docs/atlas-04/wdi_social_health_3.json"))["series"]
    wpp_ids={"female":"WPP2024:LExFemale","male":"WPP2024:LExMale","total":"WPP2024:LEx"}
    wdi_ids={"female":"SP.DYN.LE00.FE.IN","male":"SP.DYN.LE00.MA.IN","total":"SP.DYN.LE00.IN"}
    ns={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main","w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    ss=[];overlap=[];coverage={};evidence=[]
    for ds in md["clio"][3:]:
        suffix=ds["doi"].split("/")[-1];sex,title,fid=expected[suffix];assert ds["file_gate"] and ds["datacite_cc0"]
        doc=None;wb=None
        for f in ds["files"]:
            p=folder/f["name"];x=next(x for x in r if x["file_id"]==f["id"]);assert x["doi"]==ds["doi"]
            assert len(p.read_bytes())==f["size"] and hashlib.sha1(p.read_bytes()).hexdigest()==f["checksum"]["value"]==x["sha1"] and digest(p)==x["sha256"]
            evidence.append(dict(file_id=f["id"],name=f["name"],sha1=x["sha1"],sha256=x["sha256"],doi=ds["doi"]))
            if f["name"].endswith(".docx"):doc=p
            elif f["id"]==fid:wb=p
        assert doc and wb
        with zipfile.ZipFile(doc) as z:
            txt=" ".join(t.text or "" for t in ET.fromstring(z.read("word/document.xml")).findall(".//w:t",ns))
        txt=" ".join(txt.split())
        assert "Life Expectancy" in txt and "number of years" in txt
        if sex=="male":assert "total population" in txt.lower() # source description inconsistency, not silently fixed
        if sex=="total":assert "Richard Zijdeman" in txt and "UN_WPP2013" in txt and "OECD" in txt
        with zipfile.ZipFile(wb) as z:
            strings=["".join(t.text or "" for t in x.iter("{"+ns["s"]+"}t")) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))]
            root=ET.fromstring(z.read("xl/worksheets/sheet1.xml"));rr={}
            for row in root.findall(".//s:row",ns):
                cells={}
                for c in row.findall("s:c",ns):
                    v=c.find("s:v",ns)
                    if v is not None and v.text is not None:
                        assert c.find("s:f",ns) is None
                        cells[re.fullmatch(r"([A-Z]+)[0-9]+",c.attrib["r"]).group(1)]=strings[int(v.text)] if c.attrib.get("t")=="s" else v.text
                rr[int(row.attrib["r"])]=cells
        # The total workbook title is checked against the actual source, not DataCite alone.
        assert "life expectancy" in rr[1]["A"].lower() and "years" in rr[2]["A"].lower()
        assert (sex=="total" or rr[1]["A"]==title)
        gr=[(i,x) for i,x in rr.items() if x.get("D")=="Greece"]
        populated=[(i,x) for i,x in gr if set(x)-set("ABCDEF")]
        assert len(gr)==15 and len(populated)==1 and populated[0][0]==1267
        row=populated[0][1];assert row["A"]=="cshapes/1503" and row["C"]=="300"
        values=sorted((int(rr[3][k]),float(v),k,v) for k,v in row.items() if k not in "ABCDEF")
        assert len(values)==(77 if sex=="total" else 5)
        coverage[sex]=dict(count=len(values),start=values[0][0],end=values[-1][0],workbook_title=rr[1]["A"],unit=rr[2]["A"],empty_map_rows=14)
        prior={int(o["year"]):o["value"] for s in wpp if s["indicator"]==wpp_ids[sex] for o in s["observations"]}
        pw={int(o["year"]):o["value"] for s in wdi if s["indicator"]==wdi_ids[sex] for o in s["observations"]}
        for year,value,col,raw in values:
            attrs=dict(dataset="Clio",file_id=fid,sheet="Data",cell=col+"1267",sex=sex,country="Greece",ccode=300,geography="modern country reference",map_validity="1946–2012",methodology_version="2 (2014)" if sex=="total" else "1 (2012)")
            if year>=1950:
                assert year in prior
                overlap.append(dict(year=year,value=value,raw=raw,dimensions=attrs,doi=ds["doi"],wpp2024_value=prior[year],wdi_value=pw.get(year),wpp_indicator=wpp_ids[sex],wdi_indicator=wdi_ids[sex],reason="Concept and year already covered; different vintage, potential shared source lineage, not presumed numerical identity."));continue
            assert sex=="total" and year not in prior
            s=obs(f"CLIO:LIFEEXP:GRC:TOTAL:{year}",f"Clio — συνολικό προσδόκιμο ζωής στην Ελλάδα ({year})","years",year,value,raw,"https://doi.org/"+ds["doi"],"CC0-1.0","https://creativecommons.org/publicdomain/zero/1.0/","Richard Zijdeman and Filipa Ribeiro da Silva, Clio Infra, Life Expectancy at Birth, version 2 (2014)","Historical period life expectancy estimates; mixed original sources; geography follows workbook; no interpolation and no implied historical borders.",attrs)
            s["frequency"]="irregular historical observations";ss.append(s)
    assert len(ss)==15 and len(overlap)==72
    assert [s["observations"][0]["year"] for s in ss]==[1877,1882,1887,1892,1897,1902,1907,1920,1922,1927,1928,1929,1932,1937,1940]
    write(L,dict(schema=1,acquisition=dict(artifact=16121223468,metadata_artifact=16120099407,files=evidence),series=ss,overlapping_observations=overlap,coverage=coverage,scope="Only pre-1950 total series indexed; 72 later values retained as source comparison, not duplicate independent observations. Male working paper abstract incorrectly mentions total population; workbook title and unit are sex-specific. Total workbook extends to 2011 despite nominal 2000 end."))
def normalize(pdf,source,folder,metadata):
    assert not any(p.exists() for p in (K,C,M,L))
    k=census(pdf,"tb049-refugees-kailaria-staged.json",K,"KAI48_49","Καϊλαρίων",[1698,2020,3718],87,29,0)
    c=census(pdf,"tb050-refugees-kozanis-staged.json",C,"KOZ49_50","Κοζάνης",[1699,1834,3533],149,50,1)
    old=read(Path("docs/atlas-04/elstat_refugees_1923_table_iv_p48_anaselitsa_grevena.json"))["printed_province_totals"]
    assert [k[i]+c[i]+sum(x[i] for x in old.values()) for i in range(3)]==[3938,4415,8353]
    mining(source);clio(folder,metadata)
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(291,527867,16519,202)
    for p,label,domain,n,kind,coverage in [(K,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Καϊλαρίων","social",87,"official_statistical_source","1923"),(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Κοζάνης","social",149,"official_statistical_source","1923"),(M,"Γούναρης — μεταλλευτική έκθεση 1910, Λοκρίδα και Αταλάντη","economy",25,"historical_primary_statistics","1901–1911"),(L,"Clio Infra — ιστορικό προσδόκιμο ζωής Ελλάδας","social",15,"historical_demographic_estimates","1877–1940")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-050"},retrieval="Pinned artifacts and source verification",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(295,528143,16795,206)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
