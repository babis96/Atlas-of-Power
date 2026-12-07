#!/usr/bin/env python3
"""TB044: publish next DFIH shard and Corfu census, preserving prior records."""
import hashlib,json,pathlib,subprocess,sys,collections,datetime,re
P=pathlib.Path
R=P("docs/atlas-02")
F=P("docs/atlas-05/dfih_greek_dated_links_004.json")
C=P("docs/atlas-04/elstat_refugees_1923_table_iv_p45_46_lefkada_paxoi.json")
TERMS="https://dfih.fr/use"
RIGHTS="DFIH public catalogue facts reusable with citation; https://dfih.fr/cite"
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def key(r):return (r["person_id"],r["issuer_id"],r["start"],r["end"],r["role"])
def normalize(artifact,pdf):
    assert not F.exists() and not C.exists()
    assert digest(artifact)=="7baf7466d37b952119eef98b4d5a4376a6a105b077693fbc5a324b0d026d6d44"
    b=read(artifact);assert b["prior_batch_sha256"]=="96182a231403a17d0f904775365b852a0e140373898508937593547993358dd8"
    assert not b["failures"] and not b["stopped_for_access"] and b["rights"]==TERMS
    assert len(b["rows"])==282 and len(b["pages"])==59 and not b["remaining"]
    prior=read("docs/atlas-05/dfih_greek_dated_links.json")["rows"]+read("docs/atlas-05/dfih_greek_dated_links_002.json")["rows"]+read("docs/atlas-05/dfih_greek_dated_links_003.json")["rows"]
    oldkeys={key(x) for x in prior};oldpersons={x["person_id"] for x in prior}
    assert len(oldkeys)==1016 and len(oldpersons)==172
    pages={p["person_id"]:p for p in b["pages"]};assert len(pages)==59 and not oldpersons&set(pages)
    names={}
    for x in read("docs/atlas-05/dfih_greek_financial_links.json")["rows"]:
        if x["kind"]=="person_catalogue_role":names.setdefault(x["target_id"],set()).add(x["label"])
    assert set(names)==oldpersons|set(pages)|set(b["remaining"]) and not set(b["remaining"])&(oldpersons|set(pages))
    rows=[];seen=set()
    for x in b["rows"]:
        k=key(x);assert k not in seen and k not in oldkeys;seen.add(k)
        pid,i,start,end,role=k;assert datetime.date.fromisoformat(start)<=datetime.date.fromisoformat(end)
        p=pages[pid];assert p["url"]==x["source"]==f"https://dfih.fr/persons/{pid}" and x["issuer_url"]==f"https://dfih.fr/issuers/{i}"
        visible=f'From {start} to {end}, {role} of {x["issuer_label"]}'
        ev=[e for e in p["evidence"] if e["issuer_id"]==i and e["visible_text"]==visible]
        assert len(ev)==1,(k,visible)
        assert re.fullmatch(r"[a-f0-9]{64}",p["page_sha256"]) and re.fullmatch(r"[a-f0-9]{64}",ev[0]["fragment_sha256"])
        assert datetime.datetime.fromisoformat(p["retrieved_utc"]).tzinfo is not None
        label=" / ".join(sorted(names[pid]))
        ident="dfih-"+hashlib.sha256(json.dumps(k,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
        rows.append(dict(x,id=ident,person_label=label,page_sha256=p["page_sha256"],fragment_sha256=ev[0]["fragment_sha256"],retrieved_utc=p["retrieved_utc"],visible_text=ev[0]["visible_text"]))
    assert len(rows)==len(seen)==282
    assert collections.Counter(x["person_id"] for x in rows)=={pid:p["count"] for pid,p in pages.items()}
    write(F,dict(schema=1,terms=TERMS,rights=RIGHTS,rows=rows,acquisition=dict(artifact=16116153856,sha256=digest(artifact),prior_batch_sha256=b["prior_batch_sha256"]),scope="Source-local date coverage; no inferred ownership or continuous appointment."))
    e=read("docs/atlas-05/tb044-refugees-lefkada-paxoi-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    allrows=prior+rows
    assert len({key(x) for x in allrows})==1298 and len({x["person_id"] for x in allrows})==231
    assert len({x["issuer_id"] for x in allrows})==426
    coverage=dict(schema=1,scope="Complete initial catalogue person registry, not complete DFIH database; displayed date coverage only.",person_registry=231,persons_covered=231,remaining_persons=[],intervals=1298,unique_issuers=426,earliest_start=min(x["start"] for x in allrows),latest_end=max(x["end"] for x in allrows),role_counts=dict(collections.Counter(x["role"] for x in allrows)),per_person_counts=dict(collections.Counter(x["person_id"] for x in allrows)),shards=[471,258,287,282])
    assert sum(coverage["per_person_counts"].values())==sum(coverage["role_counts"].values())==1298
    write(P("docs/atlas-05/dfih_greek_dated_coverage.json"),coverage)
    sums=collections.defaultdict(lambda:[0,0,0]);groups=collections.defaultdict(list);series=[];excluded=[];seen=set();checks=0
    expected={"Λευκάδος":[1840,3850,5690],"Παξών":[107,175,282]}
    assert e["printed_province_totals"]==expected
    for g in e["groups"]:
        num,page,province=g["community_number"],g["pdf_page"],g["province"]
        assert province in expected and page==(45 if province=="Λευκάδος" and num<=19 else 46)
        groups[province].append(num)
        if g["printed_subtotal"] is not None:
            assert [sum((r[i] or 0) for r in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];checks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(province,num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=page,printed_page=page-21,prefecture="Κερκύρας",province=province,community_number=num,printed_number=num,administrative_heading=g["heading"],administrative_kind="community",settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if value is None:
                    assert (province,num,col)==("Λευκάδος",11,2)
                    excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                assert type(value) is int and value>=0;sums[province][col-1]+=value
                code="LEF" if province=="Λευκάδος" else "PAX"
                series.append(dict(indicator=f"ELSTAT:REF1923:IV:{code}45_46:{num}:{ri}:{col}",title=f"{measure} πρόσφυγες — {name}, {province} (1923)",unit="persons",frequency="census",source=e["source"]["url"]+f"#page={page}",attribution=f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}",rights="ELSTAT factual statistical data with attribution; no reproduced page images",terms="https://www.statistics.gr/en/web/guest/european-statistics-terms",scope="Settlement leaf; historical spelling provisional; alternative measures not additive; printed dash excluded.",dimensions=attr,observations=[dict(year=1923,period="1923",value=value,raw=str(value),state="reported_value",attributes=attr)]))
    assert dict(sums)==expected and dict(groups)=={"Λευκάδος":list(range(1,30)),"Παξών":list(range(1,4))}
    assert (len(seen),len(series),len(excluded),checks)==(46,137,1,7)
    corfu=read("docs/atlas-04/elstat_refugees_1923_table_iv_p44_45_corfu.json")["printed_province_total"]
    prefecture=[corfu[i]+sum(t[i] for t in sums.values()) for i in range(3)]
    assert prefecture==e["printed_prefecture_total"]==[6406,9572,15978]
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[45,46]),series=series,excluded=excluded,counts=dict(rows=137,series=137,settlements=46,excluded_cells=1),printed_province_totals=expected,printed_prefecture_total=prefecture,policy=e["policy"]))
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(279,526949,15601,190)
    for p,label,adapter,domain,n,kind,coverage in [(F,"DFIH — χρονολογημένα χρηματοπιστωτικά δίκτυα (παρτίδα 4)","dfih_dated","economy",282,"dated_financial_catalogue_link","Historical displayed date intervals"),(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Λευκάδος και Παξών","external_economics","social",137,"official_statistical_source","1923")]:
        d=read(p);k=p.stem;rows=d["rows"] if p==F else d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=RIGHTS if p==F else rows[0]["rights"];terms=TERMS if p==F else rows[0]["terms"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter=adapter,domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="catalogue_intervals" if p==F else "observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["id" if p==F else "indicator"],collection=k,url=x["source"],rights=rights,terms=terms,kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-044"},retrieval="Pinned artifacts, evidence and independent reconciliation",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(281,527368,16020,192)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
