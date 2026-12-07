#!/usr/bin/env python3
"""Visually transcribed complete Zyrnovo, Thasos and Kavala subadministrations, PDF 30–31."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p30_31_zyrnovo_thasos_kavala"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
DATA=json.loads("[[30,\"Ζυρνόβου\",\"Βέσμης\",\"Βέσμη\",50,53,103],[30,\"Ζυρνόβου\",\"Ζυρνόβου\",\"Ζύρνοβον\",97,87,184],[30,\"Ζυρνόβου\",\"Ζυρνόβου\",\"Λίσε\",115,143,258],[30,\"Ζυρνόβου\",\"Μπελοτίντσης\",\"Μπελοτίντσα\",54,55,109],[30,\"Ζυρνόβου\",\"Μπελοτίντσης\",\"Βούλκοβον\",52,69,121],[30,\"Ζυρνόβου\",\"Μπελοτίντσης\",\"Μαχαλετζίκ\",20,18,38],[30,\"Ζυρνόβου\",\"Μπορόβου\",\"Μπόροβον\",32,35,67],[30,\"Ζυρνόβου\",\"Σταρτίστης\",\"Στάρτιστα\",147,119,266],[30,\"Ζυρνόβου\",\"Σταρτίστης\",\"Κάτω Βροντού\",69,69,138],[30,\"Ζυρνόβου\",\"Σταρτίστης\",\"Κουμανίτσι\",40,33,73],[30,\"Ζυρνόβου\",\"Τερλισίου\",\"Τερλίς\",33,38,71],[30,\"Θάσου\",\"Άνω Θεολόγου\",\"Άνω Θεολόγος\",31,26,57],[30,\"Θάσου\",\"Καλλιρράχης\",\"Καλλιρράχη\",14,16,30],[30,\"Θάσου\",\"Κάστρου\",\"Λιμενάρια\",287,345,632],[30,\"Θάσου\",\"Λιμένος\",\"Λιμήν\",726,743,1469],[30,\"Θάσου\",\"Μαριαίς\",\"Μαριαίς\",1,1,2],[30,\"Θάσου\",\"Μεγάλου Καζαβητίου\",\"Μέγα Καζαβήτιον\",39,61,100],[30,\"Θάσου\",\"Παναγίας\",\"Παναγία\",38,49,87],[30,\"Θάσου\",\"Ποταμιάς\",\"Ποταμιά\",8,4,12],[30,\"Θάσου\",\"Ραχωνίου\",\"Ραχώνιον\",71,66,137],[30,\"Θάσου\",\"Σωτήρος\",\"Σωτήρος\",14,12,26],[30,\"Καβάλλας\",\"Δήμος Καβάλλας\",\"Καβάλλα\",7687,9197,16884],[30,\"Καβάλλας\",\"Δήμος Καβάλλας\",\"Κιουτσούκ-Ορμάν\",3,2,5],[31,\"Καβάλλας\",\"Ζυγού\",\"Ζυγός\",226,268,494],[31,\"Καβάλλας\",\"Ζυγού\",\"Κουρουτζού\",129,122,251],[31,\"Καβάλλας\",\"Ζυγού\",\"Μπολούσκα (Νέα Άβδηρα)\",59,60,119],[31,\"Καβάλλας\",\"Κουρίτας\",\"Κουρίτα\",1,null,1],[31,\"Καβάλλας\",\"Κουρίτας\",\"Κιζιλή\",35,40,75],[31,\"Καβάλλας\",\"Ναϊπλή\",\"Ναϊπλή\",15,19,34],[31,\"Καβάλλας\",\"Ναϊπλή\",\"Κόκκαλα\",30,44,74],[31,\"Καβάλλας\",\"Παλαιάς Καβάλλας\",\"Παλαιά Καβάλλα\",72,65,137],[31,\"Καβάλλας\",\"Παλαιάς Καβάλλας\",\"Χορασά\",12,4,16],[31,\"Καβάλλας\",\"Πρετζόβης\",\"Πρέτζοβα\",93,118,211],[31,\"Καβάλλας\",\"Πρετζόβης\",\"Κίναλη\",206,203,409],[31,\"Καβάλλας\",\"Πρετζόβης\",\"Μπατέμ Τσιφλίκ\",75,60,135],[31,\"Καβάλλας\",\"Πρετζόβης\",\"Μπερεκετλή\",55,66,121],[31,\"Καβάλλας\",\"Σέλιανης\",\"Σέλιανη\",239,257,496],[31,\"Καβάλλας\",\"Σέλιανης\",\"Ράχτσα\",109,116,225],[31,\"Καβάλλας\",\"Σουμπουτζούκ\",\"Κουρτλού\",45,54,99]]")
TOTALS={"Ζυρνόβου":[709,719,1428],"Θάσου":[1229,1323,2552],"Καβάλλας":[9091,10695,19786]}
ADMIN_TOTALS=json.loads("{\"Βέσμης\":[50,53,103],\"Ζυρνόβου\":[212,230,442],\"Μπελοτίντσης\":[126,142,268],\"Μπορόβου\":[32,35,67],\"Σταρτίστης\":[256,221,477],\"Τερλισίου\":[33,38,71],\"Άνω Θεολόγου\":[31,26,57],\"Καλλιρράχης\":[14,16,30],\"Κάστρου\":[287,345,632],\"Λιμένος\":[726,743,1469],\"Μαριαίς\":[1,1,2],\"Μεγάλου Καζαβητίου\":[39,61,100],\"Παναγίας\":[38,49,87],\"Ποταμιάς\":[8,4,12],\"Ραχωνίου\":[71,66,137],\"Σωτήρος\":[14,12,26],\"Δήμος Καβάλλας\":[7690,9199,16889],\"Ζυγού\":[414,450,864],\"Κουρίτας\":[36,40,76],\"Ναϊπλή\":[45,63,108],\"Παλαιάς Καβάλλας\":[84,69,153],\"Πρετζόβης\":[429,447,876],\"Σέλιανης\":[348,373,721],\"Σουμπουτζούκ\":[45,54,99]}")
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
            attrs={"table":"IV","pdf_page":page,"printed_page":page-21,"prefecture":"Δράμας","province":province,"administrative_kind":"subadministration","administrative_heading":admin,"settlement":name,"level":"settlement","measure":measure,"row_in_transcribed_batch":ri,"column":col,"printed_cells":[m if m is not None else "—",f if f is not None else "—",t]}
            if value is None:excluded.append({**attrs,"reason":"printed_dash"});continue
            series.append({"indicator":f"ELSTAT:REF1923:IV:P30-31:ZYRTHAKAV:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, υποδ. {province} (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive; names transcribed in monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==39 and len(series)==116 and len(excluded)==1
    for province,totals in TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[1]==province) for j in (4,5,6)]==totals
    for admin,totals in ADMIN_TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[2]==admin) for j in (4,5,6)]==totals
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":116,"series":116,"settlements":39,"excluded_cells":1},"excluded":excluded,"admin_checks":ADMIN_TOTALS,"province_checks":[{"province":k,"printed_total":v} for k,v in TOTALS.items()],"policy":"Three complete subadministrations; 24 administrative groups reconciled; historical spelling provisional; printed dash omitted; no subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Ζύρνοβο, Θάσος, Καβάλα","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Ζύρνοβο, Θάσος, Καβάλα","url":URL+"#page=30","domain":"social","coverage":"1923","scope":"39 settlements, three complete subadministrations; historical spellings provisional","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-023"},"retrieval":"Verified PDF hash, visually read cells and exact province totals","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
