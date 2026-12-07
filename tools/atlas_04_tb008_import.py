#!/usr/bin/env python3
"""Normalize exact TB008 official artifacts. Numeric series only; blanks retained separately."""
import argparse,csv,datetime,hashlib,io,itertools,json,math,pathlib,re,subprocess,xml.etree.ElementTree as ET
from collections import defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
RUN=47773121394
ART={"finance":16038064631,"bis":16039840228,"eurostat":16039266179,"elstat":16038713308}
TERMS={"bis":"https://data.bis.org/help/legal","eurostat":"https://ec.europa.eu/eurostat/help/copyright-notice","oecd":"https://www.oecd.org/en/about/terms-conditions.html","ibrd":"https://financesone.worldbank.org/d/DS00047","elstat":"https://www.statistics.gr/en/web/guest/european-statistics-terms"}
RIGHTS={"bis":"BIS permitted use with attribution; no additional charge to users or endorsement","eurostat":"Eurostat reuse with attribution, subject to exceptions","oecd":"OECD reuse with attribution, subject to source-specific exceptions; Greece national FDI data","ibrd":"CC BY 4.0, World Bank Group Finances One DS00047","elstat":"ELSTAT statistical data reuse with attribution; factual values only, no reproduced image"}
HASH={"foreign_claims":"f77ba0d505bce76f6710750f70282a440aad43c6e064884955648c4e7a1cfc12","foreign_liabilities":"f43607d3435623fe05e50a36cb576e7886b5d9200d51868ba1ea35b00ef0e7ff","greek_bank_claims":"dc32bf00654ceb49ac21b7564c2d42aa004d79b9c51947105c4cec9d1aa6c1ef","demography":"9078ee0f5198f385a752a37ef260c556bf0aae9b0c84fcb271fe05880a08f402","unemployment":"d1b0a78bccc36cdc85544f37fe72c8118372a3fc2b1a657c55065a12576f39ae","poverty":"7815ae4b35ae917d9cf9527da440585b3d37eb203a64078f7fd42fe3de8616b6","oecd_fdi":"9616aa823c5fa54c5176c46c7d5d23fa7c726e2eacfdd66a79321fd0e6e67e8b","census_album":"06d7883c3a65a33a16eb3c3bca3fc4586bd8fec0885b7779ce6fc83f9c9f74ca"}
def checked(p,h):
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h,(str(p),"hash")
    return b
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,d):
    q=ROOT/p;q.parent.mkdir(parents=True,exist_ok=True)
    q.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def raw(base,source,key):
    folder=base/source;m=json.loads((folder/"manifest.json").read_text())
    a=next(x for x in m["results"] if x["id"]==key)
    assert a["sha256"]==HASH[key]
    return checked(folder/(key+".raw"),HASH[key]),a["url"]
def obs(p,v,r,flag=None,attrs=None):
    assert re.fullmatch(r"\d{4}(?:-Q[1-4])?",p)
    n=float(v);assert math.isfinite(n)
    return {"period":p,"year":int(p[:4]),"value":n,"raw":r,"state":"numeric_zero" if n==0 else "provisional_value" if flag and "p" in flag.lower() else "reported_value","flag":flag,"attributes":attrs}
def series(src,k,title,unit,freq,url,rr,**kw):
    assert rr and len({o["period"] for o in rr})==len(rr)
    return {"indicator":k,"title":title,"unit":unit,"frequency":freq,"source":url,"attribution":{"bis":"BIS locational banking statistics","eurostat":"European Commission Eurostat","oecd":"OECD FDI flows by counterpart area, BMD4; national data","elstat":"ELSTAT Population Census Album 1821–2021, historical General Statistical Service 1930 table"}[src]+"; retrieved 2026-12-07; reformatted by Atlas of Power","rights":RIGHTS[src],"terms":TERMS[src],"observations":sorted(rr,key=lambda x:x["period"]),**kw}
def envelope(src,ss,**kw):
    return {"schema":1,"retrieved":"2026-12-07","acquisition":{"run":RUN,"artifact":ART["finance" if src=="oecd" else src]},"series":ss,"counts":{"series":len(ss),"rows":sum(len(s["observations"]) for s in ss)} ,**kw}
