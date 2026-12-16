"""Conservative Greek historical organization/person candidate rules.
Exact source line and character offsets; no identity resolution or assertions of fact.
"""
import argparse, collections, gzip, hashlib, json, pathlib, re, unicodedata
from population_eleni import CITATION, URL, download, norm

# Match title-case proper tokens, including historical accents, and limited connectors.
WORD=r"[Α-ΩΆΈΉΊΌΎΏΪΫἈ-ῼ][α-ωάέήίόύώϊϋΐΰἀ-ῷ]+(?:[-’'][Α-Ωα-ωάέήίόύώἀ-ῷ]+)?"
CONNECT=r"(?:της|τῆς|του|τοῦ|των|τῶν|και|καὶ|καί|εν|ἐν)"
TAIL=rf"{WORD}(?:\s+(?:{CONNECT}\s+)?{WORD}){{0,4}}"
PREFIX=r"(?:[Ττ]ράπεζ(?:α|ης|αν|αι|ῶν)|[Ττ]ράπεζ[αά]ς|[Εε]ταιρ(?:εία|είας|είαν|εῖα|εῖας)|[Εε]ταιρεία|[Σσ]ύλλογ(?:ος|ου|ον)|[Σσ]υλλόγου|[Σσ]ύνδεσμ(?:ος|ου|ον)|[Σσ]υνδέσμου|[Εε]πιμελητήρι(?:ον|ο|ου)|[Οο]ργανισμ(?:ός|ού|όν|ό)|[Ιι]δρυμ(?:α|ατος)|[Ίί]δρυμ(?:α|ατος))"
ORG=re.compile(rf"(?<!\w){PREFIX}\s+(?:{CONNECT}\s+)?{TAIL}")
BANK=re.compile(rf"(?<!\w)(?:[ΕἘ]θνικ(?:ή|ὴ|ῆς|ής|ην|ήν)|[ΕἘ]μπορικ(?:ή|ὴ|ῆς|ής|ην|ήν)|[ΙἸ]ονικ(?:ή|ὴ|ῆς|ής|ην|ήν)|[ΑἈ]γροτικ(?:ή|ὴ|ῆς|ής|ην|ήν))\s+[Ττ]ραπέζ(?:α|ης|αν)|(?<!\w)[ΕἘ]θνικ(?:ή|ὴ|ῆς|ής)\s+[Ττ]ράπεζ(?:α|ας)")
PERSON=re.compile(rf"(?<!\w)(?:κ\.|κκ\.|κύριος|κύριος|κυρίου|κύριου)\s+((?:[Α-ΩΆΈΉΊΌΎΏ]\.\s*){{0,3}}{WORD}(?:\s+{WORD}){{0,1}})")
STOP={"ΕΛΛΑΔΑ","ΕΛΛΑΔΟΣ","ΑΘΗΝΩΝ","ΑΘΗΝΑΙ","ΠΕΙΡΑΙΩΣ","ΚΥΡΙΟΣ","ΠΡΟΕΔΡΟΣ","ΥΠΟΥΡΓΟΣ","ΒΟΥΛΗ","ΚΥΒΕΡΝΗΣΙΣ","ΚΥΒΕΡΝΗΣΗ","ΔΗΜΟΣΙΟΝ"}
def classify(s):
    k=norm(s)
    if "ΤΡΑΠΕΖ" in k: return "bank"
    if "ΕΤΑΙΡ" in k: return "company_or_society"
    if "ΣΥΛΛΟΓ" in k or "ΣΥΝΔΕΣΜ" in k: return "association"
    return "organization"
def candidates(line):
    found=[]
    for rule,pat in (("named_bank",BANK),("org_prefix",ORG),("person_title",PERSON)):
        for m in pat.finditer(line):
            start,end=m.span(1 if rule=="person_title" else 0)
            name=line[start:end]
            key=norm(name)
            if rule=="person_title" and (key in STOP or any(w in STOP for w in key.split())): continue
            kind="person_mention" if rule=="person_title" else "organization_mention"
            found.append((start,end,name,kind,rule))
    # Prefer bank-specific span over overlaps, without merging separate mentions.
    kept=[]
    for x in sorted(found,key=lambda v:(v[4]!="named_bank",v[0],-(v[1]-v[0]))):
        if any(x[3]==y[3] and x[0]<y[1] and y[0]<x[1] for y in kept): continue
        kept.append(x)
    return sorted(kept)
