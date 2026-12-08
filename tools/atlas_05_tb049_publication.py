#!/usr/bin/env python3
"""Publish only the TB048 staged source facts; extend OCR exclusions by verified bytes."""
from atlas_05_tb047_publication import obs,read,write,digest,git,A,R
import json,sys,hashlib,collections
from pathlib import Path
from decimal import Decimal as D
C=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p48_anaselitsa_grevena.json")
M=A/"gounaris_mining_report_1910_003.json"
O=A/"ocr_reference_exclusion_registry_003.json"
def normalize(pdf,source,images):
    assert not any(p.exists() for p in (C,M,O))
    d=read(A/"tb048-refugees-kozanis-staged.json")
    assert digest(pdf)==d["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=collections.defaultdict(lambda:[0,0,0]);seen=set();rows=[];excluded=[];subchecks=0
    for g in d["groups"]:
        prov,num=g["province"],g["community_number"]
        assert g["pdf_page"]==48 and prov in ("Ανασελίτσης","Γρεβενών")
        if g["printed_subtotal"] is not None:
            assert [sum(r[i] or 0 for r in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];subchecks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(prov,num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,v) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=48,printed_page=27,prefecture="Κοζάνης",province=prov,community_number=num,administrative_heading=g["heading"],administrative_kind="community",settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if v is None:
                    assert col==2;excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                totals[prov][col-1]+=v;code="ANA" if prov=="Ανασελίτσης" else "GRE"
                s=obs(f"ELSTAT:REF1923:IV:{code}48:{num}:{ri}:{col}",f"{measure} πρόσφυγες — {name}, {prov} (1923)","persons",1923,v,str(v),d["source"]["url"]+"#page=48","ELSTAT factual statistical data with attribution; no reproduced page images","https://www.statistics.gr/en/web/guest/european-statistics-terms","ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 48","Settlement leaf; alternative measures not additive; printed dash excluded.",attr)
                s["frequency"]="census";rows.append(s)
    assert dict(totals)==d["printed_province_totals"]=={"Ανασελίτσης":[382,402,784],"Γρεβενών":[159,159,318]}
    assert (len(seen),len(rows),len(excluded),subchecks)==(29,83,4,3)
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[48]),series=rows,excluded=excluded,counts=dict(rows=83,series=83,settlements=29,excluded_cells=4),printed_province_totals=dict(totals),policy=d["policy"]))
    m=read(A/"tb048-gounaris-1910-staged.json");old=read(A/"tb044-gounaris-mining-staged.json")
    assert old["rights"]["death_year"]==1954 and old["rights"]["term_end"]=="2024-12-31"
    di={r["key"]:r for r in read(source)}
    hashes={"1079":"5df6200d579af528c81d7738831f9e69af69bbd47b0ce293956116e8768d1b01","1085":"2c9b0c46543926a882e936bf5126bf66a5f8053d32a1446cd514e358d795e39b","1088":"5291049457925515389415c590681739a68c6bbec42ef7e9f40e1e4477e0130f"}
    for i,h in hashes.items():
        r=di["gounaris-"+i];assert r["sha256"]==h and r["http"]==200 and r["state"]=="public_pdf_fingerprinted_no_scan_redistribution"
    def key(x):return (x["entity"],x["measure"],x["year"],x.get("destination"))
    prev=[x for n in ("tb046","tb047") for x in read(A/(n+"-gounaris-1910-staged.json"))["rows"]]
    assert len(m["rows"])==len({key(x) for x in m["rows"]})==19 and not ({key(x) for x in m["rows"]}&{key(x) for x in prev})
    assert sum(D(str(x["value"])) for x in m["rows"] if x.get("destination"))==D("12939.15")
    assert sum(x["value"] for x in m["rows"] if x["entity"] in ("NAXOS_KORONIDA","NAXOS_APEIRANTHOS"))==8000
    audit=m["checks"]["concession_audit"];assert len(audit["rows"])==12 and sum(x["stremmata"]*1000+x["m2"] for x in audit["rows"])-audit["printed_total_m2"]==30000
    ss=[]
    for x in m["rows"]:
        i=str(x["item"]);p=x["printed_page"];y=x["year"]
        assert p=={"1079":50,"1085":77,"1088":89}[i] and x["pdf_page"]==1
        attr=dict(dataset="Gounaris1910",entity=x["entity"],measure=x["measure"],item=int(i),printed_page=p,pdf_page=1,source_sha256=hashes[i],author=m["author"],original_status=x["status"])
        attr.update({k:v for k,v in x.items() if k in ("destination","date","date_basis","original_concession_date","original_holder","location_as_printed")})
        label=x["measure"]+" — "+x["entity"]+(" / "+x["destination"] if "destination" in x else "")+" ("+str(y)+")"
        s=obs(x["id"],label,x["unit"],y,x["value"],x["raw"],m["sources"][i],"Factual values manually transcribed; original author's ordinary copyright term expired; no scans reproduced",old["rights"]["law"],m["publication"]+", σ. "+str(p),m["scope"],attr)
        s["observations"][0]["state"]=x["status"];ss.append(s)
    write(M,dict(schema=1,acquisition=dict(artifact=16119373928,source_sha256=hashes),series=ss,rights_evidence=old["rights"],scope=m["scope"],checks=m["checks"]))
    r=read(A/"ocr_reference_exclusion_registry_002.json");assert len(r["hashes"])==107 and len(r["artifact_images"])==43
    for name,h in r["manifest_sha256"].items():assert digest(A/name)==h
    folder=Path(images);im=read(folder/"images.json");assert len(im["pages"])==2
    for x in im["pages"]:
        b=(folder/x["path"]).read_bytes();h1=hashlib.sha1(b).hexdigest();h2=hashlib.sha256(b).hexdigest()
        assert h1==x["sha1"] and h2==x["sha256"] and h1 not in r["hashes"] and h2 not in r["hashes"] and x["license"]=="Public domain"
        r["hashes"].extend([h1,h2]);r["urls"].extend([x["catalogue"],x["url"]]);r["labels"].extend([x["publication"],x["file"]])
        r["artifact_images"].append(dict(artifact=16121295520,publication=x["publication"],file=x["file"],url=x["url"],catalogue=x["catalogue"],sha1=h1,sha256=h2,license=x["license"]))
    for k in ("hashes","urls","labels"):r[k]=sorted(set(r[k]))
    r["manifest_sha256"]["tb048-ocr-frozen-split.json"]=digest(A/"tb048-ocr-frozen-split.json")
    r["failed_candidate_exclusions"]=[x for x in im["diagnostics"] if x.get("http")==429]
    assert len(r["hashes"])==111 and len(r["artifact_images"])==45 and len(r["manifest_sha256"])==13
    r["scope"]="Thirteen manifests, eight image artifacts; 45 verified historical images. Title aliases remain incomplete; HTTP429 candidate not retried."
    write(O,r)
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(289,527765,16417,200)
    for p,label,domain,n,kind,coverage in [(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Ανασελίτσης και Γρεβενών","social",83,"official_statistical_source","1923"),(M,"Γούναρης — μεταλλευτική έκθεση 1910, Λοκρίδα, Νάξος, Μήλος","economy",19,"historical_primary_statistics","1875–1910")]:
        d=read(p);k=p.stem;rows=d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=rows[0]["rights"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["indicator"],collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-049"},retrieval="Pinned artifacts and source verification",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(291,527867,16519,202)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
