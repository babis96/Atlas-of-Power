#!/usr/bin/env python3
"""Visually transcribed complete Didymoteicho subadministration, PDF pages 32–33, right and left columns."""
import argparse,hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]
CID="elstat_refugees_1923_table_iv_p32_33_didymoteicho"
PATH="docs/atlas-04/"+CID+".json"
URL="https://elstat-outsourcers.statistics.gr/ELSTAT-Apografi_Prosfyges_1923.pdf"
TERMS="https://www.statistics.gr/en/web/guest/european-statistics-terms"
RIGHTS="ELSTAT factual statistical data with attribution; no reproduced page images"
HASH="caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
DATA=json.loads("[[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Διδυμότειχον\",1240,1280,2520],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Αβδέλλα\",18,25,43],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Αγριάνη\",91,88,179],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Αλεποχώρι\",79,89,168],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Αμόριον\",283,294,577],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Ασβεστάδες\",21,24,45],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Ασπρονέριον\",23,29,52],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Βρυσικά\",44,45,89],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Δελήτιον\",89,79,168],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Ελαφοχώριον\",89,87,176],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Ελληνοχώριον\",213,185,398],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Ζοφικόν\",158,170,328],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Θούριον\",134,121,255],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Θυρέα\",58,55,113],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Ιατράδες\",58,53,111],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Καρωτή\",84,74,158],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Κισσάριον\",101,85,186],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Κόρυμβος\",95,100,195],[32,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Κουφοβούνι\",92,82,174],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Κυανή\",85,78,163],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Λάβαρα\",233,253,486],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Λάδη\",24,17,41],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Μάνδρα\",70,70,140],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Μαυροκκλήσιον\",39,46,85],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Μεταξάδες\",8,9,17],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Μικροχώρι\",122,132,254],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Παλιούρι\",31,38,69],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Πετράδες\",125,135,260],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Ποιμενικόν\",48,46,94],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Πολιά\",28,31,59],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Πραγγή\",262,266,528],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Πρωτοκκλήσιον\",76,72,148],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Πύθιον\",105,113,218],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Σαράκιον\",277,278,555],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Σαύρα\",132,140,272],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Σεϊμέν-Τσιφλίκ\",58,71,129],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Σκουρτοχώριον\",40,42,82],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Τραϊά\",58,61,119],[33,\"Διδυμοτείχου\",\"Διδυμοτείχου\",\"Χιονάδες\",31,34,65]]")
TOTALS=json.loads("{\"Διδυμοτείχου\":[4822,4897,9719]}")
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
            series.append({"indicator":f"ELSTAT:REF1923:IV:P32-33:DIDYM:{ri}:{col}","title":f"{measure} πρόσφυγες — {name}, υποδ. {province} (1923)","unit":"persons","frequency":"census","source":URL+f"#page={page}","attribution":f"ΕΛΣΤΑΤ, Απογραφή Προσφύγων Απριλίου 1923, πίνακας IV, PDF σελ. {page}","rights":RIGHTS,"terms":TERMS,"scope":"Settlement leaf; historical administrative boundaries; alternative measures not additive; names transcribed in monotonic spelling.","dimensions":attrs,"observations":[{"year":1923,"period":"1923","value":value,"raw":str(value),"state":"reported_value","attributes":attrs}]})
    assert len(seen)==39 and len(series)==117 and len(excluded)==0
    for province,totals in TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[1]==province) for j in (4,5,6)]==totals
    for admin,totals in ADMIN_TOTALS.items():assert [sum(r[j] or 0 for r in DATA if r[2]==admin) for j in (4,5,6)]==totals
    write(ROOT/PATH,{"schema":1,"acquisition":{"artifact":16039074910,"run":47776400018,"sha256":HASH},"series":series,"counts":{"rows":117,"series":117,"settlements":39,"excluded_cells":0},"excluded":excluded,"admin_checks":ADMIN_TOTALS,"province_checks":[{"province":k,"printed_total":v} for k,v in TOTALS.items()],"policy":"One complete subadministration; printed subtotal reconciled; historical spelling provisional; no subtotals indexed."})
def register(ref):
    def git(*args):return subprocess.check_output(["git",*args],cwd=ROOT,text=True).strip()
    assert git("rev-parse","HEAD")==ref
    d=read(ROOT/PATH);cp=ROOT/"docs/atlas-02/collections.json";sp=ROOT/"docs/atlas-02/sources.json";ip=ROOT/"docs/atlas-02/research-intake.json"
    c,s,i=read(cp),read(sp),read(ip)
    assert CID not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+PATH);assert git("hash-object",PATH)==blob
    c["collections"].append({"id":CID,"label":"ΕΛΣΤΑΤ — πρόσφυγες 1923: Διδυμότειχο","path":PATH.removeprefix("docs/"),"adapter":"external_economics","domain":"social","commit":ref,"blob":blob,"rights":RIGHTS,"count":len(d["series"]),"unit":"numeric observations","origin_path":PATH})
    s["entries"].extend({"id":CID+":"+v["indicator"],"collection":CID,"url":v["source"],"rights":RIGHTS,"terms":TERMS,"kind":"official_statistical_source"} for v in d["series"]);s["counts"][CID]=len(d["series"])
    i["entries"].append({"id":CID.replace("_","-"),"title":"ΕΛΣΤΑΤ — πρόσφυγες 1923, Διδυμότειχο","url":URL+"#page=32","domain":"social","coverage":"1923","scope":"39 settlements, one complete subadministration; historical spellings provisional","status":"integrated","rights":RIGHTS,"collection":CID,"provenance":{"type":"official_statistical_source","batch":"ATLAS-MASTER-TB-026"},"retrieval":"Verified PDF hash, visually read cells and exact subadministration subtotal","evidence":{**d["acquisition"],"data_commit":ref,"rows":len(d["series"])}})
    write(cp,c);write(sp,s);write(ip,i)
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--normalize",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.normalize:normalize(a.normalize)
    else:register(a.register)
