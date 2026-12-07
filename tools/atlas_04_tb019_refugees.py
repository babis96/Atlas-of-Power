#!/usr/bin/env python3
"""Visually transcribed complete Megaris and Aigialeia provinces, PDF 27."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p27_megaris_aigialeia"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
DATA=json.loads("[[27,\"Μεγαρίδος\",\"Αμπελακίου\",\"Αμπελάκι\",38,35,73],[27,\"Μεγαρίδος\",\"Βυλλίων\",\"Βύλλια\",2,5,7],[27,\"Μεγαρίδος\",\"Ελευσίνος\",\"Ελευσίς\",539,684,1223],[27,\"Μεγαρίδος\",\"Κριεκουκίου\",\"Κριεκούκι\",7,2,9],[27,\"Μεγαρίδος\",\"Μάνδρας\",\"Μάνδρα\",16,19,35],[27,\"Μεγαρίδος\",\"Μεγάρων\",\"Μέγαρα\",328,516,844],[27,\"Μεγαρίδος\",\"Σαλαμίνος\",\"Σαλαμίς\",206,247,453],[27,\"Μεγαρίδος\",\"Σαλαμίνος\",\"Παλούκια\",9,9,18],[27,\"Αιγιαλείας\",\"Αγριδεΐκων\",\"Αγριδεΐκα\",28,25,53],[27,\"Αιγιαλείας\",\"Αιγίου\",\"Αίγιον\",1079,1256,2335],[27,\"Αιγιαλείας\",\"Ακράτας\",\"Ακράτα\",77,102,179],[27,\"Αιγιαλείας\",\"Βαλημιτίκων\",\"Βαλημίτικα\",18,15,33],[27,\"Αιγιαλείας\",\"Γαρδενών\",\"Γαρδενά\",9,6,15],[27,\"Αιγιαλείας\",\"Διακοπτού\",\"Διακοπτόν\",12,15,27],[27,\"Αιγιαλείας\",\"Ελίκης\",\"Ελίκη (Ζευγολατιό)\",44,42,86],[27,\"Αιγιαλείας\",\"Ελίκης\",\"Ριζόμυλος\",2,1,3],[27,\"Αιγιαλείας\",\"Κακοχωρίου\",\"Κακοχώρι\",2,6,8],[27,\"Αιγιαλείας\",\"Κουλούρας\",\"Κουλούρα\",14,9,23],[27,\"Αιγιαλείας\",\"Λόγγου\",\"Λόγγος\",31,20,51],[27,\"Αιγιαλείας\",\"Μουρλά\",\"Μουρλά\",81,92,173],[27,\"Αιγιαλείας\",\"Πτέρης\",\"Πτέρη\",2,3,5],[27,\"Αιγιαλείας\",\"Σελιανιτίκων\",\"Σελιανίτικα\",31,28,59],[27,\"Αιγιαλείας\",\"Τεμένης\",\"Τεμένη\",41,35,76],[27,\"Αιγιαλείας\",\"Τραπέζης ή Νέας Βούρας\",\"Τράπεζα ή Νέα Βούρα\",4,7,11],[27,\"Αιγιαλείας\",\"Τρυπιών\",\"Τρυπιά\",52,64,116],[27,\"Αιγιαλείας\",\"Χατζή\",\"Χατζή\",8,7,15]]")
TOTALS={"Μεγαρίδος":[1145,1517,2662],"Αιγιαλείας":[1535,1733,3268]}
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
            attrs={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Αττικής και Βοιωτίας" if province=="Μεγαρίδος" else "Αχαΐας και Ήλιδος","province":province,"administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P27:MEGAIG:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive; names transcribed in monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==26 and len(series)==78 and len(excluded)==0
    for province,totals in TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[1]==province) for j in (4,5,6)]==totals
    assert [sum(r[j] or 0 for r in DATA if r[2]=="Σαλαμίνος") for j in (4,5,6)]==[215,256,471]
    assert [sum(r[j] or 0 for r in DATA if r[2]=="Ελίκης") for j in (4,5,6)]==[46,43,89]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":78,"series":78,"settlements":26,"excluded_cells":0},"excluded":excluded,"province_checks":[{"province":k,"printed_total":v} for k,v in TOTALS.items()],"policy":"Two complete provinces; distinct prefectures; no subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Μεγαρίδα και Αιγιάλεια","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Μεγαρίδα και Αιγιάλεια","url":URL+"#page=27","domain":"social","coverage":"1923","scope":"26 settlements, two complete historical provinces","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-019"},"retrieval":"Verified PDF hash, visually read cells and exact province totals","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
