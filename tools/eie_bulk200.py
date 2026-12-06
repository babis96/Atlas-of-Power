#!/usr/bin/env python3
"""Conservative EIE retrieval queue. No automatic historical certification."""
import argparse, hashlib, json, re, time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from urllib.error import HTTPError
from html.parser import HTMLParser
import unicodedata

HOST = "greek-parliament-members.anavathmis.eu"
AGENT = "AtlasOfPowerResearch/1.0"
def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.casefold()) if not unicodedata.combining(c))
class Article(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth=0; self.parts=[]; self.skip=0
    def handle_starttag(self, tag, attrs):
        if tag=="article": self.depth+=1
        if tag in ("script","style","nav","footer"): self.skip+=1
        if self.depth and tag in ("p","li","h1","h2","br"): self.parts.append("\n")
    def handle_endtag(self, tag):
        if tag=="article": self.depth=max(0,self.depth-1)
        if tag in ("script","style","nav","footer"): self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if self.depth and not self.skip: self.parts.append(data)
def extract(html,title):
    p=Article(); p.feed(html)
    body="".join(p.parts)
    if not all(w in norm(body) for w in norm(title).split()) or len(body)<150:
        raise ValueError("article identity/content not established")
    candidates=[]
    for line in re.split(r"[\n.!;]+",body):
        line=" ".join(line.split())
        if re.search(r"εκλεγ|εκλέγ|βουλευ|υπουργ|διοικητ|πρόεδρ|ιδρυ|ίδρυ|βιομηχαν",line,re.I):
            years=sorted(set(re.findall(r"\b(?:18|19|20)\d{2}\b",line)))
            if years:
                candidates.append({"years":years,"category":"public_role_candidate","evidence_sha256":hashlib.sha256(line.encode()).hexdigest(),"status":"needs_review"})
    return candidates
def save(path,data):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(path)
def fetch(url):
    if urlsplit(url).hostname!=HOST or urlsplit(url).scheme!="https": raise ValueError("unexpected URL")
    with urlopen(Request(url,headers={"User-Agent":AGENT}),timeout=25) as r:
        if urlsplit(r.geturl()).hostname!=HOST: raise ValueError("redirect outside source")
        raw=r.read(2000001)
        if len(raw)>2000000: raise ValueError("response too large")
        return raw.decode(r.headers.get_content_charset() or "utf-8",errors="strict")
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--catalogue",default="docs/eie-catalogue.json")
    ap.add_argument("--checkpoint",default="eie-bulk200-checkpoint.json")
    ap.add_argument("--limit",type=int,default=200,choices=range(1,201))
    ap.add_argument("--plan",action="store_true")
    ap.add_argument("--terms-reviewed",action="store_true")
    args=ap.parse_args()
    entries=json.loads(Path(args.catalogue).read_text(encoding="utf-8"))["entries"]
    path=Path(args.checkpoint)
    state=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"records":{},"batch":[]}
    records=state["records"]
    batch=state["batch"] or [e["url"] for e in entries if e["review_status"]=="not_reviewed" and e["url"] not in records][:args.limit]
    lookup={e["url"]:e for e in entries}
    assert len(batch)==len(set(batch)) and len(batch)<=200
    if args.plan:
        print(json.dumps({"selected":len(batch),"first":lookup[batch[0]]["title"] if batch else None,"last":lookup[batch[-1]]["title"] if batch else None},ensure_ascii=False)); return
    if not args.terms_reviewed: ap.error("confirm source terms before live retrieval")
    robots=RobotFileParser(); robots.parse(fetch("https://"+HOST+"/robots.txt").splitlines())
    state["batch"]=batch; save(path,state)
    for url in batch:
        if records.get(url,{}).get("status")=="retrieved_unreviewed": continue
        if not robots.can_fetch(AGENT,url): print("robots denied; stopping"); break
        try:
            html=fetch(url); candidates=extract(html,lookup[url]["title"])
            records[url]={"title":lookup[url]["title"],"status":"retrieved_unreviewed","sha256":hashlib.sha256(html.encode()).hexdigest(),"candidates":candidates}
        except HTTPError as exc:
            records[url]={"status":"http_error","code":exc.code}; save(path,state)
            if exc.code in (401,403,429,503): break
        except Exception as exc:
            records[url]={"status":"error","detail":str(exc)}
        save(path,state); time.sleep(max(2,robots.crawl_delay(AGENT) or 0))
    done=sum(records.get(u,{}).get("status")=="retrieved_unreviewed" for u in batch)
    print(json.dumps({"selected":len(batch),"retrieved":done,"certified":0}))
    if done==len(batch): state["batch"]=[]; save(path,state)
if __name__=="__main__": main()