def extract(row):
    url=row["url"]; year=int(row["year"])
    if not URL.fullmatch(url) or not 1862<=year<=1967: raise ValueError("unexpected source")
    labels=row["row_labels"]; lines=row["rows"]
    if len(labels)!=len(lines): raise ValueError("anchor mismatch")
    withdrawn=set(row.get("withdrawn_rows") or [])
    for label,line in zip(labels,lines):
        if label in withdrawn: continue
        for start,end,name,kind,rule in candidates(line):
            assert line[start:end]==name
            source=url+"/"+str(label)
            ident=hashlib.sha256(json.dumps([source,start,end,kind,name],ensure_ascii=False).encode()).hexdigest()
            yield dict(id=ident,kind=kind,name=name,search_key=norm(name),category=classify(name) if kind=="organization_mention" else "person",rule=rule,status="unresolved_rule_candidate",source=source,year=year,start=start,end=end,source_line_sha256=hashlib.sha256(line.encode()).hexdigest(),license="CC-BY-4.0",citation=CITATION,dataset_version="v1.2")
def process(file,out):
    import pyarrow.parquet as pq
    out.mkdir(parents=True,exist_ok=True)
    ids=set(); keys=collections.defaultdict(set); counts=collections.Counter(); sittings=0
    target=out/"mentions.jsonl.gz"; tmp=out/"mentions.part"
    with tmp.open("wb") as stream:
        with gzip.GzipFile(filename="",fileobj=stream,mode="wb",mtime=0) as f:
            for batch in pq.ParquetFile(file).iter_batches(batch_size=8,columns=["url","year","rows","row_labels","withdrawn_rows"]):
                for row in batch.to_pylist():
                    sittings+=1
                    for r in extract(row):
                        if r["id"] in ids: continue
                        ids.add(r["id"]); counts[r["category"]]+=1
                        keys[r["category"]].add(r["search_key"])
                        f.write((json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n").encode())
    tmp.replace(target)
    with file.open("rb") as f: source_hash=hashlib.file_digest(f,"sha256").hexdigest()
    with target.open("rb") as f: output_hash=hashlib.file_digest(f,"sha256").hexdigest()
    report=dict(counts=dict(counts),distinct_keys={k:len(v) for k,v in keys.items()},mentions=len(ids),sittings=sittings,source_file=file.name,source_sha256=source_hash,output_sha256=output_hash,output_bytes=target.stat().st_size,method="conservative_rules_v1",status="candidate_only",citation=CITATION)
    assert sum(counts.values())==len(ids)
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False))
def self_test():
    assert any(x[3]=="organization_mention" for x in candidates("Ἡ Εθνική Τράπεζα κατέβαλε."))
    assert any(x[3]=="person_mention" for x in candidates("Ὁ κ. Τρικούπης ἀνέφερε."))
    assert not candidates("Ὁ κ. Πρόεδρος.")
    r={"url":"https://eleni.ekke.gr/1862.12.19","year":1862,"rows":["Ἡ Τράπεζα της Ελλάδος.","Ὁ κ. Τρικούπης."],"row_labels":["1","2"],"withdrawn_rows":["2"]}
    m=list(extract(r)); assert len(m)==1 and m[0]["source"].endswith("/1")
    assert r["rows"][0][m[0]["start"]:m[0]["end"]]==m[0]["name"]
    print("PASS rule fixtures")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--decade",type=int)
    p.add_argument("--cache",type=pathlib.Path)
    p.add_argument("--out",type=pathlib.Path)
    a=p.parse_args()
    if a.self_test: self_test()
    else:
        if a.decade is None or not a.cache or not a.out: p.error("missing inputs")
        process(download(a.decade,a.cache),a.out)
