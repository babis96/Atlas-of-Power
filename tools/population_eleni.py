"""Eleni v1.2 historical parliamentary corpus, CC BY 4.0.
Extracts printed speaker mentions, not unique resolved persons.
Source: Paris Aslanidis (2026), EKKE, DOI 10.57967/hf/11475.
"""
import argparse, hashlib, json, pathlib, re, unicodedata, urllib.request

BASE="https://huggingface.co/datasets/parisaslanidis/eleni/resolve/v1.2/data/sittings/"
CITATION="Aslanidis, P. (2026). Ελένη: Digital Corpus of Greek Parliamentary Proceedings, 1862–1967 (v1.2). EKKE. DOI:10.57967/hf/11475"
URL=re.compile(r"https://eleni\.ekke\.gr/\d{4}\.\d{2}\.\d{2}(?:~\d+)?")
SPEAKER=re.compile(r"^((?:[Α-ΩΆΈΉΊΌΎΏΪΫ]\.\s*){0,4}[Α-ΩΆΈΉΊΌΎΏΪΫ]{2,}(?:[\s-]+[Α-ΩΆΈΉΊΌΎΏΪΫ]{2,}){0,3})\.(?:\s|$)")
ROLE={"ΠΡΟΕΔΡΟΣ","ΑΝΤΙΠΡΟΕΔΡΟΣ","ΥΠΟΥΡΓΟΣ","ΠΡΩΘΥΠΟΥΡΓΟΣ","ΓΡΑΜΜΑΤΕΥΣ","ΒΟΥΛΕΥΤΗΣ","ΕΙΣΗΓΗΤΗΣ","ΦΩΝΑΙ","ΦΩΝΗ","ΣΥΝΕΔΡΙΑΣΙΣ","ΠΑΡΕΔΡΟΣ","ΚΥΡΙΟΣ","ΚΥΡΙΟΙ"}

def norm(s):
    return " ".join("".join(c for c in unicodedata.normalize("NFD",s.upper()) if not unicodedata.combining(c)).split())

def eligible(name):
    words=norm(name).replace("."," ").split()
    return bool(words) and not any(w in ROLE or w.startswith(("ΥΠΟΥΡΓ","ΠΡΟΕΔΡ","ΑΝΤΙΠΡΟΕΔΡ","ΣΥΝΕΔΡΙΑΣ")) for w in words)

def extract(row):
    url=row["url"]
    if not URL.fullmatch(url) or not 1862<=int(row["year"])<=1967: raise ValueError("unexpected historical source")
    withdrawn=set(row.get("withdrawn_rows") or [])
    lines=row["rows"]; labels=row["row_labels"]
    if len(lines)!=len(labels): raise ValueError("row anchors mismatch")
    speakers=set()
    # Paragraph starts are speaker candidates. Exact printed line anchors are
    # matched separately; ambiguous lines remain unanchored and are not emitted.
    for paragraph in re.split(r"\n\s*\n",row.get("text") or ""):
        m=SPEAKER.match(paragraph.lstrip())
        if m and eligible(m.group(1)): speakers.add(m.group(1))
    seen=set()
    for label,line in zip(labels,lines):
        if label in withdrawn: continue
        m=SPEAKER.match(line.lstrip())
        if not m or m.group(1) not in speakers: continue
        name=m.group(1)
        key=(url,str(label),name)
        if key in seen: continue
        seen.add(key)
        yield {"id":hashlib.sha256("\x1f".join(key).encode()).hexdigest(),"kind":"person_mention","name":name,"search_key":norm(name),"status":"unresolved_mention","source":url+"/"+str(label),"sitting":row["sitting"],"year":int(row["year"]),"license":"CC-BY-4.0","dataset_version":"v1.2","citation":CITATION}

def download(decade,out):
    if decade not in range(1860,1970,10): raise ValueError("invalid decade")
    out.mkdir(parents=True,exist_ok=True)
    file=out/(str(decade)+"s.parquet")
    if file.exists(): return file
    tmp=file.with_suffix(".part")
    req=urllib.request.Request(BASE+file.name,headers={"User-Agent":"AtlasHistoricalResearch/1.0"})
    try:
        with urllib.request.urlopen(req,timeout=60) as response,tmp.open("wb") as f:
            size=0
            while chunk:=response.read(1024*1024):
                size+=len(chunk)
                if size>200_000_000: raise ValueError("per-file byte limit")
                f.write(chunk)
        tmp.replace(file)
    finally:
        if tmp.exists(): tmp.unlink()
    return file

def process(files,out):
    import pyarrow.parquet as pq
    out.parent.mkdir(parents=True,exist_ok=True)
    ids=set();names=set();sittings=set();manifest=[]
    tmp=out.with_suffix(".part")
    try:
        with tmp.open("w",encoding="utf-8") as f:
            for file in files:
                with file.open("rb") as source:
                    sha=hashlib.file_digest(source,"sha256").hexdigest()
                manifest.append({"file":file.name,"sha256":sha,"bytes":file.stat().st_size,"source":BASE+file.name})
                pf=pq.ParquetFile(file)
                for batch in pf.iter_batches(batch_size=8,columns=["url","year","sitting","rows","row_labels","withdrawn_rows","text"]):
                    for row in batch.to_pylist():
                        sittings.add(row["sitting"])
                        for mention in extract(row):
                            if mention["id"] in ids: continue
                            ids.add(mention["id"]);names.add(mention["search_key"])
                            f.write(json.dumps(mention,ensure_ascii=False)+"\n")
        tmp.replace(out)
    finally:
        if tmp.exists(): tmp.unlink()
    report={"sittings":len(sittings),"mentions":len(ids),"distinct_name_keys_not_identities":len(names),"files":manifest,"citation":CITATION}
    out.with_suffix(".report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))

def self_test():
    r={"url":"https://eleni.ekke.gr/1862.12.19","year":1862,"sitting":"1862.12.19","rows":["ΠΡΟΕΔΡΟΣ. Λόγος","Α. ΔΟΚΙΜΗΣ. Λόγος","Α. ΔΟΚΙΜΗΣ. Άλλος","ΥΠΟΥΡΓΟΣ. Λόγος"],"row_labels":["1","2","3","4"],"withdrawn_rows":["3"],"text":"ΠΡΟΕΔΡΟΣ. Λόγος\n\nΑ. ΔΟΚΙΜΗΣ. Λόγος\n\nΥΠΟΥΡΓΟΣ. Λόγος"}
    m=list(extract(r))
    assert len(m)==1 and m[0]["source"].endswith("/2") and m[0]["status"]=="unresolved_mention"
    assert norm("Ἀ. Δοκίμης")=="Α. ΔΟΚΙΜΗΣ"
    assert not eligible("ΥΠΟΥΡΓΟΣ ΟΙΚΟΝΟΜΙΚΩΝ")
    print("PASS: synthetic speaker/role/anchor fixture")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--decade",action="append",type=int,default=[])
    p.add_argument("--parquet",action="append",type=pathlib.Path,default=[])
    p.add_argument("--cache",type=pathlib.Path)
    p.add_argument("--out",type=pathlib.Path)
    a=p.parse_args()
    if a.self_test: self_test()
    else:
        if not a.out or not (a.parquet or a.decade) or (a.decade and not a.cache): p.error("provide input, out and cache for downloads")
        process(a.parquet+[download(d,a.cache) for d in sorted(set(a.decade))],a.out)
