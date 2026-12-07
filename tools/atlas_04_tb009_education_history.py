#!/usr/bin/env python3
"""Source-attributed educational observations and historical refugee tables."""
import argparse,csv,hashlib,io,json,math,pathlib,re,subprocess
from collections import Counter,defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
RUN=47776400018
ART={"sdg":16041075200,"opri":16040278916,"refugees":16039074910}
HASH={"sdg":["cb74bb6a8d81f4aed1a173732545954a1ddd09008dbd55a4a14a4036723b0fea","99585009c5f097b886d3b41cc8c6646d2a7fea6bb6608cef5fbebed3f4207471","c21f774b7e16f0f86084d0338971e4d4f4a3768aa24f16edbc9ab39c7f077db8","e20f7797f820b86b65a82400249e12057243271e7732c0ceb9869c2e1e627b41"],"opri":["eac7b6f4ae6544974337d65e444330508b44ce94885b74364e59787be659bdac","4c4614cee7476f9d49fe370d5c89af16c3c2e364f2a0a00774f474f834d5bd73","3ef67caeb27bcbd65eb44dcc4129e940f29d8e9d048a7fcaf6d566edd83533e0","70c4e07c4d73cc440b410b81e00a80a57a14391603249e7594b151293d916f40"]}
ALLOWED={"Country's submission to UNESCO OECD Eurostat (UOE) joint data collection","Country's submission to UNESCO OECD Eurostat (UOE) joint data collection / POPULATION DATA: Eurostat, Population and Demography Database"}
UNITS={"%":"%","number":"number","years":"years","GPIA":"adjusted gender parity index","GPI":"gender parity index"}
UIS_TERMS="https://databrowser.uis.unesco.org/terms-and-conditions"
UIS_RIGHTS="CC BY-SA 4.0, UNESCO Institute for Statistics; adapted statistical data retain same licence; Eurostat population source acknowledged; no endorsement"
ELSTAT_URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
ELSTAT_TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
ELSTAT_RIGHTS="ELSTAT statistical data reuse with attribution; factual values only, no reproduced page images"
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,d):
    q=ROOT/p;q.parent.mkdir(parents=True,exist_ok=True)
    q.write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def checked(p,h):
    b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h,(str(p),"hash")
    return b
def uis(base,name,seen):
    folder=base/name;hh=HASH[name];m=json.loads((folder/"manifest.json").read_text());assert m["sha256"]==hh[0]
    rows=json.loads(checked(folder/"greece-2.json",hh[1]))
    meta=json.loads(checked(folder/"greece-5.json",hh[2]))
    labels={x["INDICATOR_ID"]:x["INDICATOR_LABEL_EN"].strip() for x in csv.DictReader(io.StringIO(checked(folder/"metadata-4.csv",hh[3]).decode("utf-8-sig")))}
    mm=defaultdict(list)
    for x in meta:assert x["COUNTRY_ID"]=="GRC";mm[x["INDICATOR_ID"],x["YEAR"]].append(x)
    groups=defaultdict(list);ex=Counter();states=Counter()
    assert len({(x["INDICATOR_ID"],x["YEAR"]) for x in rows})==len(rows)
    for x in rows:
        k=x["INDICATOR_ID"],x["YEAR"];assert x["COUNTRY_ID"]=="GRC";label=labels.get(k[0],"");u=re.search(r"\(([^()]*)\)\s*$",label)
        src=[v["METADATA"] for v in mm[k] if v["TYPE"]=="Source:Data sources"]
        if int(k[1])>2025:ex["after_2025"]+=1;continue
        if x["MAGNITUDE"]!="":ex["magnitude_"+x["MAGNITUDE"]]+=1;continue
        if not label:ex["unlabelled"]+=1;continue
        if not src or not all(v in ALLOWED for v in src):ex["other_or_unknown_source"]+=1;continue
        if not u or u[1] not in UNITS:ex["unit_not_reviewed"]+=1;continue
        if k in seen:ex["overlap"]+=1;continue
        seen.add(k);v=float(x["VALUE"]);assert math.isfinite(v)
        state={"":"reported_value","NAT_EST":"national_estimate","UIS_EST":"uis_estimate"}[x["QUALIFIER"]];states[state]+=1
        groups[k[0]].append({"period":k[1],"year":int(k[1]),"value":v,"raw":x["VALUE"],"state":state,"flag":x["QUALIFIER"] or None,"attributes":x,"source_metadata":mm[k]})
    ss=[]
    for k,rr in sorted(groups.items()):
        title=labels[k];suffix=re.search(r"\(([^()]*)\)\s*$",title)[1]
        ss.append({"indicator":"UIS:"+k,"original_indicator":k,"title":title,"unit":UNITS[suffix],"unit_label":suffix,"frequency":"annual","source":m["url"],"attribution":"Adapted from UNESCO Institute for Statistics (UIS), "+m["url"]+", extraction 2026-12-07; UOE and Eurostat population source acknowledged","rights":UIS_RIGHTS,"terms":UIS_TERMS,"observations":sorted(rr,key=lambda x:x["year"]),"archive_sha256":hh[0],"data_subset_sha256":hh[1],"metadata_subset_sha256":hh[2],"labels_sha256":hh[3]})
    assert (len(ss),sum(len(s["observations"]) for s in ss))=={"sdg":(88,1918),"opri":(592,15879)}[name]
    assert sum(ex.values())+sum(states.values())==len(rows)
    return ss,dict(ex),dict(states)