def bis(base):
    out=[]
    titles={"foreign_claims":"Cross-border claims of reporting banks on residents of Greece","foreign_liabilities":"Cross-border liabilities of reporting banks to residents of Greece","greek_bank_claims":"Cross-border claims of banks located in Greece on all counterpart countries"}
    for k,n in [("foreign_claims",195),("foreign_liabilities",195),("greek_bank_claims",91)]:
        b,url=raw(base,"bis",k);assert b"<!DOCTYPE" not in b and b"<!ENTITY" not in b
        ss=[s for s in ET.fromstring(b).iter() if s.tag.split("}")[-1]=="Series"];assert len(ss)==1
        s=ss[0];rr=[obs(x.attrib["TIME_PERIOD"],x.attrib["OBS_VALUE"],x.attrib["OBS_VALUE"],x.attrib.get("OBS_STATUS"),x.attrib) for x in s]
        assert len(rr)==n and s.attrib["FREQ"]=="Q" and s.attrib["L_MEASURE"]=="S"
        out.append(series("bis",url.rsplit("/",1)[1],titles[k],"million USD, stocks","quarterly",url,rr,dimensions=s.attrib,source_table="https://data.bis.org/topics/LBS/tables-and-dashboards/BIS%2CLBS_A6_2%2C1.0",sha256=HASH[k]))
    return envelope("bis",out)
def euro(base):
    out=[]
    for k,n in [("demography",1480),("unemployment",51),("poverty",238)]:
        b,url=raw(base,"eurostat",k);d=json.loads(b);ids=d["id"];sizes=d["size"];assert ids[-1]=="time"
        axes=[];labels={}
        for name,size in zip(ids,sizes):
            cat=d["dimension"][name]["category"];idx=cat["index"];assert set(idx.values())==set(range(size))
            axes.append(sorted(idx,key=idx.get));labels[name]=cat.get("label",{})
        assert axes[ids.index("geo")]==["EL"] and axes[ids.index("freq")]==["A"]
        v=d["value"];flags=d.get("status",{});count=0
        for g,combo in enumerate(itertools.product(*axes[:-1])):
            dims=dict(zip(ids[:-1],combo));desc={i:labels[i].get(x,x) for i,x in dims.items()}
            if k=="demography":
                code=dims["indic_de"];unit="per 1000 persons" if code.endswith("RT") else "percent of EU population" if code.startswith("POPSHARE") else "persons"
            else:unit=desc["unit"]
            rr=[];blanks=[]
            for j,p in enumerate(axes[-1]):
                ix=g*sizes[-1]+j;value=v.get(str(ix));flag=flags.get(str(ix))
                if value is None:blanks.append(p);continue
                rr.append(obs(p,value,value,flag,{"flat_index":ix}));count+=1
            if rr:out.append(series("eurostat",k+":"+".".join(combo),d["label"]+" / "+" / ".join(desc[i] for i in ids[:-1] if i not in {"freq","geo","unit"}),unit,"annual",url,rr,dimensions=dims,dimension_labels=desc,blank_periods=blanks,dataset=k,sha256=HASH[k]))
        assert count==n
    assert len(out)==42
    return envelope("eurostat",out)
