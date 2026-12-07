#!/usr/bin/env python3
"""Conservative EIE retrieval queue. No automatic historical certification."""
import argparse, hashlib, json, re, time
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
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
class PageBlocks(HTMLParser):
    """Fallback for themes that put the biography outside an article tag."""
    BLOCKS={"h1","h2","h3","h4","p","div","section","li","br","main","article"}
    SKIP={"script","style","nav","footer","aside"}
    def __init__(self):
        super().__init__()
        self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in self.SKIP: self.skip+=1
        if not self.skip and tag in self.BLOCKS: self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in self.SKIP: self.skip=max(0,self.skip-1)
        if not self.skip and tag in self.BLOCKS: self.parts.append("\n")
    def handle_data(self,data):
        if not self.skip: self.parts.append(data)
class HeadingBounded(HTMLParser):
    """Match the actual heading; do not rely on an outer article/main wrapper."""
    def __init__(self,title):
        super().__init__()
        self.title=norm(" ".join(title.split()))
        self.heading=None; self.heading_parts=[]; self.matches=0
        self.active=False; self.parts=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):
            self.skip+=1
        if tag in ("h1","h2") and not self.skip:
            self.heading=tag; self.heading_parts=[]
        if self.active and not self.skip and tag in PageBlocks.BLOCKS:
            self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in ("script","style"):
            self.skip=max(0,self.skip-1)
        if tag==self.heading:
            heading=norm(" ".join("".join(self.heading_parts).split()))
            if heading==self.title:
                self.matches+=1
                self.active=True; self.parts=[]; self.skip=0
            self.heading=None
        if self.active and not self.skip and tag in PageBlocks.BLOCKS:
            self.parts.append("\n")
    def handle_data(self,data):
        if self.skip: return
        if self.heading: self.heading_parts.append(data)
        if self.active: self.parts.append(data)
def biography_body(html,title):
    p=HeadingBounded(title); p.feed(html)
    if p.matches!=1: raise ValueError("unique biography heading not established")
    lines=[" ".join(x.split()) for x in "".join(p.parts).splitlines() if x.strip()]
    end=next((j for j,x in enumerate(lines) if norm(x).startswith("βιβλιογραφια")),None)
    # This particular reviewed entry lacks a bibliography. The public page
    # ends at the exact English author heading (verified 2026-12-07).
    # Never accept this fallback for other catalogue identities.
    if end is None and norm(title) == norm("Πρωϊμάκης Εμμανουήλ"):
        author_ends=[j for j,x in enumerate(lines) if norm(x)=="about author"]
        if len(author_ends)==1 and 2 <= author_ends[0] <= 150:
            end=author_ends[0]
    if end is None or end>150:
        raise ValueError("biography bibliography boundary not established")
    body="\n".join([title]+lines[:end])
    if len(body)<150 or not re.search(r"\b(?:18|19|20)\d{2}\b",body):
        raise ValueError("biography body not established")
    visible=norm(body)
    if any(x in visible for x in ("access denied","verify you are human","captcha","just a moment","forbidden")):
        raise ValueError("visible access restriction; stop")
    return body
def extract(html,title):
    p=Article(); p.feed(html)
    body="".join(p.parts)
    if not all(w in norm(body) for w in norm(title).split()) or len(body)<150:
        body=biography_body(html,title)
    body=re.split(r"(?im)^\s*Βιβλιογραφία\b",body,maxsplit=1)[0]
    candidates=[]
    for position, line in enumerate(re.split(r"\n+|[.!;](?=\s|$)",body), 1):
        line=" ".join(line.split())
        if re.search(r"εκλεγ|βουλευ|υπουργ|διοικητ|προεδρ|ιδρυ|βιομηχαν",norm(line)):
            years=sorted(set(re.findall(r"\b(?:18|19|20)\d{2}\b",line)))
            if years:
                kinds = []
                low=norm(line)
                for pattern, kind in [("βουλευ|εκλεγ", "parliamentary"),("υπουργ", "government"),("διοικητ|προεδρ", "administration"),("ιδρυ|βιομηχαν", "economic")]:
                    if re.search(pattern,low): kinds.append(kind)
                candidates.append({"years":years,"category":"public_role_candidate","role_categories":kinds,"sentence_index":position,"date_tokens":re.findall(r"\b\d{1,2}[./-]\d{1,2}[./-](?:18|19|20)\d{2}\b",line),"negative_outcome_possible":bool(re.search(r"χωρις να εκλεγ|δεν εκλεγ|δεν εξελεγ|ανεπιτυχ",low)),"evidence_sha256":hashlib.sha256(line.encode()).hexdigest(),"status":"needs_review"})
    return candidates
