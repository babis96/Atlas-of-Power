#!/usr/bin/env python3
"""Visually reviewed 1923 refugee census Table IV, PDF page 22.

Only settlement rows from three fully reconciled provinces. Commune and
municipality headings and printed totals are provenance/checks, not additional
search rows. A printed dash is not silently converted to numeric zero.
"""
import argparse, hashlib, json, pathlib, subprocess
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
PDF_SHA="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf#page=22"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data, source attribution; original page images not reproduced"
CID="elstat_refugees_1923_table_iv_p22"
PATH="docs/atlas-04/"+CID+".json"
# (original administrative heading, level, settlement, male, female, total)
DATA={
 "Βάλτου":[("Αμφιλοχίας","commune","Αμφιλοχία",235,326,561),
 ("Κριεκουκίου","commune","Κριεκούκι",3,3,6),
 ("Λεπενούς","commune","Λεπενού",14,24,38),
 ("Οχθίας","commune","Όχθια",15,26,41),
 ("Σαρδινίνων","commune","Σαρδίνινα",19,22,41),
 ("Σπάρτου","commune","Σπάρτος",10,14,24),
 ("Στάνου","commune","Στάνου",24,40,64)],
 "Ναυπακτίας":[("Ναυπάκτου","commune","Ναύπακτος",129,157,286)],
 "Τριχωνίας":[("Αγρινίου","municipality","Αγρίνιον",1195,1375,2570),
 ("Αγρινίου","municipality","Βελάουστα",1,None,1),
 ("Γουρίτσης","commune","Γουρίτσα",8,4,12),
 ("Δερβεκίστης","commune","Δερβέκιστα",2,None,2),
 ("Δοκιμίου","commune","Δοκίμιον",16,19,35),
 ("Κεφαλοβρύσου","commune","Κεφαλόβρυσον",13,20,33),
 ("Καλυβίων","commune","Καλύβια",5,8,13),
 ("Προστοβά","commune","Προστοβάς",1,1,2)]}
TOTALS={"Βάλτου":[320,455,775],"Ναυπακτίας":[129,157,286],"Τριχωνίας":[1241,1427,2668]}
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(pdf):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==PDF_SHA
    assert not (ROOT/PATH).exists()
    series=[];checks=[];seen=set()
    for pi,(province,rows) in enumerate(DATA.items(),1):
        for ri,(admin,level,name,m,f,t) in enumerate(rows,1):
            assert (province,admin,name) not in seen;seen.add((province,admin,name))
            assert (m or 0)+(f or 0)==t
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),(m,f,t)),1):
                if value is None:continue
                attrs={"table":"IV","pdf_page":22,"prefecture":"Αιτωλίας και Ακαρνανίας","province":province,
                   "administrative_heading":admin,"administrative_level":level,"settlement":name,"level":"settlement",
                   "measure":measure,"row_in_transcribed_province":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
                series.append({"indicator":f"ELSTAT:REF1923:IV:P22:{pi}:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)",
                    "unit":"persons","frequency":"census","source":URL,"attribution":"ΕΛΣΤΑΤ, αναστατική έκδοση Απογραφής Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 22",
                    "rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf only; historical administrative heading retained; male/female/total are alternative measures, not additive across measures.",
                    "dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
        calculated=[sum((r[j] or 0) for r in rows) for j in (3,4,5)]
        assert calculated==TOTALS[province]
        checks.append({"province":province,"printed_total":TOTALS[province],"sum_of_settlement_rows":calculated,"row_count":len(rows)})
    assert len(seen)==16 and len(series)==46
    assert [sum((r[j] or 0) for r in DATA["Τριχωνίας"][:2]) for j in (3,4,5)]==[1196,1375,2571]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":PDF_SHA},"series":series,"counts":{"rows":46,"series":46,"settlements":16,"omitted_printed_dashes":2},"province_checks":checks,"municipality_checks":[{"name":"Αγρινίου","printed_total":[1196,1375,2571]}],"untranscribed_provinces":["Βονίτσης","Μεσολογγίου"],"toponym_review":{"Κριεκούκι":"https://eetaa.gr/eetaa/metaboles/nommet_details.php?id=7"},"policy":"No administrative subtotal published as a separate observation; original dash retained as non-numeric."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, 1923 (Βάλτος, Ναυπακτία, Τριχωνία)","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":46,"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":URL,"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=46
    i["entries"].append({"id":"elstat-refugees-1923-table-iv-p22","title":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, πίνακας IV, PDF σελ. 22","url":URL,"domain":"social","coverage":"1923","scope":"16 settlements in three provinces; original boundaries","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-011"},"retrieval":"Verified PDF hash and visually read cells; province and municipality reconciliation","evidence":{**d["acquisition"],"data_commit":ref,"rows":46}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