def refugees(base):
    checked(base/"refugees/refugees.pdf","caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8")
    # Visually checked PDF pages 74–77 / printed pages 89–92. Preserve original geography and table scope.
    t2=[("Ανατολική Μακεδονία",80691,38471,42220),("Δυτική Μακεδονία",12164,5661,6503),("Ήπειρος",11982,5060,6922),("Θεσσαλία και Άρτα",34025,14710,19315),("Θεσσαλονίκη",162418,74911,87507),("Θράκη",99913,47906,52007),("Ιόνια Νησιά",25455,10298,15157),("Κρήτη",28821,12611,16210),("Κυκλάδες",18850,7620,11230),("Λέσβος",57508,26114,31394),("Πελοπόννησος",46841,20322,26519),("Σάμος",21375,9194,12181),("Στερεά Ελλάδα και Εύβοια",158076,66120,91956),("Χίος",28312,12315,15997),("Σύνολο",786431,351313,435118)]
    t3=[("Στερεά Ελλάδα και Εύβοια",283710,17.8),("Θεσσαλία",26421,5.4),("Ιόνια Νησιά",3031,1.4),("Κυκλάδες",4498,3.5),("Πελοπόννησος",25319,2.4),("Μακεδονία",538595,38.1),("Ήπειρος",7583,2.4),("Νησιά Αιγαίου",51865,16.9),("Κρήτη",32671,8.5),("Δυτική Θράκη",96264,31.8)]
    t4=[("Μικρά Ασία",37728,589226,626954),("Ανατολική Θράκη",27057,229578,256635),("Πόντος",17528,164641,182169),("Βουλγαρία",20977,28050,49027),("Καύκασος",32421,14670,47091),("Κωνσταντινούπολη",4109,34349,38458),("Ρωσία",5214,6221,11435),("Σερβία",4611,1446,6057),("Αλβανία",1600,898,2498),("Δωδεκάνησα",355,383,738),("Ρουμανία",266,456,722),("Κύπρος",25,32,57),("Αίγυπτος",1,7,8),("Σύνολο",151892,1069957,1221849)]
    t5=[("Στην Ελλάδα",5045373,2516213,2529160),("Ανατολική Θράκη",216753,104658,112095),("Βουλγαρία",52840,27144,25696),("Κωνσταντινούπολη",49625,26304,23321),("Καύκασος",33690,17197,16493),("Μικρά Ασία",560556,259589,300967),("Πόντος",159945,77766,82179),("Λοιποί τόποι",85902,47364,38538),("Σύνολο",6204684,3076235,3128449)]
    for t in (t2,t5):
        assert all(x[1]==x[2]+x[3] for x in t)
        assert tuple(sum(x[i] for x in t[:-1]) for i in range(1,4))==t[-1][1:]
    assert all(x[1]+x[2]==x[3] for x in t4)
    assert tuple(sum(x[i] for x in t4[:-1]) for i in range(1,4))==t4[-1][1:]
    assert sum(x[1] for x in t3)==1069957
    ss=[]
    for table,year,rows,labels,scope in [(2,1923,t2,["Σύνολο προσφύγων","Άνδρες πρόσφυγες","Γυναίκες πρόσφυγες"],"Voluntary 1923 refugee census; not a complete count; historic administrative areas."),(3,1928,t3,["Πρόσφυγες από την απογραφή 1928","Ποσοστό προσφύγων"],"Published regional subset; table 3 total matches post-catastrophe category in table 4. Regional boundaries not harmonized to 1923."),(4,1928,t4,["Πριν τη Μικρασιατική Καταστροφή","Μετά τη Μικρασιατική Καταστροφή","Σύνολο προσφύγων"],"1928 refugee count by origin and arrival period; categories not annual flows."),(5,1928,t5,["Σύνολο πληθυσμού","Άνδρες","Γυναίκες"],"Birthplace of enumerated population, not nationality or refugee status. National total omitted because already in census collection.")]:
        for j,row in enumerate(rows):
            for k,v in enumerate(row[1:]):
                if table==5 and j==len(rows)-1 and k==0:continue
                unit="%" if table==3 and k==1 else "persons"
                page=72+table
                ss.append({"indicator":f"refugee-t{table}-r{j+1}-c{k+1}","title":f"{labels[k]} — {row[0]} (πίνακας {table})","unit":unit,"frequency":"census","source":ELSTAT_URL+"#page="+str(page),"attribution":"ΕΛΣΤΑΤ, Απογραφή Προσφύγων 1923, αναστατική έκδοση 2022, πίνακας "+str(table)+", σελ. "+str(87+table)+", μεταγραφή Atlas of Power","rights":ELSTAT_RIGHTS,"terms":ELSTAT_TERMS,"scope":scope,"dimensions":{"table":table,"historic_label":row[0],"measure":labels[k]},"observations":[{"period":str(year),"year":year,"value":v,"raw":str(v),"state":"reported_value","attributes":{"table":table,"row":j+1,"column":k+1,"printed_page":87+table,"pdf_page":page}}]})
    assert len(ss)==133
    return {"schema":1,"acquisition":{"run":RUN,"artifact":ART["refugees"]},"sha256":"caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8","series":ss,"counts":{"series":len(ss),"rows":len(ss)},"policy":"Original numeric cells, manually visually checked against PDF; no reproduced source images; selected columns only."}
