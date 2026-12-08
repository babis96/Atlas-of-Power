#!/usr/bin/env python3
"""TB068: staged historical normalization; only a guarded serial QA workflow may publish."""
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
from pathlib import Path
from collections import defaultdict
import sys,unicodedata,re
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p58_lesbos_remainder.json")
M=A/"gounaris_mining_report_1910_015.json"
BEFORE=(315,529535,18187,226)
AFTER=(317,529707,18359,228)
def fold(s):
    return "".join(c for c in unicodedata.normalize("NFD",str(s).casefold()) if unicodedata.category(c)!="Mn")
def census_key(d):
    return tuple(fold(d.get(k,"")) for k in ("prefecture","province","administrative_kind","community_number","settlement","column"))
def mining_key(d,year):
    return tuple(fold(x) for x in (d.get("entity"),d.get("measure"),year,d.get("ore"),d.get("destination"),d.get("seller"),d.get("period_start"),d.get("period_end"),d.get("location"),d.get("concession_location")))
def normalize(pdf):
    assert not C.exists() and not M.exists()
    e=read(A/"tb067-lesbos-remainder-staged.json")
    m=read(A/"tb067-chalara-serifos-sounion-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    old_c=set()
    for p in C.parent.glob("elstat_refugees_1923_table_iv_*.json"):
        for s in read(p).get("series",[]):
            d=s.get("dimensions",{})
            if fold(d.get("prefecture",""))==fold("Λέσβου"):
                old_c.add(census_key(d))
    totals=defaultdict(lambda:[0,0,0]);seen=set();rows=[];subs=0
    codes={"Μυτιλήνης":"MYT","Πλωμαρίου":"PLO","Σαμοθράκης":"SAM"}
    for g in e["groups"]:
        prov=g["province"];num=g["community_number"];kind=g["administrative_kind"]
        assert g["pdf_page"]==58 and kind in ("community","municipality") and prov in codes
        if g["printed_subtotal"] is not None:
            assert [sum(x[i] for x in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];subs+=1
        for ri,(name,male,female,total) in enumerate(g["rows"],1):
            assert male+female==total
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(male,female,total)),1):
                attr=dict(table="IV",pdf_page=58,printed_page=37,prefecture="Λέσβου",province=prov,province_kind=g["province_kind"],community_number=num,printed_number=num,administrative_heading=g["heading"],administrative_kind=kind,settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                k=census_key(attr);assert k not in seen and k not in old_c;seen.add(k)
                totals[prov][col-1]+=v
                s=obs(f"ELSTAT:REF1923:IV:LES:{codes[prov]}:{kind}:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, {prov} (1923)","persons",1923,v,str(v),e["source"]["url"]+"#page=58","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms","ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 58","Historical settlement leaf; alternative measures not additive; municipality and community numbering distinct; no modern geographic inference.",attr)
                s["frequency"]="census";rows.append(s)
    assert len(rows)==len(seen)==138 and len({k[:-1] for k in seen})==46 and len(e["groups"])==35 and subs==6
    assert dict(totals)==e["province_totals"]=={"Μυτιλήνης":[15070,18588,33658],"Πλωμαρίου":[1555,1987,3542],"Σαμοθράκης":[73,81,154]}
    prior=[read(C.parent/p)["printed_province_total"] for p in ("elstat_refugees_1923_table_iv_p56_57_lemnos.json","elstat_refugees_1923_table_iv_p57_58_methymna.json")]
    assert [sum(t[i] for t in list(totals.values())+prior) for i in range(3)]==e["prefecture_printed_total"]==[26114,31394,57508]
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[58],visual_review="TB067 first and TB068 separate assistant visual review of retained original; not independent human reviewer"),series=rows,excluded=[],counts=dict(rows=138,series=138,settlements=46,excluded_cells=0),province_totals=dict(totals),prefecture_reconciliation=dict(prior=prior,computed=e["prefecture_printed_total"],printed=e["prefecture_printed_total"],delta=[0,0,0]),scope="Historical remainder of Lesbos prefecture; no modern geography",policy=e["notes"]))
    prev=read(A/"gounaris_mining_report_1910_014.json")
    fp=prev["acquisition"]["fingerprint"];assert fp["bytes"]==m["source"]["bytes"]==7534777 and fp["sha256"]==m["source"]["sha256"]=="2c9b0c46543926a882e936bf5126bf66a5f8053d32a1446cd514e358d795e39b"
    rights=prev["rights_evidence"];assert rights["death_year"]==1954 and rights["term_end"]=="2024-12-31"
    old_m=set();old_ids=set()
    for p in A.glob("gounaris_mining*.json"):
        for s in read(p).get("series",[]):
            old_ids.add(s.get("indicator"))
            for o in s.get("observations",[]):
                old_m.add(mining_key(s.get("dimensions",{}),o.get("year")))
    ss=[];keys=set();sums=defaultdict(int);orekeys=set()
    for x in m["rows"]:
        assert x["id"] not in old_ids
        k=mining_key(x,x["year"]);assert k not in keys and k not in old_m;keys.add(k)
        assert x["item"]==1085 and x["printed_page"]==76+x["pdf_page"]
        if x["entity"]=="SOCIETE_FRANCAISE_SOUNIUM":
            sums[x["ore"]]+=x["value"];orekeys.add((x["year"],x["ore"]))
        attrs=dict(dataset="Gounaris1910",entity=x["entity"],measure=x["measure"],item=1085,printed_page=x["printed_page"],pdf_page=x["pdf_page"],source_sha256=fp["sha256"],author="Ηλίας Π. Γούναρης",original_status=x["status"],scope=x["scope"])
        attrs.update({k:v for k,v in x.items() if k in ("ore","approximate","frequency")})
        period=f'until {x["year"]}' if x.get("frequency")=="period_end_only" else str(x["year"])
        label=x["measure"]+" — "+x["entity"]+(" / "+x["ore"] if x.get("ore") else "")+" ("+period+")"
        s=obs(x["id"],label,x["unit"],x["year"],x["value"],x["raw"],m["source"]["url"]+"#page="+str(x["pdf_page"]),"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",rights["law"],"Ηλίας Π. Γούναρης, Αρχιμήδης, Νοέμβριος 1911, έτος ΙΒ΄, σ. "+str(x["printed_page"]),x["scope"],attrs)
        s["frequency"]="cumulative" if x.get("frequency")=="period_end_only" else "annual"
        s["observations"][0]["period"]=period
        ss.append(s)
    assert len(ss)==len(keys)==34 and len(orekeys)==25 and len(m["excluded"])==11
    assert [sums[o] for o in m["checks"]["sounion_ores"]]==[70548,145009,16463,948]
    assert all(x["raw"]=="—" and (x["year"],x["ore"]) not in orekeys for x in m["excluded"])
    assert sum(x["value"] for x in m["rows"] if x["entity"]=="SERIFOS_COMPANY" and x["measure"]=="πωληθέν μετάλλευμα")==132570
    write(M,dict(schema=1,acquisition=dict(source_sha256=fp["sha256"],printed_pages=[77,78],fingerprint=fp,fingerprint_status="Prior TB066 official fingerprint; TB068 second visual inspection of official PDF pages via item 1085; not a new local rehash."),series=ss,excluded=m["excluded"],rights_evidence=rights,scope="Chalara, Serifos and Sounion; cumulative and approximate values distinct, no concession ownership inference",checks=m["checks"],withheld=m["withheld"]))
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    def counts():return (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))
    assert counts()==BEFORE
    for p,label,domain,n,kind,coverage in [(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: υπόλοιπος νομός Λέσβου","social",138,"official_statistical_source","1923"),(M,"Γούναρης — Χαλαρά, Σέριφος και Σούνιο","economy",34,"historical_primary_statistics","1891–1910")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d["scope"],status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-068"},retrieval="Pinned artifacts and second visual review",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert counts()==AFTER and len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(sys.argv[2])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
