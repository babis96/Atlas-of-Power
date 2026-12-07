#!/usr/bin/env python3
"""Atlas 0.4 official statistical import: FAOSTAT, UN WPP, WHO and ESSPROS."""
import argparse,hashlib,itertools,json,math,pathlib,re,subprocess
from collections import Counter,defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
RUN=47775227083
ART={"fao":16038864042,"un":16039507681,"who":16040625128,"eurostat":16039867415}
TERMS={"fao":"https://www.fao.org/contact-us/terms/db-terms-of-use/","un":"https://population.un.org/wpp/","who":"https://www.who.int/about/policies/publishing/data-policy/terms-and-conditions","eurostat":"https://ec.europa.eu/eurostat/help/copyright-notice"}
RIGHTS={"fao":"FAOSTAT CC BY 4.0 with FAO database terms; external organization flags excluded pending source review","un":"UN DESA WPP 2024 CC BY 3.0 IGO, attribution; reformatted, no endorsement","who":"WHO data terms; non-commercial public-health research use and attribution; CC BY-NC-SA 3.0 IGO where applicable; no endorsement","eurostat":"Eurostat reuse with attribution subject to dataset exceptions"}
ATTR={"fao":"FAO, FAOSTAT Crops and livestock products (QCL)","un":"United Nations, Department of Economic and Social Affairs, Population Division (2024). World Population Prospects 2024","who":"WHO, Global Health Observatory; estimates and uncertainty intervals","eurostat":"European Commission, Eurostat, ESSPROS"}
HASH={"qcl":"c5835418c18f9322e7decbd6800f93a216eaae3cdfa31acb08f0518c0c6d6853","wpp":"286ac36bb1415e2e1ade03acfef0a29f0e4c087e2f78e38c48f50c5df89082bc","spr_exp_type":"c891b59ff2fdc8a7665e3279b0888528e0f41d0bf61894dc8f710a2bc84cdc8c","spr_exp_func":"a67db8589776184269b8fb2f986210409f6e967461c53d358d16d2b11bd3162f","spr_exp_pens":"5c2f571123424f1666d48bfc7ce94b958dc0e84fffd9d50afe272aead104b48c","spr_rec_sumt":"357605b758ad865a36ae0a96be08e387a1aeb2ca247a27afba4d26e43279d4be","WHOSIS_000001":"d5a136e935fb1d1eac32af321f341c19557027c3a73ee7fb3e582f0edc76e9ca","WHOSIS_000015":"f1638b2825c081b7057eca82064192dfeb39631ccfb7f12dc25a9d8d318b943a","MDG_0000000001":"2fae7e76ebd1aa12c13402758616a5d7ea064183bf906da0909e917f9262a23a","MDG_0000000007":"46b71452082ef2531475507d71d98428f2f12bc754698e22e0d98c45de22b079"}
SUBSET={"qcl":"865c500ba6c4c5385ec0942b05d3e55fb73a352ecf0af2e8675a14fe40b83a04","wpp":"5a86b54b21791aa644512c8a44555f6a939e07bb458537c8ef025cff5d2150f9"}
WPP={"TPopulation1July":("Midyear population","thousand persons"),"TPopulationMale1July":("Midyear male population","thousand persons"),"TPopulationFemale1July":("Midyear female population","thousand persons"),"PopDensity":("Population density","persons/km²"),"MedianAgePop":("Median age","years"),"Births":("Births","thousand births"),"Deaths":("Deaths","thousand deaths"),"CBR":("Crude birth rate","births per 1000 population"),"CDR":("Crude death rate","deaths per 1000 population"),"TFR":("Total fertility rate","children per woman"),"LEx":("Life expectancy at birth","years"),"LExMale":("Male life expectancy at birth","years"),"LExFemale":("Female life expectancy at birth","years"),"IMR":("Infant mortality rate","deaths per 1000 live births"),"NetMigrations":("Net migration","thousand persons"),"PopGrowthRate":("Population growth rate","percent")}
WHO={"WHOSIS_000001":("Life expectancy at birth","years"),"WHOSIS_000015":("Life expectancy at age 60","years"),"MDG_0000000001":("Infant mortality rate","deaths per 1000 live births"),"MDG_0000000007":("Under-five mortality rate","deaths per 1000 live births")}
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,d):
    q=ROOT/p;q.parent.mkdir(parents=True,exist_ok=True)
    q.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def source(base,src,key,subset=None):
    folder=base/src
    m=json.loads((folder/"manifest.json").read_text())
    row=next(x for x in m["results"] if x["id"]==key)
    assert row["sha256"]==HASH[key]
    p=folder/(subset or key+".raw");b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()==(SUBSET[key] if subset else HASH[key])
    return json.loads(b),row["url"]
