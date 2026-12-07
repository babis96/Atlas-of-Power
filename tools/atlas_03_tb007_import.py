#!/usr/bin/env python3
"""Normalize TB007 exact artifacts. Distinct source measures, no duplicated series."""
import argparse,csv,hashlib,io,itertools,json,math,pathlib,re,subprocess,xml.etree.ElementTree as ET
from collections import defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
RUN=47770295143
RIGHTS={"bis":"BIS permitted use with citation; no implied endorsement or extra charge to users","oecd":"OECD reuse with attribution subject to source-specific exceptions; EU national accounts via Eurostat/ELSTAT","eurostat":"Eurostat reuse with attribution, subject to dataset exceptions","worldbank":"CC BY 4.0, World Bank Projects & Operations dataset"}
TERMS={"bis":"https://data.bis.org/help/legal","oecd":"https://www.oecd.org/en/about/terms-conditions.html","eurostat":"https://ec.europa.eu/eurostat/help/copyright-notice","worldbank":"https://datacatalog.worldbank.org/search/dataset/0037800/world-bank-projects-operations"}
ART={"bis":16038057844,"oecd":16038127515,"eurostat":16038575037,"worldbank":16036699633}
HASH={"credit_catalog":"aad84ec570df8ee3b22d83b5d8f09b00fad964ff1e3e33f0e038736a7dd696e8","credit_all":"2221a2f7d432072d8bcccbbd8f27f1b6ebf93cebb2896a4b3e76619ff4892e82","accounts":"6856f6b21b1911fdfaf55764c881a942ea73c3433d40a62d0a188b69c2049eba","bop_current":"e8a87d241e4dc45e879a25529fdbe794a34f52c6ca2c8ca0eb0a4acc5cd43f4a","bop_financial":"9892c2187056b03473d3fa6ae14123c943cd79b7bc72794655ce02bfece9538a","fdi_inward":"e52d03750ed06879e5d9b09b97633383e8cc480cbfb17e667762c58a393f9c7b","iip_direct":"870346cfd5fc2a5919393478892cbbda7f085ad6bcd5dd80d396b3b1bd87669c","government_revenue":"89087d633875fbac8c74ed22cf6d9532f32f00393394fe74dece7dc828371879","projects":"e1c7e9fbe45808eceb9caf9c8e57947496ecc785886e6aa6a4fbb67e95d3fc69"}
def load(folder,key):
    p=folder/(key+".raw");raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HASH[key]:raise ValueError("raw hash mismatch "+key)
    manifest=json.loads((folder/"manifest.json").read_text())
    row=next(x for x in manifest["results"] if x["id"]==key)
    if row["sha256"]!=HASH[key]:raise ValueError("manifest hash mismatch")
    return raw,row["url"]
def number(v):
    if v in ("",None):return None
    n=float(v)
    if not math.isfinite(n):raise ValueError("nonfinite")
    return n
def obs(period,value,raw,flag=None,attrs=None):
    if not re.fullmatch(r"\d{4}(?:-Q[1-4])?",period):raise ValueError(period)
    return {"period":period,"year":int(period[:4]),"value":value,"raw":raw,"state":"api_null" if value is None else "provisional_value" if flag=="P" or flag=="p" else "reported_value","flag":flag,"attributes":attrs}
def series(source,indicator,title,unit,freq,url,rows,**kw):
    if not rows or len({x["period"] for x in rows})!=len(rows):raise ValueError("empty or duplicate series "+indicator)
    return {"indicator":indicator,"title":title,"unit":unit,"frequency":freq,"source":url,"attribution":{"bis":"BIS, Total credit to the non-financial sector","oecd":"OECD, Annual GDP and components, ELSTAT/Eurostat acknowledged","eurostat":"European Commission, Eurostat"}[source]+"; retrieved 2026-12-07; reformatted by Atlas of Power","rights":RIGHTS[source],"terms":TERMS[source],"observations":sorted(rows,key=lambda x:x["period"]),**kw}
def envelope(source,ss,**kw):
    assert len({s["indicator"] for s in ss})==len(ss)
    return {"schema":1,"retrieved":"2026-12-07","acquisition":{"run":RUN,"artifact":ART[source]},"series":ss,"counts":{"series":len(ss),"rows":sum(len(s["observations"]) for s in ss),"non_null":sum(x["value"] is not None for s in ss for x in s["observations"])},**kw}
DIMS=["FREQ","BORROWERS_CTY","TC_BORROWERS","TC_LENDERS","VALUATION","UNIT_TYPE","TC_ADJUST"]
def xmlseries(raw):
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:raise ValueError("XML declaration")
    return [s for s in ET.fromstring(raw).iter() if s.tag.split("}")[-1]=="Series"]
