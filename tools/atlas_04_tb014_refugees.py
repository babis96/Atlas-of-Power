#!/usr/bin/env python3
"""Table IV, PDF pages 23–24, printed pages 2–3: Korinthia province, 1923."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p23_24_korinthia"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf#page=23"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
# Original headings and settlement names, monotonic transcription. The
# column combines municipalities and communes; no unsupported type inference.
DATA=[["Αγγελοκάστρου","Αγγελόκαστρον",1,4,5],["Αγίου Γεωργίου","Άγιος Γεώργιος",21,20,41],["Αγίων Θεοδώρων","Άγιοι Θεόδωροι",7,7,14],["Αθικίων","Αθίκια",10,13,23],["Άσσου","Άσσος",26,23,49],["Βέλλου","Βέλλον",120,120,240],["Βλαντουσίου","Βλαντούσια",8,4,12],["Βραχατίου","Βραχάτι",57,67,124],["Γκούρας","Γκούρα",1,3,4],["Δερβενίου","Δερβένι",28,38,66],["Δημηνίου","Δημήνιον",11,7,18],["Δούσιας","Δούσια",6,11,17],["Εξαμιλίων","Εξαμίλια",13,10,23],["Ζεμενού","Ζεμενόν",2,6,8],["Ζευγολατίου","Ζευγολατείον",42,46,88],["Ηρακλείου","Ηράκλειον",3,1,4],["Θολερού","Θολερόν",6,12,18],["Ισθμίας","Ισθμία",16,17,33],["Καίσαρι","Καίσαρι",3,2,5],["Καλυβίων","Καλύβια",1,None,1],["Καρυάς","Καρυά",3,2,5],["Καστανιάς","Καστανιά",2,None,2],["Κατακαλίου","Κατακάλιον",3,2,5],["Κάτω Ταρσού","Κάτω Ταρσός",1,None,1],["Κοκκωνίου","Κοκκώνι",17,13,30],["Κοντοσταύλου","Κοντόσταυλος",4,2,6],["Κορίνθου","Κόρινθος",888,1163,2051],["Κουτσίου Τσερεγουνίου","Κούτσι",3,2,5],["Κρηνών","Κρήναι",42,31,73],["Λαλιώτη","Λαλιώτη",5,4,9],["Λουτρακίου","Λουτράκι",20,15,35],["Μάτζανης","Μάτζανη",3,1,4],["Μελισίου","Μελίσι",11,13,24],["Μουλκίου","Μούλκι",29,30,59],["Μποζικών","Μποζικά",1,None,1],["Ξυλοκάστρου","Ξυλόκαστρον",219,217,436],["Παλαιάς Κορίνθου","Παλαιά Κόρινθος",17,20,37],["Παπαριτίου","Παπαρίτι",None,5,5],["Περιγιαλίου","Περιγιάλι",35,51,86],["Πιτσά","Πιτσά",7,1,8],["Πύργου","Πύργος",6,2,8],["Σικυωνίας","Σικυωνία",245,333,578],["Σικυώνος","Σικυών (Βασιλικόν)",22,12,34],["Σουληναρίου","Σουληνάρι",3,None,3],["Σουλίου","Σούλι",2,None,2],["Σπαρτινεΐκων","Σπαρτινέικα",4,4,8],["Στεφανίου","Στεφάνι",1,None,1],["Στιμάγκας","Στιμάγκα",1,None,1],["Στομίου","Στόμιον",13,16,29],["Συκιάς","Συκιά",7,21,28],["Χαλκίου","Χαλκί",2,5,7],["Χιλιομοδίου","Χιλιομόδιον",91,152,243]]
TOTAL=[2089,2528,4617]
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(pdf):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==HASH
    assert not (ROOT/PATH).exists()
    series=[];excluded=[]
    for ri,(admin,name,m,f,t) in enumerate(DATA,1):
        assert (m or 0)+(f or 0)==t
        for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
            page=23 if ri<=44 else 24
            attrs={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Αργολίδος και Κορινθίας","province":"Κορινθίας","administrative_heading":admin,"administrative_level":"municipality_or_commune","settlement":name,"level":"settlement","measure":measure,"printed_row":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:
                excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P23-24:KOR:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. Κορινθίας (1923)","unit":"persons","frequency":"census","source":URL.split("#")[0]+f"#page={page}","attribution":"ΕΛΣΤΑΤ, αναστατική έκδοση Απογραφής Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 23–24 (έντυπες 2–3)","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative heading; combined municipality/commune heading not further inferred. Alternative measures not additive.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len({x[1] for x in DATA})==52
    sums=[sum((x[j] or 0) for x in DATA) for j in (2,3,4)]
    assert sums==TOTAL and len(series)==147 and len(excluded)==9
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":147,"series":147,"settlements":52,"excluded_cells":9},"excluded":excluded,"province_checks":[{"province":"Κορινθίας","printed_total":TOTAL,"sum_of_settlement_rows":sums}],"policy":"Printed dashes excluded from numerical indexing, province total only as check; monotonic transcription; no inferred municipality/commune distinction."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, 1923 (Κόρινθος)","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":147,"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, επαρχία Κορινθίας","url":URL,"domain":"social","coverage":"1923","scope":"52 settlements, historical boundaries","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-014"},"retrieval":"Verified PDF hash and visually read cells; exact province reconciliation","evidence":{**d["acquisition"],"data_commit":ref,"rows":147}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