def num(v):
    assert v is not None and v!="" and not isinstance(v,bool)
    f=float(v);assert math.isfinite(f);return f
def obs(year,value,raw,state,flag=None,attributes=None):
    y=int(year);assert 1800<=y<=2025
    return {"period":str(y),"year":y,"value":num(value),"raw":raw,"state":state,"flag":flag,"attributes":attributes}
def series(src,k,title,unit,url,rr,**kw):
    assert rr and unit and len({x["year"] for x in rr})==len(rr)
    return {"indicator":k,"title":title,"unit":unit,"frequency":"annual","source":url,"attribution":ATTR[src]+"; accessed 2026-12-07; reformatted by Atlas of Power","rights":RIGHTS[src],"terms":TERMS[src],"observations":sorted(rr,key=lambda x:x["year"]),**kw}
def envelope(src,ss,**kw):
    return {"schema":1,"retrieved":"2026-12-07","acquisition":{"run":RUN,"artifact":ART[src]},"series":ss,"counts":{"series":len(ss),"rows":sum(len(s["observations"]) for s in ss)} ,**kw}
def fao(base):
    raw,url=source(base,"fao","qcl","qcl-greece.json");assert len(raw)==27153
    groups=defaultdict(list);missing=defaultdict(list);seen=set();counts=Counter()
    for x in raw:
        assert x["Area"]=="Greece" and x["Area Code"]=="84"
        k=(x["Item Code"],x["Element Code"],x["Unit"]);key=(*k,x["Year"]);assert key not in seen;seen.add(key)
        flag=x["Flag"];counts[flag]+=1
        if flag in {"M","X"}:
            if flag=="M":assert x["Value"]==""
            missing[k].append({"year":int(x["Year"]),"flag":flag,"reason":"missing" if flag=="M" else "third_party_review_pending"});continue
        assert flag in {"A","E","I"} and x["Value"]!=""
        groups[k].append(x)
    assert counts=={"A":20522,"E":3610,"I":1816,"M":696,"X":509}
    out=[]
    for k,rr in sorted(groups.items()):
        a=rr[0];assert all(x["Item"]==a["Item"] and x["Element"]==a["Element"] for x in rr)
        rows=[obs(x["Year"],x["Value"],x["Value"],{"A":"reported_value","E":"estimated_value","I":"imputed_value"}[x["Flag"]],x["Flag"],x) for x in rr]
        out.append(series("fao","QCL:"+":".join(k),a["Item"]+" — "+a["Element"],a["Unit"],url,rows,dimensions={"item_code":k[0],"element_code":k[1],"unit":k[2]},excluded_periods=missing[k],source_archive_sha256=HASH["qcl"],subset_sha256=SUBSET["qcl"]))
    assert len(out)==481 and sum(len(s["observations"]) for s in out)==25948
    return out,dict(counts)
def un(base):
    raw,url=source(base,"un","wpp","wpp-greece.json");assert len(raw)==152
    years={int(x["Time"]):x for x in raw};assert set(years)==set(range(1950,2102))
    ss=[]
    for k,(title,unit) in WPP.items():
        rr=[]
        for y in range(1950,2024):
            x=years[y];assert x["ISO3_code"]=="GRC" and x["Variant"]=="Medium"
            rr.append(obs(y,x[k],x[k],"modeled_estimate","UN WPP historical estimate",{"location":x["Location"],"variant":x["Variant"],"field":k}))
        ss.append(series("un","WPP2024:"+k,title,unit,url,rr,source_archive_sha256=HASH["wpp"],subset_sha256=SUBSET["wpp"],scope="1950–2023 historical estimates, not direct census counts; all years 2024 onward excluded."))
    return envelope("un",ss,excluded_projection_rows=78)
def who(base):
    ss=[]
    for k,(title,unit) in WHO.items():
        d,url=source(base,"who",k);assert not d.get("@odata.nextLink")
        groups=defaultdict(list)
        for x in d["value"]:
            assert x["SpatialDim"]=="GRC" and x["IndicatorCode"]==k and x["TimeDimType"]=="YEAR"
            key=(x["Dim1"],x["Dim2"],x["Dim3"],x["DataSourceDim"])
            groups[key].append(x)
        assert len(groups)==3
        for key,rr in sorted(groups.items()):
            assert len({x["TimeDim"] for x in rr})==len(rr)
            rows=[]
            for x in rr:
                assert x["Low"]<=x["NumericValue"]<=x["High"]
                rows.append(obs(x["TimeDim"],x["NumericValue"],x["Value"],"modeled_estimate","WHO estimate; uncertainty interval",x))
            ss.append(series("who",k+":"+":".join(v or "_" for v in key),title+" — "+key[0],unit,url,rows,dimensions={"sex":key[0],"age":key[1],"wealth":key[2],"source_dimension":key[3]},sha256=HASH[k],scope="Source modeled estimates; original uncertainty bounds retained in attributes; not direct vital-registration counts."))
    assert sum(len(s["observations"]) for s in ss)==588
    return envelope("who",ss)