def fdi(base):
    b,url=raw(base,"finance","oecd_fdi")
    struct=checked(base/"structure/fdi_structure.raw","b4e7e5187764d31f2b982c9e6284c62e76dc3bac24fbb3acfd989583b2463e34")
    root=ET.fromstring(struct);lst=[x for x in root.iter() if x.tag.split("}")[-1]=="Codelist" and x.get("id")=="CL_AREA"];assert len(lst)==1
    labels={x.get("id"):next(n.text for n in x if n.tag.split("}")[-1]=="Name" and n.get("{http://www.w3.org/XML/1998/namespace}lang")=="en") for x in lst[0] if x.tag.split("}")[-1]=="Code"}
    rows=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))));assert len(rows)==63450
    keys=["REF_AREA","MEASURE","UNIT_MEASURE","MEASURE_PRINCIPLE","ACCOUNTING_ENTRY","TYPE_ENTITY","FDI_COMP","SECTOR","COUNTERPART_AREA","LEVEL_COUNTERPART","ACTIVITY","FREQ","FDI_COLLECTION_ID"]
    grouped=defaultdict(list);missing=defaultdict(list)
    for x in rows:
        if x["TYPE_ENTITY"]!="ALL" or x["ACCOUNTING_ENTRY"]!="NET_FDI":continue
        assert all(x[k]==v for k,v in {"REF_AREA":"GRC","MEASURE":"T_FA_F","UNIT_MEASURE":"USD_EXC","FDI_COMP":"D","SECTOR":"S1","LEVEL_COUNTERPART":"IMC","ACTIVITY":"_T","FREQ":"A","FDI_COLLECTION_ID":"CTRY_IND","UNIT_MULT":"6","CURRENCY":"USD","CONF_STATUS":"F"}.items())
        assert x["MEASURE_PRINCIPLE"] in {"DI","DO"}
        k=tuple(x[a] for a in keys)
        if x["OBS_VALUE"]=="":missing[k].append(x["TIME_PERIOD"]);continue
        grouped[k].append(obs(x["TIME_PERIOD"],x["OBS_VALUE"],x["OBS_VALUE"],x["OBS_STATUS"],x))
    out=[]
    for k,rr in sorted(grouped.items()):
        dims=dict(zip(keys,k));label=labels[dims["COUNTERPART_AREA"]];direction="Inward" if dims["MEASURE_PRINCIPLE"]=="DI" else "Outward"
        out.append(series("oecd",".".join(k),direction+" net FDI flows — "+label,"million USD, current exchange rates","annual",url,rr,dimensions=dims,blank_periods=missing[k],sha256=HASH["oecd_fdi"],scope="All resident units; directional principle; immediate counterpart; country and regional totals overlap and must not be summed"))
    assert len(out)==542 and sum(len(s["observations"]) for s in out)==6980
    return out,{"raw_rows":63450,"selected_rows":7050,"numeric":6980,"zeros":4149,"blanks":70,"all_blank_series":2}
def loans(base):
    p=base/"loans";d=json.loads(checked(p/"greece-loans.json","3e1f1b1684b51d9b6ae17af843ce41d6962830e2439f3ea7d1e01d822e89cc5f"))
    seen=set();rr=[]
    for page in d["pages"]:
        skip=int(page["url"].rsplit("=",1)[1]);raw=checked(p/("page-"+str(skip)+".json"),page["sha256"]);x=json.loads(raw)
        assert x["count"]==9557 and len(x["data"])==page["rows"]
        for a in x["data"]:
            assert a["loan_number"] not in seen and a["end_of_period"]=="30-Nov-2026"
            seen.add(a["loan_number"])
            if a["country_code"]=="GR":rr.append(a)
    assert len(seen)==9557 and rr==d["greek_rows"] and len(rr)==17
    projs={x["id"] for x in read("docs/atlas-03/worldbank-projects.json")["records"]}
    assert {x["project_id"] for x in rr}==projs
    records=[{"id":x["loan_number"],"approval_date":datetime.datetime.strptime(x["board_approval_date"],"%d-%b-%Y").date().isoformat(),"original":x} for x in rr]
    return {"schema":1,"data_as_of":"2026-11-30","source":"https://financesone.worldbank.org/d/DS00047","terms":TERMS["ibrd"],"rights":RIGHTS["ibrd"],"attribution":"World Bank Group, IBRD Statement of Loans and Guarantees, latest available snapshot, accessed 2026-12-07","acquisition":{"run":47773404969,"artifact":16039542400,"global_rows":9557,"pages":d["pages"]},"records":records,"scope":"Loan-level financial measures; linked to existing projects by project_id; do not sum projects and loans."}
