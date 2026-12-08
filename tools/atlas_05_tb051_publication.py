#!/usr/bin/env python3
"""Publish reconciled Cyclades and mining facts, update OCR exclusion registry separately."""
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
import json,sys,hashlib,collections
from pathlib import Path
from decimal import Decimal as D
from atlas_05_tb051_ocr_registry import main as extend_registry
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p50_51_cyclades.json")
M=A/"gounaris_mining_report_1910_005.json"
O=A/"ocr_reference_exclusion_registry_004.json"
N=A/"ocr_reference_exclusion_registry_005.json"
def normalize(pdf,source,old_images,new_images,verified_registry):
    assert not any(p.exists() for p in (C,M,O,N))
    e=read(A/"tb051-refugees-cyclades-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=collections.defaultdict(lambda:[0,0,0]);seen=set();rows=[];excluded=[];subchecks=0
    codes={"Άνδρου":"AND","Θήρας":"THE","Κέας":"KEA","Μήλου":"MIL","Νάξου":"NAX","Σύρου":"SYR","Τήνου":"TIN"}
    for g in e["groups"]:
        prov,num,page=g["province"],g["community_number"],g["pdf_page"]
        assert prov in codes and page in (50,51)
        if g["printed_subtotal"] is not None:
            assert [sum(x[i] or 0 for x in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];subchecks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(prov,num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=page,printed_page=page-21,prefecture="Κυκλάδων",province=prov,community_number=num,printed_number=1 if num==0 else num,administrative_heading=g["heading"],administrative_kind=g["administrative_kind"],settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if v is None:
                    excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                totals[prov][col-1]+=v
                s=obs(f"ELSTAT:REF1923:IV:CYCL:{codes[prov]}:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, {prov} (1923)","persons",1923,v,str(v),e["source"]["url"]+f"#page={page}","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms",f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","Settlement leaf; alternative measures not additive; printed dash excluded.",attr)
                s["frequency"]="census";rows.append(s)
    assert dict(totals)==e["printed_province_totals"]
    assert [sum(x[i] for x in totals.values()) for i in range(3)]==e["printed_prefecture_total"]==[7620,11230,18850]
    assert (len(rows),len(seen),len(excluded),subchecks)==(231,78,3,8)
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[50,51]),series=rows,excluded=excluded,counts=dict(rows=231,series=231,settlements=78,excluded_cells=3),printed_province_totals=dict(totals),printed_prefecture_total=e["printed_prefecture_total"],policy=e["policy"]))
    m=read(A/"tb051-gounaris-1910-staged.json");old=read(A/"tb044-gounaris-mining-staged.json");prior=read(A/"tb046-gounaris-1910-staged.json")
    assert old["rights"]["death_year"]==1954 and old["rights"]["term_end"]=="2024-12-31"
    di={r["key"]:r for r in read(source)};h="5df6200d579af528c81d7738831f9e69af69bbd47b0ce293956116e8768d1b01"
    assert di["gounaris-1079"]["http"]==200 and di["gounaris-1079"]["sha256"]==h==m["source"]["sha256"]
    assert m["source"]["visual_review"] and len(m["rows"])==39 and len(m["withheld"])==1
    def key(x):return (x["entity"],x["measure"],x["year"],x.get("destination"),x.get("seller"),x.get("date"))
    prev=[x for n in ("tb046","tb047","tb048","tb050") for x in read(A/(n+"-gounaris-1910-staged.json"))["rows"]]
    assert len({key(x) for x in m["rows"]})==39 and not ({key(x) for x in m["rows"]}&{key(x) for x in prev})
    for entity,expected,n in (("ATALANTI",D("267650.8"),5),("SKYROS_MINES",D("245872.208"),12)):
        tab=[x for x in m["rows"] if x["entity"]==entity and "έντυπος ετήσιος πίνακας" in x["measure"]]
        assert len(tab)==n and sum(D(str(x["value"])) for x in tab)==expected
    ss=[]
    for x in m["rows"]:
        p=x["printed_page"];y=x["year"];assert x["item"]==1079 and p in (53,54) and x["pdf_page"]==p-49
        attrs=dict(dataset="Gounaris1910",entity=x["entity"],measure=x["measure"],item=1079,printed_page=p,pdf_page=x["pdf_page"],source_sha256=h,author=prior["author"],original_status=x["status"])
        attrs.update({k:v for k,v in x.items() if k in ("date","date_basis","seller","original_holder","lease_approval_date","scope")})
        label=x["measure"]+" — "+x["entity"]+(" / "+x["seller"] if x.get("seller") else "")+" ("+str(y)+")"
        s=obs(x["id"],label,x["unit"],y,x["value"],x["raw"],m["source"]["url"]+"#page="+str(x["pdf_page"]),"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",old["rights"]["law"],prior["publication"]+", σ. "+str(p),m["checks"]["scope"],attrs)
        ss.append(s)
    write(M,dict(schema=1,acquisition=dict(artifact=16119373928,source_sha256=h,printed_pages=[53,54]),series=ss,rights_evidence=old["rights"],scope=m["checks"]["scope"],checks=m["checks"],withheld=m["withheld"]))
    extend_registry(old_images,O)
    assert digest(O)==digest(verified_registry)=="0ea11ece5ca9df4dfdd0598656daf6bbe5d01eb9694ec4aa43543372d0da4771"
    r=read(O);folder=Path(new_images);d=read(folder/"images.json");assert len(d["pages"])==5
    for x in d["pages"]:
        b=(folder/x["path"]).read_bytes()
        assert hashlib.sha1(b).hexdigest()==x["sha1"] and hashlib.sha256(b).hexdigest()==x["sha256"]
        assert x["license"]=="CC BY 4.0" and x["rights_holder"] and x["attribution"]
        hashes=[x[k] for k in ("sha1","sha256","source_sha1","source_sha256")]
        assert len(set(hashes))==4 and not(set(hashes)&set(r["hashes"]))
        r["hashes"].extend(hashes);r["urls"].extend([x["catalogue"],x["url"]]);r["labels"].extend([x["publication"],x["file"]])
        r["artifact_images"].append(dict(x,artifact=16123512131,source_fingerprint_status="recorded by original intake; PDF bytes not retained",image_fingerprint_status="independently rehashed"))
    for k in ("hashes","urls","labels"):r[k]=sorted(set(r[k]))
    r["manifest_sha256"]["tb051-ocr-frozen-split.json"]=digest(A/"tb051-ocr-frozen-split.json")
    assert len(r["hashes"])==139 and len(r["artifact_images"])==52 and len(r["manifest_sha256"])==15
    r["scope"]="15 manifests, 52 verified images; modern diaspora kept separate. Source PDF hashes from original intake, image bytes independently verified. Alias completeness not guaranteed."
    write(N,r)
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(295,528143,16795,206)
    for p,label,domain,n,kind,coverage in [(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Κυκλάδες","social",231,"official_statistical_source","1923"),(M,"Γούναρης — μεταλλευτική έκθεση 1910, Αταλάντη, Greek Iron Ore, Σκύρος, Σέριφος","economy",39,"historical_primary_statistics","1871–1910")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-051"},retrieval="Pinned artifacts and source verification",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(297,528413,17065,208)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
