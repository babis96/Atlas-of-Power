#!/usr/bin/env python3
"""TB036 normalize reconciled DFIH and conservative Katerini leaf rows; no network writes."""
import hashlib,json,pathlib,subprocess,sys
P=pathlib.Path
R=P("docs/atlas-02")
D="dfih_laurium_balance_1910_1951"
K="elstat_refugees_1923_table_iv_p38_katerini"
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def path(cid):return P("docs/atlas-04/"+cid+".json")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def normalize(dfih,previous,refugees):
    assert not path(D).exists() and not path(K).exists()
    d=read(dfih);old=read(previous)
    stage=read("docs/atlas-05/tb035-dfih-laurium-staged.json")
    assert d["rights"]=="https://dfih.fr/use" and d["expected"]==d["attempted"]==len(d["rows"])==25 and not d["failures"]
    assert sorted(x["date"] for x in d["rows"])==[f"{y}-12-31" for y in stage["available_years"]]
    oldrows={r["date"]:r for r in old["rows"]};assert len(oldrows)==14
    series=[];seen=set()
    for r in d["rows"]:
        date=r["date"];year=int(date[:4]);assert r["url"]=="https://dfih.fr/issuers/2256/balance-sheets?date="+date
        assert len(r["sha256"])==64 and set(r["items"])=={"assets","liabilities"}
        totals=[]
        for side,items in r["items"].items():
            total_label="total actif" if side=="assets" else "total passif"
            total=[x for x in items if x["label"].casefold()==total_label];assert len(total)==1
            assert len({x["unit"] for x in items})==1
            assert sum(x["value"] for x in items if x["label"].casefold()!=total_label)==total[0]["value"]
            totals.append((total[0]["value"],total[0]["unit"]))
            if date in oldrows:
                def tuples(rs):return sorted((x["label"],x["value"],x["unit"]) for x in rs)
                assert tuples(items)==tuples(oldrows[date]["items"][side])
            for i,x in enumerate(items,1):
                key=(date,side,x["label"]);assert key not in seen;seen.add(key)
                assert isinstance(x["value"],int) and x["unit"] and x["raw"]
                assert int(x["raw"].replace(".","").replace(" ","").replace("\u00a0","").replace("\u202f",""))==x["value"]
                a={"issuer":"DFIH:2256","issuer_name":"Compagnie française des mines du Laurium","balance_date":date,"side":side,"source_label":x["label"],"source_unit":x["unit"],"is_total":x["label"].casefold()==total_label,"html_sha256":r["sha256"]}
                series.append({"indicator":f"DFIH:2256:{date}:{side}:{i}","title":f"Λαύριο — {x['label']} ({side}, {year})","unit":x["unit"],"frequency":"annual balance sheet","source":r["url"],"attribution":"Data for Financial History (DFIH), École d’économie de Paris, issuer 2256, balance sheet "+date,"rights":"DFIH public data reuse with attribution","terms":"https://dfih.fr/use","scope":"Historical nominal source units; totals and component rows are not additive; currency ambiguity and changing accounting labels retained; no ownership inference.","dimensions":a,"observations":[{"year":year,"period":date,"value":x["value"],"raw":x["raw"],"state":"reported_value","attributes":a}]})
        assert totals[0]==totals[1]
    assert len(series)==334
    write(path(D),{"schema":1,"acquisition":{"artifact":16099288796,"artifact_json_sha256":digest(dfih),"previous_artifact":16097951923,"balanced":25,"overlap_verified":14},"series":series,"excluded":[],"counts":{"rows":334,"series":334},"policy":"Preserve source label and unit; totals are nonadditive. No conversion or interpolation."})
    e=read("docs/atlas-05/tb036-refugees-katerini-staged.json");src=e["source"];assert digest(refugees)==src["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    series=[];excluded=[];seen=set();sums=[0,0,0]
    for ri,(admin,row) in enumerate([(admin,row) for admin,rr in e["groups"].items() for row in rr],1):
        page,name,m,f,t=row;assert (admin,name) not in seen;seen.add((admin,name));assert page==38 and m+f==t
        for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
            sums[col-1]+=value
            a={"table":"IV","pdf_page":38,"printed_page":17,"prefecture":"Θεσσαλονίκης","province":"Κατερίνης","administrative_kind":"municipality_or_community","administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col}
            if col==3 and name in e["derived_total_rows"]:
                excluded.append(dict(a,reason="rightmost digit clipped; derived from visible sex counts",derived_value=value));continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:KAT38:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, Κατερίνης (1923)","unit":"persons","frequency":"census","source":src["url"]+"#page=38","attribution":"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 38","rights":"ELSTAT factual statistical data with attribution; no reproduced page images","terms":"https://www.statistics.gr/en/web/guest/european-statistics-terms","scope":"Settlement leaf; historical spelling provisional; alternative measures not additive; clipped totals excluded.","dimensions":a,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":a}]})
    assert (len(seen),len(series),len(excluded))==(18,51,3) and sums==[1718,1796,3514]
    for admin,total in e["printed_subtotals"].items():assert [sum(row[i] for row in e["groups"][admin]) for i in (2,3,4)]==total
    write(path(K),{"schema":1,"acquisition":{"artifact":src["artifact"],"sha256":src["pdf_sha256"],"pdf_pages":[38]},"series":series,"excluded":excluded,"counts":{"rows":51,"series":51,"settlements":18,"excluded_cells":3},"partial_total":sums,"province_checks":e["printed_subtotals"],"policy":e["policy"]})
def register():
    ref=git("rev-parse","HEAD")
    c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert len(c["collections"])==261 and sum(x["count"] for x in c["collections"])==523163
    assert len(s["entries"])==11815 and len(i["entries"])==172
    for cid,label,domain,count,coverage,kind in [(D,"DFIH — Γαλλική Εταιρεία Μεταλλείων Λαυρίου: ισολογισμοί 1910–1951","economic",334,"1910–1951, selected years","historical_financial_source"),(K,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Κατερίνη","social",51,"1923","official_statistical_source")]:
        p=path(cid);d=read(p);vs=d["series"];v=vs[0]
        assert cid not in {x["id"] for x in c["collections"]}
        assert not any(x.get("collection")==cid for x in s["entries"]+i["entries"])
        assert sum(len(x["observations"]) for x in vs)==count
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        c["collections"].append(dict(id=cid,label=label,path=str(p).removeprefix("docs/"),adapter="external_economics",domain=domain,commit=ref,blob=blob,rights=v["rights"],count=count,unit="observations",origin_path=str(p)))
        s["entries"].extend(dict(id=cid+":"+x["indicator"],collection=cid,url=x["source"],rights=x["rights"],terms=x["terms"],kind=kind) for x in vs);s["counts"][cid]=len(vs)
        i["entries"].append(dict(id=cid.replace("_","-"),title=label,url=v["source"],domain=domain,coverage=coverage,scope=v["scope"],status="integrated",rights=v["rights"],collection=cid,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-036"},retrieval="Pinned artifact and independent arithmetic reconciliation",evidence=dict(d["acquisition"],data_commit=ref,rows=count)))
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])==12200
    assert len(c["collections"])==263 and len(i["entries"])==174
    for n,d in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,d)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