def euro(base):
    out=[]
    for k,n in [("spr_exp_type",120),("spr_exp_func",369),("spr_exp_pens",468),("spr_rec_sumt",300)]:
        d,url=source(base,"eurostat",k);ids=d["id"];sizes=d["size"];assert ids[-1]=="time"
        axes=[];labels={}
        for name,size in zip(ids,sizes):
            cat=d["dimension"][name]["category"];idx=cat["index"];assert set(idx.values())==set(range(size))
            axes.append(sorted(idx,key=idx.get));labels[name]=cat.get("label",{})
        assert axes[ids.index("geo")]==["EL"] and axes[ids.index("freq")]==["A"] and axes[ids.index("unit")]==["PC_GDP"]
        count=0
        for g,combo in enumerate(itertools.product(*axes[:-1])):
            dims=dict(zip(ids[:-1],combo));desc={i:labels[i].get(x,x) for i,x in dims.items()}
            rr=[];blanks=[]
            for j,y in enumerate(axes[-1]):
                ix=g*sizes[-1]+j;v=d["value"].get(str(ix));flag=d.get("status",{}).get(str(ix))
                if v is None:blanks.append(y);continue
                state="provisional_value" if flag and "p" in flag else "estimated_value" if flag and "e" in flag else "reported_value"
                rr.append(obs(y,v,v,state,flag,{"flat_index":ix}));count+=1
            if rr:out.append(series("eurostat",k+":"+".".join(combo),d["label"]+" / "+" / ".join(desc[i] for i in ids[:-1] if i not in {"freq","geo","unit"}),"% GDP",url,rr,dimensions=dims,dimension_labels=desc,blank_periods=blanks,dataset=k,sha256=HASH[k],scope="Components and totals may overlap; do not sum indiscriminately. Source flags retained."))
        assert count==n,(k,count)
    return envelope("eurostat",out)
def normalize(base):
    fs,flags=fao(base);files=[]
    for i in range(0,len(fs),60):
        files.append(("faostat_qcl_"+str(i//60+1),"FAOSTAT — γεωργική και κτηνοτροφική παραγωγή ("+str(i//60+1)+")",envelope("fao",fs[i:i+60],source_flags=flags)))
    files.extend([("un_wpp_estimates","ΟΗΕ — ιστορικές δημογραφικές εκτιμήσεις",un(base)),("who_health_estimates","WHO — προσδόκιμο ζωής και παιδική θνησιμότητα",who(base)),("eurostat_esspros","Eurostat — κοινωνική προστασία ESSPROS",euro(base))])
    manifest=[]
    for cid,label,d in files:
        p="docs/atlas-04/"+cid+".json";assert not (ROOT/p).exists();write(p,d)
        manifest.append({"id":cid,"path":p,"label":label,**d["counts"]})
    assert sum(x["rows"] for x in manifest)==28977
    write("docs/atlas-04/tb009-social-manifest.json",{"schema":1,"collections":manifest,"counts":{"rows":28977,"fao":25948,"un":1184,"who":588,"eurostat":1257},"fao_flags":flags,"policy":"Numeric values only; estimate/imputation/official flags retained; external sources excluded; no UN projections."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip);m=read("docs/atlas-04/tb009-social-manifest.json")
    for p in m["collections"]:
        cid=p["id"];path=p["path"];d=read(path);blob=git("rev-parse",ref+":"+path);assert git("hash-object",path)==blob and cid not in {x["id"] for x in c["collections"]}
        rows=d["series"];rights=rows[0]["rights"]
        c["collections"].append({"id":cid,"label":p["label"],"path":path.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":rights,"count":p["rows"],"unit":"numeric observations","origin_path":path})
        s["entries"].extend({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":v["rights"],"terms":v["terms"],"kind":"official_statistical_source"} for v in rows)
        s["counts"][cid]=len(rows)
        i["entries"].append({"id":cid.replace("_","-"),"title":p["label"],"url":rows[0]["source"],"domain":"social","coverage":"see collection","scope":p["label"],"status":"integrated","rights":rights,"collection":cid,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-009"},"retrieval":"Exact verified artifact; numeric values and source flags retained","evidence":{**d["acquisition"],"data_commit":ref,"rows":p["rows"]}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
