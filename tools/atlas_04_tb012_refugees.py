#!/usr/bin/env python3
"""Table IV, page 22: Vonitsa and Mesolongi. Preserve doubtful cells as exclusions."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p22_b"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf#page=22"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
# Values followed by ? are inferred from arithmetic but never indexed.
DATA={
"Βονίτσης":[("Αστακού","commune","Αστακός",236,337,573),("Βάρνακας","commune","Βάτον",5,6,11),("Βονίτσης","commune","Βόνιτσα",345,537,882),("Ζαβέρδας","commune","Ζαβέρδα",182,228,410),("Ζαβίτσης","commune","Ζάβιτσα",14,26,40),("Θυρρείου","commune","Θύρρειον",23,19,42),("Κανδήλας","commune","Κανδήλα",56,72,128),("Κατούνας","commune","Κατούνα",56,51,107),("Κατοχής","commune","Κατοχή",10,9,"19?"),("Μαχαιρά","commune","Μαχαιρά",20,29,49),("Μοναστηρακίου","commune","Μοναστηράκι",43,48,91),("Μπερδενίκου","commune","Μπερδενίκος",15,17,32),("Μύτικα","commune","Μύτικας",52,64,116),("Παληαμπέλων","commune","Παληάμπελα",56,47,103),("Παληομάνινας","commune","Παληομάνινα",12,26,38),("Περατιάς","commune","Περατιά",8,32,40)],
"Μεσολογγίου":[("Μεσολογγίου","municipality","Μεσολόγγιον",738,1153,1891),("Αγγελοκάστρου","commune","Αγγελόκαστρον",18,35,53),("Αγίου Γεωργίου","commune","Άγιος Γεώργιος",7,8,15),("Αγίου Ηλία","commune","Άγιος Ηλίας",2,1,3),("Αιτωλικού","commune","Αιτωλικόν",100,128,228),("Γαβαλού","commune","Γαβαλού",23,52,75),("Γαλατά","commune","Γαλατάς",16,12,28),("Γαλατά","commune","Κρυονέρι",13,4,17),("Γραμματικού","commune","Γραμματικόν",17,"11?",28),("Ευηνοχωρίου","commune","Ευηνοχώριον",5,3,8),("Ζευγαρακίου","commune","Ζευγαράκι",None,2,2),("Ματαράγγας","commune","Ματαράγγα",48,75,123),("Μπουρλεσίου","commune","Μπουρλέσια",27,43,70),("Νεοχωρίου","commune","Νεοχώρι",36,25,"61?"),("Παπαδατών","commune","Παπαδάταις",16,24,40),("Σταμνών","commune","Σταμνά",22,15,37)]}
TOTALS={"Βονίτσης":[1133,1548,2681],"Μεσολογγίου":[1088,1591,2679]}
def calc(v):return 0 if v is None else int(v.rstrip("?")) if isinstance(v,str) else v
def read(p):return json.loads(p.read_text(encoding="utf-8"))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def normalize(pdf):
    assert hashlib.sha256(pdf.read_bytes()).hexdigest()==HASH
    assert not (ROOT/PATH).exists()
    series=[];excluded=[];checks=[];seen=set()
    for pi,(province,rows) in enumerate(DATA.items(),1):
        for ri,(admin,level,name,m,f,t) in enumerate(rows,1):
            assert (province,admin,name) not in seen;seen.add((province,admin,name))
            assert calc(m)+calc(f)==calc(t)
            raw=[m,f,t]
            for col,(measure,value) in enumerate(zip(("Άρρενες","Θήλεις","Σύνολο"),raw),1):
                attrs={"table":"IV","pdf_page":22,"prefecture":"Αιτωλίας και Ακαρνανίας","province":province,"administrative_heading":admin,"administrative_level":level,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_province":ri,"column":col,"transcription_cells":raw}
                if not isinstance(value,int):
                    excluded.append({**attrs,"reason":"printed_dash" if value is None else "faint_digit_inferred_for_arithmetic_only"});continue
                series.append({"indicator":f"ELSTAT:REF1923:IV:P22:B:{pi}:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":URL,"attribution":"ΕΛΣΤΑΤ, αναστατική έκδοση Απογραφής Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 22","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative heading; alternative measures not additive; normalized monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
        calculated=[sum(calc(r[j]) for r in rows) for j in (3,4,5)]
        assert calculated==TOTALS[province]
        checks.append({"province":province,"printed_total":TOTALS[province],"sum_with_faint_cells_reconciled":calculated,"row_count":len(rows)})
    assert len(seen)==32 and len(series)==92 and len(excluded)==4
    assert [sum(calc(r[j]) for r in DATA["Μεσολογγίου"][6:8]) for j in (3,4,5)]==[29,16,45]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":92,"series":92,"settlements":32,"excluded_cells":4},"excluded":excluded,"province_checks":checks,"commune_checks":[{"name":"Γαλατά","printed_total":[29,16,45]}],"policy":"Three faint digits and one printed dash excluded; subtotals are checks only. Spelling transcribed in monotonic Greek; Θύρρειον spelling reviewed against administrative heading."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, 1923 (Βόνιτσα, Μεσολόγγι)","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":92,"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":URL,"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=92
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες κατά οικισμό, Βόνιτσα και Μεσολόγγι","url":URL,"domain":"social","coverage":"1923","scope":"32 settlements; historical boundaries","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-012"},"retrieval":"Verified PDF hash and visually read cells; exclusions for faint digits","evidence":{**d["acquisition"],"data_commit":ref,"rows":92}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
