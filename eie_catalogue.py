"""Metadata-only EIE catalogue census. No biography text is published."""
import argparse
import datetime
import hashlib
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

ROOT="https://greek-parliament-members.anavathmis.eu/"
INDEX=ROOT+urllib.parse.quote("βουλευτές")+"/"
AGENT="AtlasOfPowerHistoricalResearch/1.0"
TERMS=ROOT+"terms/"
EXPECTED=858

def normalize_url(value):
    p=urllib.parse.urlsplit(urllib.parse.urljoin(ROOT,value))
    if p.scheme!="https" or p.netloc!=urllib.parse.urlsplit(ROOT).netloc:
        return None
    return ROOT+urllib.parse.quote(unicodedata.normalize("NFC",urllib.parse.unquote(p.path)).strip("/"))+"/"

class Headings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading=False
        self.href=None
        self.parts=[]
        self.entries=[]
    def handle_starttag(self,tag,attrs):
        if tag=="h3":
            self.heading=True
            self.href=None
            self.parts=[]
        if self.heading and tag=="a":
            self.href=dict(attrs).get("href")
    def handle_data(self,data):
        if self.heading:
            self.parts.append(data)
    def handle_endtag(self,tag):
        if tag=="h3" and self.heading:
            title=" ".join("".join(self.parts).split())
            url=normalize_url(self.href) if self.href else None
            if url and title:
                self.entries.append({"title":title,"url":url})
            self.heading=False

def parse_index(html):
    parser=Headings()
    parser.feed(html)
    result={}
    for entry in parser.entries:
        slug=urllib.parse.unquote(urllib.parse.urlsplit(entry["url"]).path).strip("/")
        if "/" in slug or not re.search(r"[Α-ωΆ-ώ]",slug):
            continue
        if entry["url"] in result and result[entry["url"]]!=entry:
            raise ValueError("conflicting duplicate heading")
        result[entry["url"]]=entry
    return list(result.values())

def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":AGENT})
    with urllib.request.urlopen(req,timeout=40) as r:
        if not r.geturl().startswith(ROOT):
            raise ValueError("unexpected redirect")
        return r.read(12_000_001)

# Verified alternate URLs of the same two biographical entries, not person-name matching.
ALIASES={"Χούτας Στυλιανός":"houtas_eie","Ριζιώτης Ιάσων":"eie_bio_riziotis"}

def reconcile(entries, existing, sources, previous):
    old={e["url"]:e for e in previous}
    for entry in entries:
        key=existing.get(entry["url"])
        alias=ALIASES.get(entry["title"])
        if not key and alias in sources:
            key=alias
            entry["verified_source_alias"]=sources[key]["url"]
        entry["graph_source_key"]=key
        prior=old.get(entry["url"],{})
        entry["review_status"]="previously_cited" if key else "not_reviewed"
        if key and prior.get("graph_source_key")==key and prior.get("review_status")=="reviewed_public_facts":
            entry["review_status"]="reviewed_public_facts"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--graph",type=Path,default=Path("docs/military-political-1941-1974.json"))
    args=p.parse_args()
    robots=urllib.robotparser.RobotFileParser()
    try:
        robots.parse(get(ROOT+"robots.txt").decode("utf-8").splitlines())
    except urllib.error.HTTPError as e:
        if e.code!=404:
            raise
        robots.parse([])
    if not robots.can_fetch(AGENT,INDEX) or not robots.can_fetch(AGENT,TERMS):
        raise SystemExit("robots excludes collection")
    terms=get(TERMS).decode("utf-8")
    if "Μη εμπορική χρήση" not in terms:
        raise SystemExit("terms require renewed review")
    time.sleep(2)
    raw=get(INDEX)
    if len(raw)>12_000_000:
        raise ValueError("oversized index")
    entries=parse_index(raw.decode("utf-8"))
    if len(entries)!=EXPECTED:
        raise ValueError(f"catalogue count {len(entries)} != expected {EXPECTED}; no publication")
    d=json.loads(args.graph.read_text())
    existing={normalize_url(v["url"]):k for k,v in d["sources"].items() if v["url"].startswith(ROOT)}
    previous_path=Path("docs/eie-catalogue.json")
    previous=json.loads(previous_path.read_text()) if previous_path.exists() else {"entries":[]}
    reconcile(entries, existing, d["sources"], previous["entries"])
    data={"schema":1,"retrieved":datetime.datetime.now(datetime.timezone.utc).isoformat(),
          "source":INDEX,"terms":TERMS,"attribution":"Βιογραφικό Λεξικό Ελλήνων Βουλευτών 1946–1956, Αναβαθμίς – Ινστιτούτο Ιστορικών Ερευνών/ΕΙΕ, Αθήνα 2020",
          "reuse":"Noncommercial, attribution, share-alike; metadata only; no biography prose or inferred affiliation",
          "expected":EXPECTED,"count":len(entries),"previously_cited":sum(e["graph_source_key"] is not None for e in entries),
          "index_sha256":hashlib.sha256(raw).hexdigest(),"entries":entries}
    args.out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in data.items() if k!="entries"},ensure_ascii=False))
if __name__=="__main__":
    main()