def bis(folder,prior):
    raw,url=load(folder,"credit_all");cat,_=load(folder,"credit_catalog")
    key=lambda s:".".join(s.attrib[k] for k in DIMS)
    ss=xmlseries(raw);keys={key(s) for s in ss}
    assert len(ss)==len(keys)==25 and keys=={key(s) for s in xmlseries(cat)}
    prev={s["indicator"]:s for s in prior["series"]};assert set(prev)<=keys
    out=[];overlap=[]
    for s in ss:
        k=key(s);a=s.attrib.copy();assert a["FREQ"]=="Q" and a["BORROWERS_CTY"]=="GR"
        unit={("367","0"):"% GDP",("USD","9"):"billion USD",("EUR","9"):"billion EUR"}[(a["UNIT_MEASURE"],a["UNIT_MULT"])]
        rows=[obs(x.attrib["TIME_PERIOD"],number(x.attrib.get("OBS_VALUE")),x.attrib.get("OBS_VALUE"),x.attrib.get("OBS_STATUS"),x.attrib.copy()) for x in s]
        if k in prev:
            old={x["period"]:x["value"] for x in prev[k]["observations"]}
            new={x["period"]:x["value"] for x in rows}
            overlap.append({"indicator":k,"old_count":len(old),"new_count":len(new),"changed_values":sum(old[p]!=new[p] for p in old.keys()&new.keys()),"added_periods":sorted(new.keys()-old.keys()),"removed_periods":sorted(old.keys()-new.keys())})
            assert old==new
            continue
        out.append(series("bis",k,a["TITLE_TS"],unit,"quarterly",url,rows,dimensions=a,sha256=HASH["credit_all"]))
    d=envelope("bis",out,catalogue_series=25,excluded_overlap=overlap)
    assert d["counts"]["rows"]==3474 and len(out)==21
    return d
def oecd(folder,prior):
    raw,url=load(folder,"accounts");groups=defaultdict(list)
    for x in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        assert all(x[k]==v for k,v in {"FREQ":"A","REF_AREA":"GRC","SECTOR":"S1","COUNTERPART_SECTOR":"S1","UNIT_MEASURE":"XDC","PRICE_BASE":"V","TRANSFORMATION":"N","UNIT_MULT":"6","CURRENCY":"EUR","CONF_STATUS":"F","TABLE_IDENTIFIER":"T0102"}.items())
        groups[x["TRANSACTION"]].append(x)
    assert set(groups)=={"P3","P5","P51G","P52","P53"}
    titles={"P3":"Final consumption expenditure","P5":"Gross capital formation","P52":"Changes in inventories","P53":"Acquisitions less disposals of valuables"}
    old=next(x for x in prior["series"] if x["indicator"]=="P51G")
    assert {x["period"]:x["value"] for x in old["observations"]}=={x["TIME_PERIOD"]:number(x["OBS_VALUE"]) for x in groups.pop("P51G")}
    out=[]
    for k,rr in groups.items():
        assert len(rr)==31 and {x["TIME_PERIOD"] for x in rr}=={str(y) for y in range(1995,2026)}
        assert all(x["INSTR_ASSET"]=={"P3":"_Z","P5":"N1G","P52":"N12G","P53":"N13G"}[k] and x["ACTIVITY"]==("_Z" if k=="P3" else "_T") for x in rr)
        rows=[obs(x["TIME_PERIOD"],number(x["OBS_VALUE"]),x["OBS_VALUE"],x["OBS_STATUS"],x) for x in rr]
        out.append(series("oecd",k,titles[k],"million EUR, current prices","annual",url,rows,sha256=HASH["accounts"]))
    return envelope("oecd",out,excluded_overlap=["P51G"])
def eurostat(folder):
    out=[]
    for key in ["bop_current","bop_financial","fdi_inward","iip_direct","government_revenue"]:
        raw,url=load(folder,key);d=json.loads(raw);ids=d["id"];sizes=d["size"]
        assert len(ids)==len(set(ids))==len(sizes) and ids[-1]=="time"
        axes=[];labels={}
        for name,n in zip(ids,sizes):
            cat=d["dimension"][name]["category"];idx=cat["index"]
            if isinstance(idx,list):idx={x:i for i,x in enumerate(idx)}
            assert set(idx.values())==set(range(n))
            axes.append(sorted(idx,key=idx.get));labels[name]=cat.get("label",{})
        assert axes[ids.index("geo")]==["EL"] and axes[ids.index("freq")]==["A"]
        n=sizes[-1];value=d["value"];flags=d.get("status",{})
        def get(a,i):return a.get(str(i)) if isinstance(a,dict) else a[i] if i<len(a) else None
        seen_values=0
        for g,combo in enumerate(itertools.product(*axes[:-1])):
            dims=dict(zip(ids[:-1],combo));labels2={k:labels[k].get(v,v) for k,v in dims.items()}
            unit=labels2.get("currency",labels2.get("unit"));assert unit
            code=key+":"+".".join(combo);title=" / ".join([d["label"],*[labels2[k] for k in ("bop_item","stk_flow","na_item") if k in dims]])
            rows=[]
            for j,period in enumerate(axes[-1]):
                i=g*n+j;v=get(value,i);flag=get(flags,i)
                if v is not None:assert type(v) in (int,float) and math.isfinite(v);seen_values+=1
                row=obs(period,v,v,flag,{"flat_index":i})
                if v is None:row["state"]="not_returned"
                rows.append(row)
            out.append(series("eurostat",code,title,unit,"annual",url,rows,dimensions=dims,dimension_labels=labels2,sha256=HASH[key],updated=d.get("updated"),dataset=key))
        assert seen_values==sum(v is not None for v in (value.values() if isinstance(value,dict) else value))
    d=envelope("eurostat",out);assert d["counts"]=={"series":16,"rows":516,"non_null":370}
    return d
