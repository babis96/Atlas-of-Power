#!/usr/bin/env python3
"""Visually transcribed complete Ilia and Kalavryta provinces, PDF 28."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p28_ileia_kalavryta"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
DATA=json.loads("[[28,\"Ηλείας\",\"Λετρίνων\",\"Πύργος\",734,833,1567],[28,\"Ηλείας\",\"Αγίου Γεωργίου\",\"Άγιος Γεώργιος\",17,32,49],[28,\"Ηλείας\",\"Αγίου Ιωάννου\",\"Άγιος Ιωάννης (Ελίσσης)\",4,12,16],[28,\"Ηλείας\",\"Αγίου Ιωάννου\",\"Άγιος Ιωάννης (Λετρίνων)\",5,2,7],[28,\"Ηλείας\",\"Αμαλιάδος\",\"Αμαλιάς\",288,355,643],[28,\"Ηλείας\",\"Αμαλιάδος\",\"Μαραθιάς\",4,15,19],[28,\"Ηλείας\",\"Ανδραβίδας\",\"Ανδραβίδα\",79,59,138],[28,\"Ηλείας\",\"Ανδραβίδας\",\"Μπράτι\",1,2,3],[28,\"Ηλείας\",\"Βαρβασαίνης\",\"Βαρβάσαινα\",42,57,99],[28,\"Ηλείας\",\"Βαρθολομιού\",\"Βαρθολομιόν\",50,74,124],[28,\"Ηλείας\",\"Βουνάργου\",\"Βούναργον\",16,29,45],[28,\"Ηλείας\",\"Βουπρασίου\",\"Βουπράσιον (πρώην Ψάρι)\",42,46,88],[28,\"Ηλείας\",\"Βροχίτσης\",\"Βροχίτσα\",16,29,45],[28,\"Ηλείας\",\"Βυτινείκων\",\"Βυτινέικα\",9,16,25],[28,\"Ηλείας\",\"Γαστούνης\",\"Γαστούνη\",49,81,130],[28,\"Ηλείας\",\"Γερακίου\",\"Γεράκι\",11,13,24],[28,\"Ηλείας\",\"Γρανιτσεΐκων\",\"Γρανιτσέικα\",16,20,36],[28,\"Ηλείας\",\"Δουνεΐκων\",\"Δουνέικα ή Μεσολογγάκι\",9,15,24],[28,\"Ηλείας\",\"Καβάσιλα\",\"Καβάσιλα\",null,1,1],[28,\"Ηλείας\",\"Καραγιούζι\",\"Καραγιούζι\",4,24,28],[28,\"Ηλείας\",\"Καρδαμά\",\"Καρδαμάς\",12,24,36],[28,\"Ηλείας\",\"Κατακώλου\",\"Κατάκωλον\",29,43,72],[28,\"Ηλείας\",\"Κατσαρού\",\"Κατσαρού\",10,4,14],[28,\"Ηλείας\",\"Κελεβής\",\"Κελεβή\",2,6,8],[28,\"Ηλείας\",\"Κολυρίου\",\"Κολύρι\",56,73,129],[28,\"Ηλείας\",\"Κορακοχωρίου\",\"Κορακοχώρι\",5,7,12],[28,\"Ηλείας\",\"Κριεκουκίου\",\"Κριεκούκι\",74,103,177],[28,\"Ηλείας\",\"Κυλλήνης\",\"Κυλλήνη\",13,15,28],[28,\"Ηλείας\",\"Λαμπετίου\",\"Λαμπέτι\",10,15,25],[28,\"Ηλείας\",\"Λαστεΐκων\",\"Λαστέικα\",18,17,35],[28,\"Ηλείας\",\"Λεβεντοχωρίου\",\"Λεβεντοχώρι\",4,8,12],[28,\"Ηλείας\",\"Λεχαινών\",\"Λεχαινά\",57,86,143],[28,\"Ηλείας\",\"Μανωλάδος\",\"Μανωλάς\",45,19,64],[28,\"Ηλείας\",\"Μιρακίου ή Μοιράκας\",\"Μιράκια ή Μοιράκα\",3,3,6],[28,\"Ηλείας\",\"Μπουρδάνου\",\"Μπουρδάνον\",5,10,15],[28,\"Ηλείας\",\"Μυρσίνης\",\"Μυρσίνη\",39,57,96],[28,\"Ηλείας\",\"Μυρτιάς\",\"Μυρτιά\",21,34,55],[28,\"Ηλείας\",\"Ξυλοκέρας\",\"Ξυλοκέρα\",11,15,26],[28,\"Ηλείας\",\"Πλατάνου\",\"Πλάτανος\",29,59,88],[28,\"Ηλείας\",\"Ρόμεσι\",\"Ρόμεσι\",15,25,40],[28,\"Ηλείας\",\"Σαββαλίων\",\"Σαββάλια\",30,41,71],[28,\"Ηλείας\",\"Σαλμώνης\",\"Σαλμώνη\",5,6,11],[28,\"Ηλείας\",\"Σκουροχωρίου\",\"Σκουροχώρι\",38,44,82],[28,\"Ηλείας\",\"Σμίλας\",\"Σμίλα\",4,2,6],[28,\"Ηλείας\",\"Στρέφι\",\"Στρέφι\",8,15,23],[28,\"Ηλείας\",\"Τζόγιας\",\"Τζόγια\",25,38,63],[28,\"Ηλείας\",\"Χαβαρίου\",\"Χάβαρι\",28,50,78],[28,\"Καλαβρύτων\",\"Αγριδίου\",\"Αγρίδι\",2,1,3],[28,\"Καλαβρύτων\",\"Αλεσταίνης\",\"Αλέσταινα\",3,2,5],[28,\"Καλαβρύτων\",\"Καλαβρύτων\",\"Καλάβρυτα\",26,35,61],[28,\"Καλαβρύτων\",\"Κερτεζίου\",\"Κέρτεζι\",7,7,14],[28,\"Καλαβρύτων\",\"Πλατάνου\",\"Πλάτανος\",54,78,132],[28,\"Καλαβρύτων\",\"Φίλια\",\"Φίλια\",3,2,5]]")
TOTALS={"Ηλείας":[1992,2534,4526],"Καλαβρύτων":[95,125,220]}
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
            attrs={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Αχαΐας και Ήλιδος","province":province,"administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P28:ILEKAL:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive; names transcribed in monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==53 and len(series)==158 and len(excluded)==1
    for province,totals in TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[1]==province) for j in (4,5,6)]==totals
    assert [sum(r[j] or 0 for r in DATA if r[2]=="Αμαλιάδος") for j in (4,5,6)]==[292,370,662]
    assert [sum(r[j] or 0 for r in DATA if r[2]=="Ανδραβίδας") for j in (4,5,6)]==[80,61,141]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":158,"series":158,"settlements":53,"excluded_cells":1},"excluded":excluded,"province_checks":[{"province":k,"printed_total":v} for k,v in TOTALS.items()],"policy":"Two complete provinces; prefecture partial; printed dash omitted; no subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Ηλεία και Καλάβρυτα","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Ηλεία και Καλάβρυτα","url":URL+"#page=28","domain":"social","coverage":"1923","scope":"53 settlements, two complete historical provinces","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-020"},"retrieval":"Verified PDF hash, visually read cells and exact province totals","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
