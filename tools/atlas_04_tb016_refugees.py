#!/usr/bin/env python3
"""Table IV, PDF page 25: Arcadia, Arta and Aigina."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p25_arcadia_arta_aigina"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf#page=25"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
# Original names in monotonic transcription. None denotes a printed dash.
DATA={
"Γορτυνίας":[("Βαλτεσινίκου","Βαλτεσινίκον",3,11,14),("Βυζικίου","Βυζίκιον",1,2,3)],
"Κυνουρίας":[("Άστρους","Άστρος",13,11,24),("Λεωνιδίου","Λεωνίδιον",20,27,47),("Μασκλίνης","Μάσκλινα",11,25,36),("Μεσορράχης","Μεσορράχη",3,3,6)],
"Μαντινείας":[("Τριπόλεως","Τρίπολις",798,1253,2051),("Αγουρίων","Αγούρια",18,26,44),("Βερτζοβάς","Βερτζοβά",4,5,9),("Βλαχοκερασιάς","Βλαχοκερασιά",4,6,10),("Λεβιδίου","Λεβίδι",11,12,23),("Ριζών","Ρίζαις",6,8,14),("Στενού","Στενόν",7,8,15),("Τεγέας","Τεγέα",7,4,11)],
"Μεγαλοπόλεως":[("Λεονταρίου","Λεοντάριον",3,7,10),("Μεγαλοπόλεως","Μεγαλόπολις",181,313,494)],
"Άρτης":[("Αρταίων","Άρτα",864,1222,2086),("Αρταίων","Μονή Κάτω Παναγιά",11,40,51),("Αγνάντων","Άγναντα",2,3,5),("Κομποτίου","Κομπότι",101,79,180),("Πέτα","Πέτα",41,83,124),("Σελλάδων","Σελλάδες",43,45,88)],
"Φιλιππιάδος":[("Γραμμενίτσης","Γραμμενίτσα",2,5,7),("Κωστακιών","Κωστακιοί",48,44,92),("Στρεβίνας","Στρεβίνα",117,252,369)],
"Αιγίνης":[("Αιγίνης","Αίγινα",376,528,904),("Χαλασμένης","Χαλασμένη",12,16,28)]}
TOTALS={"Γορτυνίας":[4,13,17],"Κυνουρίας":[47,66,113],"Μαντινείας":[855,1322,2177],"Μεγαλοπόλεως":[184,320,504],"Άρτης":[1062,1472,2534],"Φιλιππιάδος":[167,301,468],"Αιγίνης":[388,544,932]}
PREFECTURES={"Αρκαδίας":["Γορτυνίας","Κυνουρίας","Μαντινείας","Μεγαλοπόλεως"],"Άρτης":["Άρτης","Φιλιππιάδος"],"Αττικής και Βοιωτίας":["Αιγίνης"]}
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(pdf):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==HASH
    assert not (ROOT/PATH).exists()
    series=[];excluded=[];checks=[];seen=set()
    for pi,(province,rows) in enumerate(DATA.items(),1):
        for ri,(admin,name,m,f,t) in enumerate(rows,1):
            assert (province,admin,name) not in seen;seen.add((province,admin,name))
            assert (m or 0)+(f or 0)==t
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                attrs={"table":"IV","pdf_page":25,"printed_page":4,"prefecture":next(k for k,v in PREFECTURES.items() if province in v),"province_level":"subadministration_section" if province=="Φιλιππιάδος" else "province","province":province,"administrative_heading":admin,"administrative_level":"municipality" if (province=="Άρτης" and ri<=2) or (province=="Μαντινείας" and ri==1) else "municipality_or_commune","settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_province":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
                if value is None:
                    excluded.append({**attrs,"reason":"printed_dash"});continue
                series.append({"indicator":f"ELSTAT:REF1923:IV:P25:{pi}:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":URL,"attribution":"ΕΛΣΤΑΤ, αναστατική έκδοση Απογραφής Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 25 (έντυπη 4)","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative heading; monotonic transcription; alternative measures not additive.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
        calculated=[sum((r[j] or 0) for r in rows) for j in (2,3,4)]
        assert calculated==TOTALS[province],(province,calculated)
        checks.append({"province":province,"printed_total":TOTALS[province],"sum_of_settlement_rows":calculated,"row_count":len(rows)})
    assert len(seen)==27 and len(series)==81 and len(excluded)==0
    assert [sum(r[j] for r in DATA["Άρτης"][:2]) for j in (2,3,4)]==[875,1262,2137]
    prefecture_checks=[]
    for name,total in {"Αρκαδίας":[1090,1721,2811],"Άρτης":[1229,1773,3002]}.items():
        assert [sum(TOTALS[p][j] for p in PREFECTURES[name]) for j in range(3)]==total
        prefecture_checks.append({"prefecture":name,"printed_total":total})
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":81,"series":81,"settlements":27,"excluded_cells":0},"excluded":excluded,"province_checks":checks,"municipality_checks":[{"name":"Αρταίων","printed_total":[875,1262,2137]}],"prefecture_checks":prefecture_checks,"policy":"No administrative subtotals indexed; Aigina is partial prefecture coverage. The historical section of Filippiada is not treated as a province."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Αρκαδία, Άρτα, Αίγινα","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":URL,"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Αρκαδία, Άρτα και Αίγινα","url":URL,"domain":"social","coverage":"1923","scope":"27 settlements, historical boundaries; Attica and Boeotia partial","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-016"},"retrieval":"Verified PDF hash and visually read cells; exact Arcadia and Arta prefecture totals and Aigina province","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