def normalize(base):
    seen=set();parts=[];coverage={}
    for name in ("sdg","opri"):
        ss,ex,states=uis(base,name,seen);coverage[name]={"series":len(ss),"rows":sum(states.values()),"excluded":ex,"states":states}
        for j in range(0,len(ss),60):
            part=ss[j:j+60];cid=f"unesco_{name}_{j//60+1}"
            parts.append((cid,"UNESCO UIS — "+name.upper()+" ("+str(j//60+1)+")",{"schema":1,"acquisition":{"run":RUN,"artifact":ART[name]},"series":part,"counts":{"series":len(part),"rows":sum(len(s["observations"]) for s in part)}}))
    parts.append(("elstat_refugees_1923_1928","ΕΛΣΤΑΤ — πρόσφυγες και τόπος γέννησης 1923–1928",refugees(base)))
    manifest=[]
    for cid,label,d in parts:
        p="docs/atlas-04/"+cid+".json";assert not (ROOT/p).exists();write(p,d);manifest.append({"id":cid,"path":p,"label":label,**d["counts"]})
    assert sum(x["rows"] for x in manifest)==17930
    write("docs/atlas-04/tb009-education-history-manifest.json",{"schema":1,"collections":manifest,"coverage":coverage,"counts":{"rows":17930,"uis":17797,"refugees":133},"policy":"No NIL/NA placeholders, no 2026 observations; explicit units and UOE source only. Refugee tables selected source cells, regional categories and arrival period retained."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip);m=read("docs/atlas-04/tb009-education-history-manifest.json")
    for p in m["collections"]:
        cid=p["id"];path=p["path"];d=read(path);blob=git("rev-parse",ref+":"+path);assert git("hash-object",path)==blob and cid not in {x["id"] for x in c["collections"]}
        rows=d["series"];rights=rows[0]["rights"]
        c["collections"].append({"id":cid,"label":p["label"],"path":path.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":rights,"count":p["rows"],"unit":"numeric observations","origin_path":path})
        s["entries"].extend({"id":cid+":"+v["indicator"],"collection":cid,"url":v["source"],"rights":v["rights"],"terms":v["terms"],"kind":"official_statistical_source"} for v in rows)
        s["counts"][cid]=len(rows)
        i["entries"].append({"id":cid.replace("_","-"),"title":p["label"],"url":rows[0]["source"],"domain":"social","coverage":"see collection","scope":p["label"],"status":"integrated","rights":rights,"collection":cid,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-009"},"retrieval":"Exact acquired statistical source with selected and reviewed rows","evidence":{**d["acquisition"],"data_commit":ref,"rows":p["rows"]}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
