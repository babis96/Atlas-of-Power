#!/usr/bin/env python3
"""Table IV, PDF page 24: remaining five provinces of Argolidos and Korinthias."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p24_remaining"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf#page=24"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
# Original names in monotonic transcription. None denotes a printed dash.
DATA={
"Κυθήρων":[("Αντικυθήρων","Αντικύθηρα",2,1,3),("Αρωνιαδίκων","Αρωνιάδικα",3,4,7),("Βιαραδίκων","Βιαράδικα",1,3,4),("Γερακαρίου","Γερακάρι",None,1,1),("Καρβουνάδων","Καρβουνάδες",20,28,48),("Κοντολιανίου","Κοντολιάνι",7,8,15),("Κυθήρων","Κύθηρα",28,23,51),("Λειβαδίου","Λειβάδιον",9,7,16),("Λογοθετιανίκων","Λογοθετιάνικα",8,8,16),("Μιτάτων","Μιτάτα",1,3,4),("Μυλοποτάμου","Μυλοπόταμον",27,42,69),("Πιτσινιανίκων","Πιτσινιάνικα",18,11,29),("Ποταμού","Ποταμός",54,78,132),("Φράτσιας","Φράτσια",7,16,23),("Φριλιγκιανίκων","Φριλιγκιάνικα",9,19,28)],
"Ναυπλίας":[("Ναυπλιέων","Ναύπλιον",526,800,1326),("Ναυπλιέων","Πρόνοια",2,3,5),("Ανυφί","Ανυφί",3,3,6),("Δημαίνης","Δήμαινα",1,3,4),("Κορονίου","Κορόνι",None,1,1),("Λυγουρίου","Λυγουριόν",6,3,9),("Μέρμπακα","Μέρμπακας",8,21,29),("Νέας Επιδαύρου","Νέα Επίδαυρος",5,8,13),("Παλαιάς Επιδαύρου","Παλαιά Επίδαυρος",20,20,40)],
"Σπετσών και Ερμιονίδος":[("Ερμιόνης","Ερμιόνη",168,233,401),("Κρανιδίου","Κρανίδιον",312,572,884),("Πορτοχελίου","Πορτοχέλι",23,38,61),("Σπετσών","Σπέτσαι",590,812,1402)],
"Τροιζηνίας":[("Άνω Φαναρίου","Άνω Φανάρι",2,1,3),("Γαλατά","Γαλατάς",44,51,95),("Δαμαλά","Δαμαλάς",5,3,8),("Δάρας","Δάρα",8,None,8),("Κουνουπίτσης","Κουνουπίτσα",3,3,6),("Μεγαλοχωρίου","Μεγαλοχώρι",2,2,4),("Μεθάνων","Μέθανα",None,3,3),("Πόρου","Πόρος",263,413,676)],
"Ύδρας":[("Ύδρας","Ύδρα",349,632,981)]}
TOTALS={"Κυθήρων":[194,252,446],"Ναυπλίας":[571,862,1433],"Σπετσών και Ερμιονίδος":[1093,1655,2748],"Τροιζηνίας":[327,476,803],"Ύδρας":[349,632,981]}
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
                attrs={"table":"IV","pdf_page":24,"printed_page":3,"prefecture":"Αργολίδος και Κορινθίας","province":province,"administrative_heading":admin,"administrative_level":"municipality" if province=="Ναυπλίας" and ri<=2 else "municipality_or_commune","settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_province":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
                if value is None:
                    excluded.append({**attrs,"reason":"printed_dash"});continue
                series.append({"indicator":f"ELSTAT:REF1923:IV:P24:REST:{pi}:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":URL,"attribution":"ΕΛΣΤΑΤ, αναστατική έκδοση Απογραφής Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. 24 (έντυπη 3)","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative heading; monotonic transcription; alternative measures not additive.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
        calculated=[sum((r[j] or 0) for r in rows) for j in (2,3,4)]
        assert calculated==TOTALS[province],(province,calculated)
        checks.append({"province":province,"printed_total":TOTALS[province],"sum_of_settlement_rows":calculated,"row_count":len(rows)})
    assert len(seen)==37 and len(series)==107 and len(excluded)==4
    assert [sum((r[j] or 0) for r in DATA["Ναυπλίας"][:2]) for j in (2,3,4)]==[528,803,1331]
    prior=[read(ROOT/"docs/atlas-04"/x) for x in ("elstat_refugees_1923_table_iv_p23_argos.json","elstat_refugees_1923_table_iv_p23_24_korinthia.json")]
    all_checks=[x for d in prior for x in d["province_checks"]]+checks
    assert [sum(x["printed_total"][j] for x in all_checks) for j in range(3)]==[4995,6920,11915]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":107,"series":107,"settlements":37,"excluded_cells":4},"excluded":excluded,"province_checks":checks,"municipality_checks":[{"name":"Ναυπλιέων","printed_total":[528,803,1331]}],"prefecture_check":{"printed_total":[4995,6920,11915],"province_total_count":7,"previous_collections":["elstat_refugees_1923_table_iv_p23_argos","elstat_refugees_1923_table_iv_p23_24_korinthia"]},"policy":"No administrative subtotals indexed; four dashes preserved; monotonic transcription."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Κύθηρα, Ναύπλιο, Ερμιονίδα, Τροιζηνία, Ύδρα","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":URL,"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, υπόλοιπες πέντε επαρχίες Αργολίδος και Κορινθίας","url":URL,"domain":"social","coverage":"1923","scope":"37 settlements, historical boundaries","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-015"},"retrieval":"Verified PDF hash and visually read cells; exact seven-province prefecture reconciliation","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