def save(path,data):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(path)
class SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme != "https" or urlsplit(newurl).hostname != HOST:
            raise ValueError("redirect outside allowed source")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def fetch(url):
    if urlsplit(url).hostname!=HOST or urlsplit(url).scheme!="https": raise ValueError("unexpected URL")
    with build_opener(SameHostRedirect()).open(Request(url,headers={"User-Agent":AGENT}),timeout=25) as r:
        if urlsplit(r.geturl()).hostname!=HOST: raise ValueError("redirect outside source")
        raw=r.read(2000001)
        if len(raw)>2000000: raise ValueError("response too large")
        return raw.decode(r.headers.get_content_charset() or "utf-8",errors="strict")
def recovery_targets(manifest, entries, recovered_records=None):
    """Use only previously failed, manually verified recovery targets."""
    lookup = {e["url"]: e for e in entries}
    targets = {}
    recovered_records = recovered_records or {}
    rows = [(e, e.get("verified_alternative_url")) for e in manifest["entries"]
            if e.get("original_status") == "http_error"
            and e.get("original_http_code") == 404
            and e.get("verification") == "manual_web_read_full_biography"]
    rows += [(e, e.get("manual_recheck_url"))
             for e in manifest["remaining_content_errors"]
             if e.get("original_status") == "error"
             and e.get("manual_recheck_status") == "biographical_body_available"]
    for row, actual in rows:
        original = row["catalogue_url"]
        entry = lookup.get(original)
        if not entry or entry["title"] != row["title"]:
            raise ValueError("recovery catalogue identity mismatch")
        if entry["review_status"] != "not_reviewed":
            prior = recovered_records.get(original, {})
            if not (entry["review_status"] == "retrieved_unreviewed"
                    and prior.get("status") == "retrieved_unreviewed"
                    and prior.get("url") == original and prior.get("title") == row["title"]
                    and prior.get("retrieval_url") == actual
                    and re.fullmatch("[a-f0-9]{64}", prior.get("sha256", ""))
                    and entry.get("recovery_receipt", {}).get("sha256") == prior.get("sha256")):
                continue
        if original in targets or not actual:
            raise ValueError("invalid or duplicate recovery URL")
        for url in (original, actual):
            parsed = urlsplit(url)
            if (parsed.scheme != "https" or parsed.netloc != HOST
                    or parsed.query or parsed.fragment or parsed.path in ("", "/")):
                raise ValueError("recovery URL outside allowed source")
        targets[original] = actual
    if len(targets) > 4:
        raise ValueError("recovery scope exceeds four targets")
    return targets

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--catalogue",default="docs/eie-catalogue.json")
    ap.add_argument("--checkpoint",default="eie-bulk200-checkpoint.json")
    ap.add_argument("--limit",type=int,default=200,choices=range(1,201))
    ap.add_argument("--plan",action="store_true")
    ap.add_argument("--terms-reviewed",action="store_true")
    ap.add_argument("--recovery-manifest", help="Target only the four verified exception URLs; use a separate recovery checkpoint")
    args=ap.parse_args()
    entries=json.loads(Path(args.catalogue).read_text(encoding="utf-8"))["entries"]
    path=Path(args.checkpoint)
    state=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"records":{},"batch":[]}
    records=state["records"]
    targets={}
    if args.recovery_manifest:
        if not path.name.startswith("eie-recovery-") or path.suffix != ".json":
            ap.error("recovery requires a dedicated eie-recovery-*.json checkpoint")
        manifest=json.loads(Path(args.recovery_manifest).read_text(encoding="utf-8"))
        targets=recovery_targets(manifest,entries,records)
        if set(records)-set(targets) or (state["batch"] and set(state["batch"])!=set(targets)):
            ap.error("recovery checkpoint does not match the exception manifest")
        if len(targets)>args.limit:
            ap.error("limit too small for recovery targets")
        batch=state["batch"] or list(targets)
    else:
        if path.name.startswith("eie-recovery-"):
            ap.error("dedicated recovery checkpoint requires recovery manifest")
        batch=state["batch"] or [e["url"] for e in entries if e["review_status"]=="not_reviewed" and e["url"] not in records][:args.limit]
    lookup={e["url"]:e for e in entries}
    assert len(batch)==len(set(batch)) and len(batch)<=200
    if args.plan:
        print(json.dumps({"selected":len(batch),"first":lookup[batch[0]]["title"] if batch else None,"last":lookup[batch[-1]]["title"] if batch else None},ensure_ascii=False)); return
    if not args.terms_reviewed: ap.error("confirm source terms before live retrieval")
    state["batch"]=batch; save(path,state)
    try:
        robots_text=fetch("https://"+HOST+"/robots.txt")
        if "<html" in robots_text.lower() or "<!doctype" in robots_text.lower():
            raise ValueError("invalid robots response")
        robots=RobotFileParser(); robots.parse(robots_text.splitlines())
    except Exception as exc:
        state["blocker"]={"stage":"robots","detail":str(exc)}
        save(path,state)
        print(json.dumps({"selected":len(batch),"retrieved":0,"certified":0,"blocker":state["blocker"]}))
        return 2
    state.pop("blocker",None)
    rate=robots.request_rate(AGENT) or robots.request_rate("*")
    delay=max(2,robots.crawl_delay(AGENT) or robots.crawl_delay("*") or 0,rate.seconds/rate.requests if rate and rate.requests else 0)
    if delay>60:
        state["blocker"]={"stage":"crawl_delay","seconds":delay}; save(path,state); return 2
    time.sleep(delay)
    failures=0
    for url in batch:
        if records.get(url,{}).get("status")=="retrieved_unreviewed": continue
        actual_url=targets.get(url,url)
        if not robots.can_fetch(AGENT,actual_url):
            state["blocker"]={"stage":"robots_denied","url":actual_url}; save(path,state); break
        try:
            html=fetch(actual_url); candidates=extract(html,lookup[url]["title"])
            records[url]={"title":lookup[url]["title"],"url":url,"status":"retrieved_unreviewed","sha256":hashlib.sha256(html.encode()).hexdigest(),"candidates":candidates}
            if args.recovery_manifest:
                records[url]["retrieval_url"]=actual_url
            failures=0
        except HTTPError as exc:
            records[url]={"status":"http_error","code":exc.code}; save(path,state)
            if exc.code in (401,403,429,503):
                state["blocker"]={"stage":"http","code":exc.code,"url":url}; save(path,state); break
            failures+=1
        except Exception as exc:
            records[url]={"status":"error","detail":str(exc)}
            failures+=1
        save(path,state)
        if records[url].get("detail","").startswith("visible access restriction"):
            state["blocker"]={"stage":"visible_access_restriction","url":url}; save(path,state); break
        if failures>=3:
            state["blocker"]={"stage":"consecutive_errors","count":failures}; save(path,state); break
        time.sleep(delay)
    done=sum(records.get(u,{}).get("status")=="retrieved_unreviewed" for u in batch)
    print(json.dumps({"selected":len(batch),"retrieved":done,"failed":sum(records.get(u,{}).get("status") in ("error","http_error") for u in batch),"candidates":sum(len(records.get(u,{}).get("candidates",[])) for u in batch),"certified":0,"blocker":state.get("blocker")}))
    if done!=len(batch): return 2
    # Keep batch until the synchronizer records its audit trail.
if __name__=="__main__": raise SystemExit(main())
