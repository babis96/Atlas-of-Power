#!/usr/bin/env python3
"""TB041: normalize evidence-audited DFIH links and four source-local census districts."""
import hashlib,json,pathlib,subprocess,sys,collections,datetime,re
P=pathlib.Path
R=P("docs/atlas-02")
F=P("docs/atlas-05/dfih_greek_dated_links.json")
C=P("docs/atlas-04/elstat_refugees_1923_table_iv_p43_four_subdistricts.json")
TERMS="https://dfih.fr/use"
RIGHTS="DFIH public catalogue facts reusable with citation; https://dfih.fr/cite"
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def digest(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def key(r):return (r["person_id"],r["issuer_id"],r["start"],r["end"],r["role"])
ADAPTER=r''' case "dfih_dated":{
  if(d.schema!==1||!Array.isArray(d.rows)||d.rows.length!==c.count||d.terms!=="https://dfih.fr/use")throw Error("Invalid DFIH intervals");
  const seen=new Set();
  for(const x of d.rows){
   const date=v=>typeof v==="string"&&/^\d{4}-\d{2}-\d{2}$/.test(v)&&!Number.isNaN(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
   if(!Number.isSafeInteger(x.person_id)||!Number.isSafeInteger(x.issuer_id)||x.person_id<=0||x.issuer_id<=0||!date(x.start)||!date(x.end)||x.start>x.end||typeof x.role!=="string"||!x.role.trim()||typeof x.person_label!=="string"||!x.person_label.trim()||typeof x.issuer_label!=="string"||!x.issuer_label.trim()||!/^dfih-[a-f0-9]{64}$/.test(x.id)||seen.has(x.id)||x.source!=="https://dfih.fr/persons/"+x.person_id||x.issuer_url!=="https://dfih.fr/issuers/"+x.issuer_id||!/^\w{64}$/.test(x.page_sha256))throw Error("Invalid DFIH interval row");
   seen.add(x.id);
   add(x.id,x.person_label+" — "+x.issuer_label,x.role+" · "+x.start+" – "+x.end+" · Εμφανιζόμενο καταλογογραφικό διάστημα, όχι αποδεδειγμένη συνεχής θητεία ή ιδιοκτησία",x.source,{year:x.start,end:x.end,rights:c.rights,terms:d.terms,attribution:"Data for Financial History (DFIH), Paris School of Economics",status:"dated_catalogue_role",keywords:[x.person_id,x.issuer_id,x.role,x.issuer_url,"DFIH χρηματοπιστωτικό δίκτυο"]});
  }
 }break;
'''
def normalize(old,audit,pdf):
    assert not F.exists() and not C.exists()
    assert digest(old)=="65f99017ba3ae4d11132e30e1968150cba8aebf4f4d462bbcc76451ef23a7404"
    assert digest(audit)=="50fd89f5f137a40153d6be3a271941e174997c319b5320fc8c27c82912bb4249"
    a,b=read(old),read(audit)
    assert b["audit_gate"] is True and not b["failures"] and not b["stopped_for_access"] and b["prior_sha256"]==digest(old)
    assert len(a["rows"])==250 and len(b["additional_rows"])==221 and len(b["pages"])==64
    pages={p["person_id"]:p for p in b["pages"]};assert len(pages)==64
    assert all(p.get("match") is True and not p["added"] and not p["missing"] for p in b["pages"] if p["phase"]=="audit")
    names={}
    for x in read("docs/atlas-05/dfih_greek_financial_links.json")["rows"]:
        if x["kind"]=="person_catalogue_role":names.setdefault(x["target_id"],set()).add(x["label"])
    rows=[];seen=set()
    for x in a["rows"]+b["additional_rows"]:
        k=key(x);assert k not in seen;seen.add(k)
        pid,i,start,end,role=k;assert datetime.date.fromisoformat(start)<=datetime.date.fromisoformat(end)
        p=pages[pid];assert p["url"]==x["source"]==f"https://dfih.fr/persons/{pid}" and x["issuer_url"]==f"https://dfih.fr/issuers/{i}"
        visible=f'From {start} to {end}, {role} of {x["issuer_label"]}'
        ev=[e for e in p["evidence"] if e["issuer_id"]==i and e["visible_text"]==visible]
        assert len(ev)==1,(k,visible)
        assert re.fullmatch(r"[a-f0-9]{64}",p["page_sha256"]) and re.fullmatch(r"[a-f0-9]{64}",ev[0]["fragment_sha256"])
        assert pid in names
        label=" / ".join(sorted(names[pid]))
        ident="dfih-"+hashlib.sha256(json.dumps(k,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
        rows.append(dict(x,id=ident,person_label=label,page_sha256=p["page_sha256"],fragment_sha256=ev[0]["fragment_sha256"],retrieved_utc=p["retrieved_utc"],visible_text=ev[0]["visible_text"]))
    assert len(rows)==len(seen)==471
    assert collections.Counter(x["person_id"] for x in rows)=={pid:p["count"] for pid,p in pages.items()}
    write(F,dict(schema=1,terms=TERMS,rights=RIGHTS,rows=rows,acquisition=dict(prior_artifact=16106605294,audit_artifact=16106947072,prior_sha256=digest(old),audit_sha256=digest(audit)),scope="Source-local date coverage; no inferred ownership or continuous appointment."))
    e=read("docs/atlas-05/tb041-refugees-four-subdistricts-staged.json")
    assert digest(pdf)==e["source"]["pdf_sha256"]=="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
    totals=e["printed_province_totals"];expected={"Κονίτσης":[8,6,14],"Μετσόβου":[1,1,2],"Παραμυθίας":[404,502,906],"Πωγωνίου":[14,19,33]};assert totals==expected
    sums=collections.defaultdict(lambda:[0,0,0]);groups=collections.defaultdict(list);series=[];excluded=[];seen=set();checks=0
    for g in e["groups"]:
        province,num=g["province"],g["community_number"];assert province in expected and g["pdf_page"]==43
        groups[province].append(num)
        if g["printed_subtotal"] is not None:
            assert [sum((r[i] or 0) for r in g["rows"]) for i in (1,2,3)]==g["printed_subtotal"];checks+=1
        for ri,(name,m,f,t) in enumerate(g["rows"],1):
            ident=(province,num,name);assert ident not in seen;seen.add(ident);assert (m or 0)+(f or 0)==t
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attr=dict(table="IV",pdf_page=43,printed_page=22,prefecture="Ιωαννίνων",province=province,community_number=num,administrative_heading=g["heading"],administrative_kind="community",settlement=name,level="settlement",measure=measure,row_in_community=ri,column=col)
                if value is None:
                    assert (province,num,col) in {("Κονίτσης",2,1),("Πωγωνίου",4,1)};excluded.append(dict(attr,raw="—",reason="printed dash; not reported zero"));continue
                assert type(value) is int and value>=0;sums[province][col-1]+=value
                code={"Κονίτσης":"KON","Μετσόβου":"MET","Παραμυθίας":"PAR","Πωγωνίου":"POG"}[province]
                series.append(dict(indicator=f"ELSTAT:REF1923:IV:P43:{code}:{num}:{ri}:{col}",title=f"{measure} πρόσφυγες — {name}, {province} (1923)",unit="persons",frequency="census",source=e["source"]["url"]+"#page=43",attribution="ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 43",rights="ELSTAT factual statistical data with attribution; no reproduced page images",terms="https://www.statistics.gr/en/web/guest/european-statistics-terms",scope="Settlement leaf; historical spelling provisional; alternative measures not additive; printed dash excluded.",dimensions=attr,observations=[dict(year=1923,period="1923",value=value,raw=str(value),state="reported_value",attributes=attr)]))
    assert dict(sums)==expected and dict(groups)=={p:list(range(1,n+1)) for p,n in zip(expected,(2,1,13,5))}
    assert (len(seen),len(series),len(excluded),checks)==(25,73,2,3)
    write(C,dict(schema=1,acquisition=dict(artifact=16039074910,sha256=digest(pdf),pdf_pages=[43]),series=series,excluded=excluded,counts=dict(rows=73,series=73,settlements=25,excluded_cells=2),printed_province_totals=expected,policy=e["policy"]))
    p=R/"search-core.js";s=p.read_text();anchor=' case "external_economics":';assert s.count(anchor)==1 and 'case "dfih_dated"' not in s;p.write_text(s.replace(anchor,ADAPTER+anchor),encoding="utf-8")
def register():
    ref=git("rev-parse","HEAD");c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(273,525627,14279,184)
    for p,label,adapter,domain,n,kind,coverage in [(F,"DFIH — χρονολογημένα χρηματοπιστωτικά δίκτυα","dfih_dated","economy",471,"dated_financial_catalogue_link","Historical displayed date intervals"),(C,"ΕΛΣΤΑΤ — πρόσφυγες 1923: Κόνιτσα, Μέτσοβο, Παραμυθιά, Πωγώνι","external_economics","social",73,"official_statistical_source","1923")]:
        d=read(p);k=p.stem;rows=d["rows"] if p==F else d["series"];assert len(rows)==n and k not in {x["id"] for x in c["collections"]}
        blob=git("rev-parse",ref+":"+str(p));assert git("hash-object",str(p))==blob
        rights=RIGHTS if p==F else rows[0]["rights"];terms=TERMS if p==F else rows[0]["terms"]
        c["collections"].append(dict(id=k,label=label,path=str(p).removeprefix("docs/"),adapter=adapter,domain=domain,commit=ref,blob=blob,rights=rights,count=n,unit="catalogue_intervals" if p==F else "observations",origin_path=str(p)))
        s["entries"].extend(dict(id=k+":"+x["id" if p==F else "indicator"],collection=k,url=x["source"],rights=rights,terms=terms,kind=kind) for x in rows);s["counts"][k]=n
        i["entries"].append(dict(id=k.replace("_","-"),title=label,url=rows[0]["source"],domain=domain,coverage=coverage,scope=d.get("scope",d.get("policy")),status="integrated",rights=rights,collection=k,provenance={"type":kind,"batch":"ATLAS-MASTER-TB-041"},retrieval="Pinned artifacts, evidence and independent reconciliation",evidence=dict(d["acquisition"],data_commit=ref,rows=n)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(275,526171,14823,186)
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(*sys.argv[2:])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
