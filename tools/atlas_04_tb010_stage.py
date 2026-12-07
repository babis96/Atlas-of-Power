#!/usr/bin/env python3
"""Read-only TB010 staging; no statistical publication or guessed labels."""
import argparse, collections, gzip, hashlib, json, math, pathlib, re, subprocess, urllib.error, urllib.request
import xml.etree.ElementTree as ET

BASE = "https://sdmx.ilo.org/rest/"
PREFIXES = ("EMP_TEMP_SEX_AGE", "UNE_TUNE_SEX_AGE", "UNE_DEAP_SEX_AGE", "EAP_TEAP_SEX_AGE", "EAP_DWAP_SEX_AGE")
PDF_HASH = "caff7c2cb72542429d8c014f1e1daabe6b44c52668ddd64609d87c9c0cf93ab8"
def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
def save(p, v):
    p.write_text(json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")
def inventory(p):
    data=json.loads(p.read_text(encoding="utf-8"))
    fields=data["fields"]; rows=data["rows"]
    assert len(rows)==343717 and len(fields)==len(set(fields))
    required={"ref_area","indicator","source","sex","classif1","classif2","time","obs_value","obs_status"}
    assert required<=set(fields)
    dimensions={k:collections.Counter() for k in ("indicator","source","sex","classif1","classif2","obs_status")}
    key_counts=collections.Counter()
    counts=collections.Counter()
    for x in rows:
        assert set(x)==set(fields) and x["ref_area"]=="GRC"
        assert x["indicator"].startswith(PREFIXES) and x["time"].isdigit() and int(x["time"])<=2025
        for k,d in dimensions.items(): d[x[k]]+=1
        key_counts[tuple(x[k] for k in ("ref_area","indicator","source","sex","classif1","classif2","time"))]+=1
        try:
            v=float(x["obs_value"])
            counts["finite" if math.isfinite(v) else "not_finite"]+=1
        except (ValueError,TypeError):
            counts["not_numeric"]+=1
    return {"selected_rows":len(rows),"fields":fields,"sha256":sha(p),"numeric_states":dict(counts),
            "duplicate_key_rows":sum(n-1 for n in key_counts.values()),"distinct_keys":len(key_counts),
            "dimensions":{k:dict(v) for k,v in dimensions.items()},"period":[min(int(x["time"]) for x in rows),max(int(x["time"]) for x in rows)],
            "state":"staged_not_published"}
def parse_codelists(raw):
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw: raise ValueError("unexpected XML")
    root=ET.fromstring(raw)
    result={}
    for cl in root.iter():
        if cl.tag.rsplit("}",1)[-1]!="Codelist": continue
        key=cl.attrib.get("id")
        if not key or key in result: raise ValueError("missing or duplicate codelist")
        codes={}
        for node in cl:
            if node.tag.rsplit("}",1)[-1]!="Code": continue
            code=node.attrib["id"]
            if code in codes: raise ValueError("duplicate code")
            names={n.attrib.get("{http://www.w3.org/XML/1998/namespace}lang",""):n.text for n in node if n.tag.rsplit("}",1)[-1]=="Name"}
            codes[code]=names
        result[key]={"version":cl.attrib.get("version"),"agency":cl.attrib.get("agencyID"),"codes":codes}
    if not result: raise ValueError("no SDMX codelists")
    return result
def sdmx(out, inv):
    # This is the separately documented public SDMX service; never retry a denied request.
    requests={"catalog":"codelist?detail=allstubs","indicator":"codelist/ILO/CL_INDICATOR","employment":"datastructure/ILO/EMP_TEMP_SEX_AGE_NB?references=descendants"}
    report={}; dictionaries={}
    for key, suffix in requests.items():
        url=BASE+suffix
        try:
            req=urllib.request.Request(url,headers={"Accept":"application/vnd.sdmx.structure+xml;version=2.1","User-Agent":"Atlas-of-Power research"})
            with urllib.request.urlopen(req,timeout=25) as response:
                raw=response.read(25000001)
            if not raw or len(raw)>25000000: raise ValueError("size limit")
            parsed=parse_codelists(raw)
            (out/(key+".xml")).write_bytes(raw)
            save(out/(key+".json"),parsed)
            report[key]={"url":url,"sha256":hashlib.sha256(raw).hexdigest(),"codelists":{k:len(v["codes"]) for k,v in parsed.items()},"state":"retrieved_unreviewed"}
            for k,v in parsed.items():
                if v["codes"]: dictionaries[k]=v
        except urllib.error.HTTPError as e:
            report[key]={"url":url,"state":"http_error","http":e.code}
            if e.code in (401,403,429): break
        except Exception as e:
            report[key]={"url":url,"state":"failed","error":str(e)[:400]}
    coverage={}
    for field, counts in inv["dimensions"].items():
        candidates=[]
        for k,v in dictionaries.items():
            overlap=set(counts)&set(v["codes"])
            if overlap:
                candidates.append({"codelist":k,"distinct_exact_matches":len(overlap),"matching_rows":sum(counts[x] for x in overlap)})
        coverage[field]=sorted(candidates,key=lambda x:-x["matching_rows"])[:10]
    return {"requests":report,"exact_code_overlap_diagnostic":coverage,"state":"review_required_no_code_translation"}
def refugees(p,out):
    assert sha(p)==PDF_HASH
    info=subprocess.check_output(["pdfinfo",str(p)],text=True)
    pages=int(re.search(r"^Pages:\s+(\d+)",info,re.M)[1])
    assert 77<=pages<=500
    page_info=[]
    for i in range(1,pages+1):
        text=subprocess.check_output(["pdftotext","-f",str(i),"-l",str(i),"-layout",str(p),"-"],timeout=20).decode("utf-8",errors="replace")
        page_info.append({"page":i,"characters":len(text.strip()),"digit_count":sum(c.isdigit() for c in text),"already_imported_modern_tables":i in range(74,78)})
    # Render a bounded sample of original pages, not already imported modern tables.
    # Images are staged privately within the workflow artifact, not committed to docs.
    candidates=[i for i in range(12,min(18,pages+1)) if i not in range(74,78)]
    for i in candidates:
        subprocess.run(["pdftoppm","-f",str(i),"-l",str(i),"-r","125","-png","-singlefile",str(p),str(out/("page-"+str(i)))],check=True,timeout=30)
    return {"sha256":sha(p),"pages":pages,"page_inventory":page_info,"rendered_pages":candidates,"state":"review_required_no_numeric_transcription"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--ilo",type=pathlib.Path,required=True);p.add_argument("--refugees",type=pathlib.Path,required=True);p.add_argument("--out",type=pathlib.Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    inv=inventory(a.ilo)
    save(a.out/"ilo-inventory.json",inv)
    save(a.out/"ilo-sdmx-report.json",sdmx(a.out,inv))
    save(a.out/"refugees-inventory.json",refugees(a.refugees,a.out))
    print(json.dumps({"ilo_rows":inv["selected_rows"],"numeric_states":inv["numeric_states"],"duplicates":inv["duplicate_key_rows"],"sdmx":json.loads((a.out/"ilo-sdmx-report.json").read_text())["requests"],"refugee_pages":json.loads((a.out/"refugees-inventory.json").read_text())["pages"]},ensure_ascii=False))
if __name__=="__main__": main()
