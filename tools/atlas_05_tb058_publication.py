#!/usr/bin/env python3
"""TB058: normalize Tyrnavos/Farsala census and Apostolidis/Anglogreek mining facts; publish only through serial QA."""
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
import collections,sys
from pathlib import Path
from decimal import Decimal as D
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p55_56_tyrnavos_farsala.json")
M=A/"gounaris_mining_report_1910_011.json"
BEFORE=(307,529079,17731,218)
AFTER=(309,529206,17858,220)
def normalize(pdf,diag):
    assert not C.exists() and not M.exists()
    e=read(A/"tb057-refugees-tyrnavos-farsala-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=collections.defaultdict(lambda:[0,0,0]);seen=set();rows=[];excluded=[];subchecks=0
    codes={"Τυρνάβου":"TYR","Φαρσάλων":"FAR"}
    groups=collections.defaultdict(list)
    for g in e["groups"]:
        prov,num,page=g["province"],g["community_number"],g["pdf_page"]
        assert prov in codes and page in (55,56)
        groups[prov].append(num)
        if g["printed_subtotal"] is not None:
            assert [sum(x[i] or 0 for x in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];subchecks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(prov,num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=page,printed_page=page-21,prefecture="Λαρίσης",province=prov,province_kind=g.get('province_kind','province'),community_number=num,printed_number=g.get('printed_number',num),administrative_heading=g["heading"],administrative_kind=g["administrative_kind"],settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if v is None:
                    excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                totals[prov][col-1]+=v
                s=obs(f"ELSTAT:REF1923:IV:LAR:{codes[prov]}:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, {prov} (1923)","persons",1923,v,str(v),e["source"]["url"]+f"#page={page}","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms",f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","Settlement leaf; alternative measures not additive; printed dash excluded; Tyrnavos and Farsala only; prefecture sex totals discrepancy unresolved.",attr)
                s["frequency"]="census"
                if prov=="Τυρνάβου" and num==3 and ri==1 and col==3:
                    assert v==536 and m==f==268
                    s["observations"][0]["state"]="inferred_from_printed_total"
                    s["observations"][0]["raw"]="faint last digit; 268 + 268 and province total"
                    s["dimensions"]["value_provenance"]="arithmetic-supported faint digit; not independently legible"
                rows.append(s)
    assert groups=={"Τυρνάβου":list(range(1,9)),"Φαρσάλων":list(range(1,9))}
    assert dict(totals)==e["printed_province_totals"]=={"Τυρνάβου":[927,1210,2137],"Φαρσάλων":[531,653,1184]}
    assert (len(rows),len(seen),len(excluded),subchecks)==(84,28,0,7)
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[55,56]),series=rows,excluded=excluded,counts=dict(rows=84,series=84,settlements=28,excluded_cells=0,inferred_cells=1),printed_province_totals=dict(totals),scope="Tyrnavos and Farsala only; prefecture sex totals discrepancy unresolved.",prefecture_reconciliation=e["prefecture_reconciliation"],policy=e["policy"]))
    m=read(A/"tb058-gounaris-1910-staged.json");old=read(A/"tb044-gounaris-mining-staged.json");prior=read(A/"tb046-gounaris-1910-staged.json")
    assert old["rights"]["death_year"]==1954 and old["rights"]["term_end"]=="2024-12-31"
    di={r["key"]:r for r in read(diag)};h="7691e598a11344f6f703227b5e1d92eb0aa230d663180652a09644cde99f15a3"
    d=di["gounaris-1081"];assert d["state"]=="public_pdf_fingerprinted_no_scan_redistribution" and d["url"]==m["source"]["url"] and d["fingerprint"]["sha256"]==h and d["fingerprint"]["bytes"]==7853622
    assert m["source"]["visual_review"] and len(m["rows"])==43
    def key(x):return (x["entity"],x["measure"],x["year"],x.get("destination"),x.get("seller"),x.get("date"),x.get("concession_location"),x.get("period_start"),x.get("period_end"))
    prev=[x for n in ("tb046","tb047","tb048","tb050","tb051","tb052","tb053","tb054","tb055","tb056") for x in read(A/(n+"-gounaris-1910-staged.json"))["rows"]]
    assert len({key(x) for x in m["rows"]})==43 and not ({key(x) for x in m["rows"]}&{key(x) for x in prev})
    sales=[x for x in m["rows"] if x["entity"]=="APOSTOLIDIS_FRERES_FARSALA" and "έντυπος ετήσιος πίνακας" in x["measure"]]
    assert len(sales)==11 and sum(x["value"] for x in sales)==91028
    assert [x["year"] for x in sales]==list(range(1900,1911))
    assert m["checks"]["full_printed_sales_tonnes"]-sum(x["value"] for x in sales)==22210
    assert all(x["entity"] in ("APOSTOLIDIS_FRERES_FARSALA","ANGLOGREEK_MAGNESITE_GALATAKI","ANGLOGREEK_MAGNESITE_AFRATI","ANGLOGREEK_MAGNESITE_CO") for x in m["rows"])
    ss=[]
    for x in m["rows"]:
        p=x["printed_page"];y=x["year"];assert x["item"]==1081 and p in (63,64,65) and x["pdf_page"]==p-60
        attrs=dict(dataset="Gounaris1910",entity=x["entity"],measure=x["measure"],item=1081,printed_page=p,pdf_page=x["pdf_page"],source_sha256=h,author=prior["author"],original_status=x["status"])
        attrs.update({k:v for k,v in x.items() if k in ("date","date_basis","seller","original_holder","concession_location","period_start","period_end","scope","ore","destination")})
        period=str(y)
        if x.get("period_start") is not None:period=f'{x["period_start"]}–{x["period_end"]}'
        elif x.get("frequency")=="period_end_only":period=f"until {y}"
        label=x["measure"]+" — "+x["entity"]+(" / "+x["concession_location"] if x.get("concession_location") else "")+(" / "+x["seller"] if x.get("seller") else "")+" ("+period+")"
        s=obs(x["id"],label,x["unit"],y,x["value"],x["raw"],m["source"]["url"]+"#page="+str(x["pdf_page"]),"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",old["rights"]["law"],"Ηλίας Π. Γούναρης, Αρχιμήδης, Οκτώβριος 1911, έτος ΙΒ΄, αρ. 6, σ. "+str(p),x.get("scope",m["checks"]["scope"]),attrs)
        s["frequency"]=x.get("frequency","annual")
        s["observations"][0]["period"]=period
        ss.append(s)
    write(M,dict(schema=1,acquisition=dict(artifact=16126104378,source_sha256=h,printed_pages=[63,64,65],fingerprint_status="Prior runner fingerprint, current official PDF screenshots inspected; bytes not independently rehashed."),series=ss,rights_evidence=old["rights"],scope=m["checks"]["scope"],checks=m["checks"],withheld=m["withheld"]))
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    def counts():return (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))
    assert counts()==BEFORE
    for p,label,domain,n,kind,coverage in [(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Τύρναβος και Φάρσαλα","social",84,"official_statistical_source","1923"),(M,"Γούναρης — μεταλλευτική έκθεση 1910, Αποστολίδης και Anglogreek Magnesite","economy",43,"historical_primary_statistics","1886–1910")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-058"},retrieval="Pinned artifacts and source verification",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert counts()==AFTER
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
