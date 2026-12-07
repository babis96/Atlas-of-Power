#!/usr/bin/env python3
"""Table IV, Attica province, complete across PDF pages 25–26."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p25_26_attica"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
# Original names, monotonic spelling. Printed dash is None, never a published zero.
DATA=[
("Αθηναίων","Αθήναι",22392,34206,56598),("Αθηναίων","Αμαρούσιον",503,777,1280),("Αθηναίων","Δαφνί",None,2,2),("Αθηναίων","Ηράκλειον",5,14,19),("Αθηναίων","Καλλιθέα",1383,1953,3336),("Αθηναίων","Κηφισσιά",992,1256,2248),("Αθηναίων","Μοσχάτον",607,754,1361),("Αθηναίων","Μπραχάμι",3,12,15),("Αθηναίων","Ν. Λιόσια",36,43,79),("Αθηναίων","Π. Φάληρον",846,1258,2104),("Αθηναίων","Περιστέρι",2,6,8),("Αθηναίων","Τζιτζιφιές",148,191,339),("Αθηναίων","Χαλάνδριον",199,229,428),
("Λαυρεωτικής","Λαύριον",1333,1493,2826),("Λαυρεωτικής","Καμάριζα",134,140,274),("Πειραιώς","Πειραιεύς",19263,25072,44335),("Πειραιώς","Άγ. Ιωάν. Ρέντης",267,352,619),("Πειραιώς","Ν. Φάληρον",2148,3169,5317),
("Ασπροπύργου","Ασπρόπυργος",22,21,43),("Αφίδνης","Αφίδνη (Κιούρκα)",15,14,29),("Αχαρνών","Αχαρναί",57,52,109),("Γραμματικού","Γραμματικόν",9,12,21),("Καλάμου","Κάλαμος",6,5,11),("Καλυβίων Θορικού","Καλύβια Θορικού",13,20,33),("Καπανδριτίου","Καπανδρίτι",2,5,7),("Καπανδριτίου","Μάζι",2,3,5),("Κερατέας","Κερατέα",48,46,94),("Κερατέας","Πλάκα",19,19,38),("Κορωπίου","Κορωπί",37,40,77),("Κουβαρά","Κουβαράς",4,None,4),("Μαραθώνος","Μαραθών",36,46,82),("Μαραθώνος","Κάτω Σούλι",1,1,2),("Μαρκοπούλου Μεσογαίας","Μαρκόπουλον Μεσογαίας",26,29,55),("Μαρκοπούλου Ωρωπίων","Μαρκόπουλον Ωρωπίων",17,20,37),("Μαρκοπούλου Ωρωπίων","Μαλακάσα",37,36,73),("Μαρκοπούλου Ωρωπίων","Μαυροσουβάλα",13,14,27),("Μαρκοπούλου Ωρωπίων","Μήλεσι",6,6,12),("Μαρκοπούλου Ωρωπίων","Μπάφι",20,14,34),
("Παιανίας","Παιανία (Λιόπεσι)",26,30,56),("Παλλήνης","Κάντζα",1,3,4),("Σαλεσίου","Σάλεσι",3,2,5),("Σκάλας Ωρωπού","Σκάλα Ωρωπού",58,1159,1217),("Σκάλας Ωρωπού","Χαλκούτσι",23,12,35),("Σπάτα","Σπάτα",52,46,98),("Σπάτα","Αραπήνα",1,None,1),("Σπάτα","Πικέρμι",11,8,19),("Φυλής","Φυλή (Χασιά)",8,4,12),("Ωρωπού","Ωρωπός",3,4,7)]
SUBTOTALS={"Αθηναίων":[27116,40701,67817],"Λαυρεωτικής":[1467,1633,3100],"Πειραιώς":[21678,28593,50271],"Καπανδριτίου":[4,8,12],"Κερατέας":[67,65,132],"Μαραθώνος":[37,47,84],"Μαρκοπούλου Ωρωπίων":[93,90,183],"Σκάλας Ωρωπού":[81,1171,1252],"Σπάτα":[64,54,118]}
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(pdf):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==HASH
    assert not (ROOT/PATH).exists()
    series=[];excluded=[];seen=set()
    for ri,(admin,name,m,f,t) in enumerate(DATA,1):
        assert (admin,name) not in seen;seen.add((admin,name))
        assert (m or 0)+(f or 0)==t
        page=25 if ri<=11 else 26
        for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
            attrs={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Αττικής και Βοιωτίας","province":"Αττικής","administrative_heading":admin,"administrative_level":"municipality" if ri<=18 else "commune","settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_province":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P25-26:ATT:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. Αττικής (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==48 and len(series)==141 and len(excluded)==3
    for admin,totals in SUBTOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[0]==admin) for j in (2,3,4)]==totals
    assert [sum(r[j] or 0 for r in DATA) for j in (2,3,4)]==[50837,72598,123435]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":141,"series":141,"settlements":48,"excluded_cells":3},"excluded":excluded,"province_checks":[{"province":"Αττικής","printed_total":[50837,72598,123435]}],"administrative_checks":SUBTOTALS,"policy":"Province complete; prefecture partial; three printed dashes omitted; no administrative subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: επαρχία Αττικής","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, επαρχία Αττικής","url":URL+"#page=25","domain":"social","coverage":"1923","scope":"48 settlements, historical administrative boundaries; province complete","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-017"},"retrieval":"Verified PDF hash and visually read cells; exact nine administrative subtotals and province total","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
