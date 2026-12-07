#!/usr/bin/env python3
"""Visually transcribed complete Thebes and Lebadeia provinces, PDF 26–27."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p26_27_boeotia"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
DATA=json.loads("[[26,\"Θηβών\",\"Αγίων Θεοδώρων\",\"Άγ. Θεόδωροι\",88,105,193],[26,\"Θηβών\",\"Δερβενοσαλεσίου\",\"Δερβενοσάλεσι\",3,2,5],[26,\"Θηβών\",\"Δομβραίνης\",\"Δομβραίνα\",6,9,15],[26,\"Θηβών\",\"Δρίτσης\",\"Δρίτσα\",4,2,6],[26,\"Θηβών\",\"Ερημοκάστρου\",\"Ερημόκαστρον\",7,8,15],[26,\"Θηβών\",\"Θηβών\",\"Θήβαι\",347,429,776],[26,\"Θηβών\",\"Θίσβης\",\"Θίσβη (Κακόσι)\",3,5,8],[26,\"Θηβών\",\"Καπαρελίου Πλαταιών\",\"Καπαρέλι\",8,6,14],[26,\"Θηβών\",\"Καρδίτσης\",\"Καρδίτσα\",1,1,2],[26,\"Θηβών\",\"Λεύκτρων\",\"Λεύκτρα (Παραπούγγια)\",11,20,31],[26,\"Θηβών\",\"Λιατάνης\",\"Λιατάνη\",2,1,3],[26,\"Θηβών\",\"Μουρικίου\",\"Μουρίκι\",107,123,230],[26,\"Θηβών\",\"Μουσταφάδων\",\"Μουσταφάδες\",3,1,4],[26,\"Θηβών\",\"Μπάλτσης\",\"Μπάλτσα\",4,1,5],[26,\"Θηβών\",\"Μπάλτσης\",\"Λουτουφί\",8,7,15],[27,\"Θηβών\",\"Ξηρονομής\",\"Έξαρχος\",2,4,6],[27,\"Θηβών\",\"Παλαιοπαναγιάς\",\"Παλαιοπαναγιά\",null,3,3],[27,\"Θηβών\",\"Πυρί\",\"Πυρί\",32,35,67],[27,\"Θηβών\",\"Στανιατών\",\"Στανιάταις\",2,null,2],[27,\"Θηβών\",\"Σύρτσι\",\"Σύρτσι\",13,14,27],[27,\"Θηβών\",\"Σχηματαρίου\",\"Σχηματάριον\",3,4,7],[27,\"Θηβών\",\"Τανάγρας\",\"Τανάγρα (Βράτσι)\",6,6,12],[27,\"Θηβών\",\"Χαλίων\",\"Χάλια\",11,7,18],[27,\"Θηβών\",\"Χωστίων\",\"Χώστια\",16,14,30],[27,\"Λεβαδείας\",\"Αγίου Βλασίου\",\"Άγιος Βλάσιος\",6,3,9],[27,\"Λεβαδείας\",\"Αγίου Δημητρίου\",\"Άγιος Δημήτριος\",5,3,8],[27,\"Λεβαδείας\",\"Αραχώβης\",\"Αράχωβα\",11,10,21],[27,\"Λεβαδείας\",\"Βρανεζίου\",\"Βρανέζι\",2,null,2],[27,\"Λεβαδείας\",\"Γρανίτσης\",\"Γρανίτσα\",4,6,10],[27,\"Λεβαδείας\",\"Δαυλείας\",\"Δαύλεια\",17,24,41],[27,\"Λεβαδείας\",\"Λεβαδείας\",\"Λεβάδεια\",175,212,387],[27,\"Λεβαδείας\",\"Μαζίου\",\"Μάζι\",5,6,11],[27,\"Λεβαδείας\",\"Μουλκίου\",\"Μούλκι\",20,16,36],[27,\"Λεβαδείας\",\"Μουλκίου\",\"Αλίαρτος (Κριμπά)\",1,4,5],[27,\"Λεβαδείας\",\"Σιάχου\",\"Σιάχος\",2,2,4],[27,\"Λεβαδείας\",\"Σκριπού\",\"Σκριπού\",19,23,42]]")
TOTALS={"Θηβών":[687,807,1494],"Λεβαδείας":[267,309,576]}
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(pdf):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==HASH
    assert not (ROOT/PATH).exists()
    series=[];excluded=[];seen=set()
    for ri,(page,province,admin,name,m,f,t) in enumerate(DATA,1):
        key=(province,admin,name);assert key not in seen;seen.add(key)
        assert (m or 0)+(f or 0)==t
        for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
            attrs={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Αττικής και Βοιωτίας","province":province,"administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P26-27:BOE:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive; names transcribed in monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==36 and len(series)==105 and len(excluded)==3
    for province,totals in TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[1]==province) for j in (4,5,6)]==totals
    assert [sum(r[j] or 0 for r in DATA if r[2]=="Μπάλτσης") for j in (4,5,6)]==[12,8,20]
    assert [sum(r[j] or 0 for r in DATA if r[2]=="Μουλκίου") for j in (4,5,6)]==[21,20,41]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":105,"series":105,"settlements":36,"excluded_cells":3},"excluded":excluded,"province_checks":[{"province":k,"printed_total":v} for k,v in TOTALS.items()],"policy":"Two complete provinces; prefecture partial; printed dashes omitted; no subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Θήβα και Λεβαδεία","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Θήβα και Λεβαδεία","url":URL+"#page=26","domain":"social","coverage":"1923","scope":"36 settlements, two complete historical provinces","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-018"},"retrieval":"Verified PDF hash, visually read cells and exact province totals","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
