"""Read-only diagnostic of one failed biography; no access circumvention."""
import hashlib, json, re, time
from pathlib import Path
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser
from eie_bulk200 import HOST, AGENT, fetch, norm, PageBlocks, extract
class Structure(HTMLParser):
    def __init__(self):
        super().__init__(); self.counts={}; self.current=None; self.headings=[]; self.text=[]
    def handle_starttag(self,tag,attrs):
        self.counts[tag]=self.counts.get(tag,0)+1
        if tag in ("title","h1","h2"): self.current=tag; self.text=[]
    def handle_data(self,data):
        if self.current: self.text.append(data)
    def handle_endtag(self,tag):
        if tag==self.current:
            self.headings.append([tag," ".join("".join(self.text).split())[:120]])
            self.current=None
def main():
    cat=json.loads(Path("docs/eie-catalogue.json").read_text())["entries"]
    state=json.loads(Path("docs/eie-bulk200-checkpoint.json").read_text())
    url=next(u for u in state["batch"] if state["records"].get(u,{}).get("status")=="error")
    title=next(e["title"] for e in cat if e["url"]==url)
    robots_text=fetch("https://"+HOST+"/robots.txt")
    if "<html" in robots_text.lower() or "<!doctype" in robots_text.lower(): raise SystemExit("Invalid robots response")
    r=RobotFileParser(); r.parse(robots_text.splitlines())
    if not r.can_fetch(AGENT,url): raise SystemExit("robots denied; no page request")
    rate=r.request_rate(AGENT) or r.request_rate("*")
    delay=max(2,r.crawl_delay(AGENT) or r.crawl_delay("*") or 0, rate.seconds/rate.requests if rate and rate.requests else 0)
    if delay>60: raise SystemExit("crawl delay exceeds diagnostic bound")
    time.sleep(delay)
    html=fetch(url); p=Structure(); p.feed(html); q=PageBlocks(); q.feed(html)
    lines=[" ".join(x.split()) for x in "".join(q.parts).splitlines() if x.strip()]
    low=norm(html)
    print(json.dumps({"url":url,"expected_title":title,"characters":len(html),"sha256":hashlib.sha256(html.encode()).hexdigest(),"tag_counts":{k:p.counts.get(k,0) for k in ("article","main","h1","h2","p","div")},"headings":p.headings[:8],"exact_title_lines":sum(norm(x)==norm(title) for x in lines),"bibliography_lines":sum(norm(x).startswith("βιβλιογραφια") for x in lines),"expected_tokens_in_html":[w in low for w in norm(title).split()],"possible_access_challenge":any(x in low for x in ("access denied","captcha","verify you are human","just a moment","cloudflare challenge","forbidden"))},ensure_ascii=False))
    candidates=extract(html,title)
    print(json.dumps({"diagnostic_extraction":"PASS","candidates":len(candidates),"certified":0}))
    if not candidates: raise SystemExit("No role candidates in diagnostic biography")
if __name__=="__main__": main()
