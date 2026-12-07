#!/usr/bin/env python3
"""Visually transcribed complete Patras province, PDF 29."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p29_patras"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
DATA=json.loads("[[29,\"Πατρών\",\"Πατρέων\",\"Πάτραι\",3625,5076,8701],[29,\"Πατρών\",\"Αγ. Βασιλ. (Γουναριάνικα)\",\"Αγ. Βασίλειος (Γουναριάνικα)\",49,48,97],[29,\"Πατρών\",\"Αγίου Γεωργίου (Ρίου)\",\"Άγιος Γεώργιος (Ρίου)\",32,40,72],[29,\"Πατρών\",\"Αλυσσού\",\"Αλυσσός\",71,60,131],[29,\"Πατρών\",\"Άνω Αχαΐας\",\"Άνω Αχαΐα\",20,36,56],[29,\"Πατρών\",\"Βραχνεΐκων\",\"Βραχνέικα\",155,161,316],[29,\"Πατρών\",\"Δραπάνου\",\"Δράπανος\",58,83,141],[29,\"Πατρών\",\"Εγλυκάδος\",\"Εγλυκάς\",6,6,12],[29,\"Πατρών\",\"Καμαρών\",\"Καμάραις\",74,179,253],[29,\"Πατρών\",\"Καμινίων\",\"Καμίνια\",70,63,133],[29,\"Πατρών\",\"Κάτω Αχαΐας\",\"Κάτω Αχαΐα\",126,169,295],[29,\"Πατρών\",\"Μιντιλογλίου\",\"Μιντιλόγλι\",109,115,224],[29,\"Πατρών\",\"Μποζαϊτίκων\",\"Μποζαΐτικα\",25,24,49],[29,\"Πατρών\",\"Σαγεΐκων\",\"Σαγέικα\",40,58,98],[29,\"Πατρών\",\"Σουδενεΐκων\",\"Σουδενέικα\",3,8,11],[29,\"Πατρών\",\"Τσουκαλεΐκων\",\"Τσουκαλέικα\",32,38,70],[29,\"Πατρών\",\"Χαλανδρίτσης\",\"Χαλανδρίτσα\",null,2,2],[29,\"Πατρών\",\"Ψαθοπύργου\",\"Ψαθόπυργος\",56,57,113]]")
TOTALS={"Πατρών":[4551,6223,10774]}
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
            series.append({"indicator":f"ELSTAT:REF1923:IV:P29:PAT:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, επ. {province} (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive; names transcribed in monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==18 and len(series)==53 and len(excluded)==1
    for province,totals in TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[1]==province) for j in (4,5,6)]==totals
    assert [4551+1535+1992+95,6223+1733+2534+125,10774+3268+4526+220]==[8173,10615,18788]
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":53,"series":53,"settlements":18,"excluded_cells":1},"excluded":excluded,"province_checks":[{"province":k,"printed_total":v} for k,v in TOTALS.items()],"policy":"Complete Patras province; printed dash omitted; prefecture total reconciled with previous batches; no subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Πάτρα","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Πάτρα","url":URL+"#page=29","domain":"social","coverage":"1923","scope":"18 settlements, complete Patras province","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-021"},"retrieval":"Verified PDF hash, visually read cells and exact province totals","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