def census(base):
    b,url=raw(base,"elstat","census_album");assert b.startswith(b"%PDF-")
    # Transcribed from the rendered original table, PDF page 12 / printed p.23.
    values=[(1821,938765),(1828,753400),(1838,752077),(1839,823773),(1840,850246),(1841,861019),(1842,853005),(1843,915059),(1844,930295),(1845,960238),(1848,986731),(1853,1035527),(1856,1062627),(1861,1096810),(1870,1457894),(1879,1679470),(1889,2187208),(1896,2433806),(1907,2631952),(1920,5531474),(1928,6204684)]
    rr=[{**obs(str(y),v,str(v)),"state":"historical_estimate" if y==1821 else "reported_value","flag":"retrospective estimate from 1828 census" if y==1821 else None} for y,v in values]
    return envelope("elstat",[series("elstat","census_1930_table1","Πληθυσμός Ελλάδας — ιστορικές απογραφές (πίνακας 1930)","persons","census years",url+"#page=12",rr,scope="Territorial boundaries differ by census; 1920 includes historical territory; 1821 retrospective estimate. Original table values, not harmonized modern borders.",sha256=HASH["census_album"],printed_page=23,pdf_page=12)])
def normalize(base):
    files=[("bis_lbs","BIS — διασυνοριακές τραπεζικές απαιτήσεις","economic",bis(base)),("eurostat_social","Eurostat — δημογραφία, ανεργία και φτώχεια","social",euro(base)),("ibrd_loans","IBRD — δάνεια, εκταμιεύσεις και ακυρώσεις","economic",loans(base)),("elstat_census_historical","ΕΛΣΤΑΤ — ιστορικές απογραφές 1821–1928","social",census(base))]
    fd,coverage=fdi(base)
    for i in range(0,len(fd),90):
        files.append(("oecd_fdi_"+str(i//90+1),"OECD — καθαρές ροές ΑΞΕ ανά αντισυμβαλλόμενο ("+str(i//90+1)+")","economic",envelope("oecd",fd[i:i+90],coverage=coverage)))
    manifest=[]
    for cid,label,domain,d in files:
        p="docs/atlas-04/"+cid+".json";assert not (ROOT/p).exists();write(p,d)
        manifest.append({"id":cid,"path":p,"label":label,"domain":domain,"rows":d.get("counts",{}).get("rows",len(d.get("records",[]))),"adapter":"ibrd_loans" if cid=="ibrd_loans" else "external_economics"})
    assert sum(x["rows"] for x in manifest)==9268
    write("docs/atlas-04/tb008-external-manifest.json",{"schema":1,"collections":manifest,"fdi_coverage":coverage,"counts":{"rows":9268,"loans":17,"bis":481,"eurostat":1769,"fdi":6980,"census":21}})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip);m=read("docs/atlas-04/tb008-external-manifest.json")
    for p in m["collections"]:
        cid=p["id"];path=p["path"];d=read(path);blob=git("rev-parse",ref+":"+path)
        assert cid not in {x["id"] for x in c["collections"]} and git("hash-object",path)==blob
        rows=d.get("series",d.get("records"));rights=d.get("rights",rows[0].get("rights"))
        c["collections"].append({"id":cid,"label":p["label"],"path":path.removeprefix("docs/"),"adapter":p["adapter"],"domain":p["domain"],"commit":ref,"blob":blob,"rights":rights,"count":p["rows"],"unit":"loan records" if cid=="ibrd_loans" else "numeric observations","origin_path":path})
        s["entries"].extend({"id":cid+":"+v.get("indicator",v.get("id")),"collection":cid,"url":v.get("source",d.get("source")),"rights":rights,"terms":v.get("terms",d.get("terms")),"kind":"official_source"} for v in rows)
        s["counts"][cid]=len(rows)
        i["entries"].append({"id":cid.replace("_","-"),"title":p["label"],"url":rows[0].get("source",d.get("source")),"domain":p["domain"],"coverage":"see collection","scope":p["label"],"status":"integrated","rights":rights,"collection":cid,"provenance":{"type":"official_source","batch":"ATLAS-MASTER-TB-008"},"retrieval":"Exact verified artifact; source dimensions and financial semantics retained","evidence":{**d["acquisition"],"data_commit":ref,"rows":p["rows"]}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
