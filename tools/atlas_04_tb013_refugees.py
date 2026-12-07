#!/usr/bin/env python3
"""Table IV, PDF page 23, printed page 2: Argos province, 1923."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p23_argos"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf#page=23"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
# Original headings and settlement names, monotonic transcription. The
# column combines municipalities and communes; no unsupported type inference.
DATA=[("Άργους","Άργος",333,458,791),("Αχλαδοκάμπου","Αχλαδόκαμπος",7,11,18),("Κουτσοποδίου","Κουτσοπόδι",5,2,7),("Κυβερίου","Κυβέρι",3,8,11),("Λιμνών","Λίμναις",5,10,15),("Μπουγιατίου","Μπουγιάτι",None,4,4),("Μυκηνών","Μυκήναι",3,4,7),("Πασσιάς","Πασσιά",6,6,12),("Πυργέλας","Πυργέλα",9,12,21),("Φρουσύνης","Φρουσύνα",1,None,1)]
TOTAL=[372,515,887]
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(pdf):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==HASH
    assert not (ROOT/PATH).exists()
    series=[];excluded=[]
    for ri,(admin,name,m,f,t) in enumerate(DATA,1):
        assert (m or 0)+(f or 0)==t
        for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
            attrs={"table":"IV","pdf_page":23,"printed_page":2,"prefecture":"Αργολίδος και Κορινθίας","province":"Άργους","administrative_heading":admin,"administrative_level":"municipality_or_commune","settlement":name,"level":"settlement","measure":measure,"printed_row":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:
                excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P23:ARG:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. Άργους (1923)","unit":"persons","frequency":"census","source":URL,"attribution":"ΕΛΣΤΑΤ, αναστατική έκδοση Απογραφής Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 23 (έντυπη 2)","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative heading; combined municipality/commune heading not further inferred. Alternative measures not additive.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len({x[1] for x in DATA})==10
    sums=[sum((x[j] or 0) for x in DATA) for j in (2,3,4)]
    assert sums==TOTAL and len(series)==28 and len(excluded)==2
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":28,"series":28,"settlements":10,"excluded_cells":2},"excluded":excluded,"province_checks":[{"province":"Άργους","printed_total":TOTAL,"sum_of_settlement_rows":sums}],"policy":"Printed dashes excluded from numerical indexing, province total only as check; monotonic transcription; no inferred municipality/commune distinction."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, 1923 (Άργος)","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":28,"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":URL,"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=28
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, επαρχία Άργους","url":URL,"domain":"social","coverage":"1923","scope":"10 settlements, historical boundaries","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-013"},"retrieval":"Verified PDF hash and visually read cells; exact province reconciliation","evidence":{**d["acquisition"],"data_commit":ref,"rows":28}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
