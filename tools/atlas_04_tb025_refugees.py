#!/usr/bin/env python3
"""Visually transcribed complete Alexandroupolis subadministration, PDF page 32, right column."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p32_alexandroupolis"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
DATA=json.loads("[[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Αλεξανδρούπολις\",2707,3498,6205],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Άβας\",465,451,916],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Αγνάντια\",36,42,78],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Αετοχώρι\",22,30,52],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Άνθεια\",284,299,583],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Απαλός\",63,65,128],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Αρίστηνον\",87,93,180],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Ατάρνη\",29,35,64],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Αύρα\",27,21,48],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Δάμια\",126,126,252],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Δίκελλα\",57,53,110],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Δορίσκος\",95,93,188],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Δρυμός\",74,95,169],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Κίρκη\",2,3,5],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Κοίλα\",174,187,361],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Λουτρός\",247,224,471],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Μάκρη\",54,45,99],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Μελία\",452,455,907],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Μέστη\",51,62,113],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Μικρά Καβησσός\",96,92,188],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Μοναστηράκι\",81,74,155],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Μουσάκιον\",35,25,60],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Νέος Μαΐστρος\",174,205,379],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Νίψα\",126,127,253],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Πέραμα\",14,17,31],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Πλάκα\",1,1,2],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Ποταμός\",90,116,206],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Πυλαία\",203,234,437],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Συκορράχη\",233,273,506],[32,\"Αλεξανδρουπόλεως\",\"Αλεξανδρουπόλεως\",\"Φέρραι\",738,782,1520]]")
TOTALS=json.loads("{\"Αλεξανδρουπόλεως\":[6843,7823,14666]}")
ADMIN_TOTALS=TOTALS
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
            attrs={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Έβρου","province":province,"administrative_kind":"subadministration","administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P32:ALEX:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, υποδ. {province} (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive; names transcribed in monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==30 and len(series)==90 and len(excluded)==0
    for province,totals in TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[1]==province) for j in (4,5,6)]==totals
    for admin,totals in ADMIN_TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[2]==admin) for j in (4,5,6)]==totals
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":90,"series":90,"settlements":30,"excluded_cells":0},"excluded":excluded,"admin_checks":ADMIN_TOTALS,"province_checks":[{"province":k,"printed_total":v} for k,v in TOTALS.items()],"policy":"One complete subadministration; printed subtotal reconciled; historical spelling provisional; no subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Αλεξανδρούπολη","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Αλεξανδρούπολη","url":URL+"#page=32","domain":"social","coverage":"1923","scope":"30 settlements, one complete subadministration; historical spellings provisional","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-025"},"retrieval":"Verified PDF hash, visually read cells and exact subadministration subtotal","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