def projects(folder):
    raw,url=load(folder,"projects");d=json.loads(raw);assert int(d["total"])==len(d["projects"])==17
    def amount(x):
        if x is None or x=="":return None
        assert re.fullmatch(r"\d[\d,]*",str(x))
        return int(str(x).replace(",",""))
    records=[]
    for k,x in d["projects"].items():
        assert k==x["id"] and re.fullmatch(r"P\d{6}",k) and x["countryname"]==["Hellenic Republic"]
        date=x["boardapprovaldate"][:10];assert re.fullmatch(r"\d{4}-\d{2}-\d{2}",date)
        records.append({"id":k,"title":x["project_name"],"country":x["countryname"],"approval_date":date,"status":x["status"],"product_line":x["prodline"],"currency":"USD","reported_amounts":{k:amount(x.get(k)) for k in ["totalamt","ibrdcommamt","idacommamt","grantamt"]},"amount_semantics":"Project registry reported total and commitments; not disbursements. Missing fields are null.","beneficiary":None,"cancellation":None,"disbursement":None,"source":x["url"]})
    return {"schema":1,"retrieved":"2026-12-07","source":url,"sha256":HASH["projects"],"rights":RIGHTS["worldbank"],"terms":TERMS["worldbank"],"attribution":"World Bank Projects & Operations; factual project fields only; no project abstracts","acquisition":{"run":RUN,"artifact":ART["worldbank"]},"records":records,"overlap_geopolitics":{"P008434":"ibrd-forestry-1979","P008432":"ibrd-vegetable-1978","P008433":"ibrd-education-iv-1978","P008430":"ibrd-evros-1977"}}
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,d):(ROOT/p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
FILES=[("bis_credit_expanded","BIS — πρόσθετες πιστωτικές σειρές","bis-expanded.json","external_economics"),("oecd_accounts_expanded","OECD — κατανάλωση και σχηματισμός κεφαλαίου","oecd-expanded.json","external_economics"),("eurostat_external","Eurostat — εξωτερικός τομέας και δημόσια έσοδα","eurostat-external.json","external_economics"),("worldbank_projects","Παγκόσμια Τράπεζα — μητρώο έργων Ελλάδας","worldbank-projects.json","worldbank_projects")]
def normalize(base):
    docs=[bis(base/"bis",read("docs/atlas-03/bis-credit.json")),oecd(base/"oecd",read("docs/atlas-03/oecd-national-accounts.json")),eurostat(base/"eurostat"),projects(base/"worldbank")]
    for (_,_,p,_),d in zip(FILES,docs):
        path="docs/atlas-03/"+p;assert not (ROOT/path).exists();write(path,d)
    print(json.dumps([d.get("counts",{"records":len(d.get("records",[]))}) for d in docs]))
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert re.fullmatch(r"[a-f0-9]{40}",ref) and git("rev-parse","HEAD")==ref
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip)
    for cid,label,p,adapter in FILES:
        path="docs/atlas-03/"+p;d=read(path);blob=git("rev-parse",ref+":"+path);assert git("hash-object",path)==blob
        assert cid not in {x["id"] for x in c["collections"]}
        rows=d["series"] if adapter=="external_economics" else d["records"]
        rights=d.get("rights",rows[0].get("rights"))
        c["collections"].append({"id":cid,"label":label,"path":"atlas-03/"+p,"adapter":adapter,"domain":"economic","commit":ref,"blob":blob,"rights":rights,"count":d["counts"]["rows"] if adapter=="external_economics" else len(rows),"unit":"observations" if adapter=="external_economics" else "projects","origin_path":path})
        for v in rows:
            s["entries"].append({"id":cid+":"+v.get("indicator",v.get("id")),"collection":cid,"url":v["source"],"rights":v.get("rights",rights),"kind":"official_api","terms":v.get("terms",d.get("terms"))})
        s["counts"][cid]=len(rows)
        i["entries"].append({"id":cid.replace("_","-"),"title":label,"url":rows[0]["source"],"domain":"economic","coverage":"see collection","scope":label,"status":"integrated","rights":rights,"collection":cid,"provenance":{"type":"official_api","batch":"ATLAS-MASTER-TB-007"},"retrieval":"Exact verified artifact, no duplicate series","evidence":{**d["acquisition"],"data_commit":ref}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
