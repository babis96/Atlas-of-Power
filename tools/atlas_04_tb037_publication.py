#!/usr/bin/env python3
"""Normalize verified TB037 DFIH and Kilkis data; no network writes."""
import hashlib,json,pathlib,subprocess,sys,re,collections
P=pathlib.Path
R=P("docs/atlas-02")
K="elstat_refugees_1923_table_iv_p38_40_kilkis"
ISSUERS={2391:("Τράπεζα Αθηνών",365,30),2397:("Τράπεζα Θεσσαλονίκης",215,15),2616:("Σιδηρόδρομοι ΣΠΑΠ",35,2),3034:("Εταιρεία λιμένα Θεσσαλονίκης",311,22),10107:("Βιομηχανική και εμπορική εταιρεία Θεσσαλονίκης",143,8)}
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def path(cid):return P("docs/atlas-04/"+cid+".json")
def cid(i):return f"dfih_issuer_{i}_balance_sheets"
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def normalize(dfih,refugees):
    assert not any(path(x).exists() for x in [K,*map(cid,ISSUERS)])
    assert digest(dfih)=="613edcade7192bad27439f3752cf1740c8021728bb7c68ad15ec282fec5826cf"
    d=read(dfih);catalogue=read("docs/atlas-05/tb036-dfih-issuer-catalogue.json")
    targets={(x["id"],date) for x in catalogue["issuers"] if x["id"] in ISSUERS for date in x["balance_dates"]}
    assert d["rights"]=="https://dfih.fr/use" and d["expected"]==d["attempted"]==len(targets)==78
    assert len(d["rows"])==77 and len(d["failures"])==1 and not d["stopped_for_access"]
    assert {(r["issuer"],r["date"]) for r in d["rows"]+d["failures"]}==targets
    assert (d["failures"][0]["issuer"],d["failures"][0]["date"],d["failures"][0]["error"])==(2397,"1927-12-31","unbalanced assets")
    for issuer,(label,count,sheets) in ISSUERS.items():
        records=[r for r in d["rows"] if r["issuer"]==issuer];assert len(records)==sheets
        series=[];seen=set()
        for r in records:
            date=r["date"];year=int(date[:4]);assert r["url"]==f"https://dfih.fr/issuers/{issuer}/balance-sheets?date={date}"
            assert re.fullmatch("[a-f0-9]{64}",r["sha256"]) and set(r["items"])=={"assets","liabilities"}
            totals=[]
            for side,items in r["items"].items():
                total_label="total actif" if side=="assets" else "total passif"
                total=[x for x in items if x["label"].casefold()==total_label];assert len(total)==1
                assert len({x["unit"] for x in items})==1
                assert sum(x["value"] for x in items if x["label"].casefold()!=total_label)==total[0]["value"]
                totals.append((total[0]["value"],total[0]["unit"]))
                for i,x in enumerate(items,1):
                    key=(date,side,x["label"]);assert key not in seen;seen.add(key)
                    assert type(x["value"]) is int and x["unit"] and int(re.sub(r"[.\s]","",x["raw"]))==x["value"]
                    a={"issuer":f"DFIH:{issuer}","issuer_name":r["issuer_name"],"balance_date":date,"side":side,"source_label":x["label"],"source_unit":x["unit"],"is_total":x["label"].casefold()==total_label,"html_sha256":r["sha256"]}
                    series.append({"indicator":f"DFIH:{issuer}:{date}:{side}:{i}","title":f"{label} — {x['label']} ({side}, {year})","unit":x["unit"],"frequency":"annual balance sheet","source":r["url"],"attribution":f"Data for Financial History (DFIH), École d’économie de Paris, issuer {issuer}, balance sheet {date}","rights":"DFIH public data reuse with attribution","terms":"https://dfih.fr/use","scope":"Historical nominal source units; totals and component rows not additive; currency changes and accounting labels retained; no ownership inference.","dimensions":a,"observations":[{"year":year,"period":date,"value":x["value"],"raw":x["raw"],"state":"reported_value","attributes":a}]})
            assert totals[0]==totals[1]
        assert len(series)==count
        write(path(cid(issuer)),{"schema":1,"acquisition":{"artifact":16099733411,"artifact_json_sha256":digest(dfih),"issuer":issuer,"balanced":sheets},"series":series,"excluded":[x for x in d["failures"] if x["issuer"]==issuer],"counts":{"rows":count,"series":count},"policy":"Preserve source label and unit; totals nonadditive. No conversion or interpolation."})
    e=read("docs/atlas-05/tb037-refugees-kilkis-staged.json");src=e["source"];assert digest(refugees)==src["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    assert len(e["groups"])==35 and [g["community_number"] for g in e["groups"]]==list(range(1,36))
    series=[];excluded=[];seen=set();sums=[0,0]
    for g in e["groups"]:
        page,admin,num=g["pdf_page"],g["heading"],g["community_number"]
        assert page in (38,39,40)
        if g["printed_subtotal_sex"] is not None:assert [sum(r[i] for r in g["rows"]) for i in (1,2)]==g["printed_subtotal_sex"]
        for ri,(name,m,f) in enumerate(g["rows"],1):
            assert (num,name) not in seen;seen.add((num,name))
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις"),(m,f)),1):
                assert type(value) is int and value>=0
                sums[col-1]+=value
                a={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Θεσσαλονίκης","province":"Κιλκίς","administrative_kind":"municipality_or_community","administrative_heading":admin,"community_number":num,"settlement":name,"level":"settlement","measure":measure,"row_in_community":ri,"column":col}
                series.append({"indicator":f"ELSTAT:REF1923:IV:KILK38_40:{num}:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, Κιλκίς (1923)","unit":"persons","frequency":"census","source":src["url"]+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":"ELSTAT factual statistical data with attribution; no reproduced page images","terms":"https://www.statistics.gr/en/web/guest/european-statistics-terms","scope":"Settlement leaf; historical spelling provisional; alternative measures not additive; only sex columns transcribed.","dimensions":a,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":a}]})
            excluded.append(dict(pdf_page=page,community_number=num,settlement=name,column=3,reason="total column withheld pending independent visual verification"))
    assert (len(seen),len(series),len(excluded))==(112,224,112) and sums==e["printed_province_sex"]==[10060,9608] and sum(sums)==19668
    write(path(K),{"schema":1,"acquisition":{"artifact":src["artifact"],"sha256":src["pdf_sha256"],"pdf_pages":[38,39,40]},"series":series,"excluded":excluded,"counts":{"rows":224,"series":224,"settlements":112,"excluded_cells":112},"partial_total":sums,"policy":e["policy"]})
def register():
    ref=git("rev-parse","HEAD")
    c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert len(c["collections"])==263 and sum(x["count"] for x in c["collections"])==523548
    assert len(s["entries"])==12200 and len(i["entries"])==174
    targets=[(cid(j),"DFIH — "+v[0]+": ισολογισμοί","economic",v[1],"Selected historical balance dates","historical_financial_source") for j,v in ISSUERS.items()]
    targets.append((K,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Κιλκίς","social",224,"1923","official_statistical_source"))
    for collection,label,domain,count,coverage,kind in targets:
        p=path(collection);d=read(p);vs=d["series"];v=vs[0]
        assert collection not in {x["id"] for x in c["collections"]}
        assert not any(x.get("collection")==collection for x in s["entries"]+i["entries"])
        assert sum(len(x["observations"]) for x in vs)==count
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        c["collections"].append(dict(id=collection,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=v["rights"],count=count,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=collection+":"+x["indicator"],collection=collection,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in vs);s["counts"][collection]=len(vs)
        i["entries"].append(dict(id=collection.replace("_","-"),title=label,url=v["source"],domain=domain,coverage=coverage,scope=v["scope"],status="integrated",rights=v["rights"],collection=collection,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-037"},retrieval="Pinned artifact and independent arithmetic reconciliation",evidence=dict(d["acquisition"],data_commit=ref,rows=count)))
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])==13493
    assert len(c["collections"])==269 and len(i["entries"])==180
    assert sum(x["count"] for x in c["collections"])==524841
    for n,d in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,d)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
