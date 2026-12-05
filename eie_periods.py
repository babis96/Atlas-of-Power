"""Collect source-local parliamentary period memberships, never election dates."""
import argparse, json, time, urllib.error, urllib.robotparser
from pathlib import Path
from urllib.parse import quote
from eie_catalogue import ROOT, AGENT, TERMS, get, parse_index
YEARS=(1946,1950,1951,1952,1956)
def period_url(year):
    return ROOT+quote("βουλευτικεσ-περιοδοι")+f"/{year}-2/"+quote(f"βουλευτές-{year}")+"/"
def match(html, catalogue, year):
    known={e["url"]:e for e in catalogue["entries"]}
    rows=parse_index(html)
    matched=[{"url":e["url"],"title":known[e["url"]]["title"],"period":year,"source":period_url(year),"status":"period_listing","entry_method":"unknown"} for e in rows if e["url"] in known]
    if not 100<=len(matched)<=500:
        raise ValueError(f"unexpected linked coverage {year}: {len(matched)}")
    return {"period":year,"matched":matched,"unmatched_linked_headings":[e for e in rows if e["url"] not in known]}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    catalogue=json.loads(Path("docs/eie-catalogue.json").read_text())
    robots=urllib.robotparser.RobotFileParser()
    try: robots.parse(get(ROOT+"robots.txt").decode().splitlines())
    except urllib.error.HTTPError as e:
        if e.code!=404: raise
        robots.parse([])
    if not robots.can_fetch(AGENT,TERMS): raise ValueError("terms blocked")
    delay=max(5,robots.crawl_delay(AGENT) or 0)
    time.sleep(delay)
    if "Μη εμπορική χρήση" not in get(TERMS).decode(): raise ValueError("terms review required")
    result={"schema":1,"attribution":catalogue["attribution"],"terms":TERMS,"scope":"Diagnostic counts only; no membership inference from headings; publication is not certification of historical claims","periods":[]}
    for year in YEARS:
        url=period_url(year)
        if not robots.can_fetch(AGENT,url): raise ValueError("period blocked")
        time.sleep(delay)
        html=get(url).decode()
        rows=parse_index(html)
        known={e["url"] for e in catalogue["entries"]}
        count=sum(e["url"] in known for e in rows)
        print(json.dumps({"period":year,"linked_count":count,"status":"diagnostic_only"}),flush=True)
        # A period page may include the whole catalogue. Heading presence is not membership evidence.
        result["periods"].append({"period":year,"linked_count":count,"status":"unverified_page_scope","matched":[]})
    args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print({p["period"]:len(p["matched"]) for p in result["periods"]})
if __name__=="__main__": main()
