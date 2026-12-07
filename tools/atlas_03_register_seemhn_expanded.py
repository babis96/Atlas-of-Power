#!/usr/bin/env python3
"""Split validated historical records for mobile search and pin immutable commits."""
import argparse,json,pathlib,re,subprocess
from collections import defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding="utf-8"))
def write(p,d,compact=False):
    (ROOT/p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,**({"separators":(",",":")} if compact else {"indent":2}))+"\n",encoding="utf-8")
def git(*a):return subprocess.check_output(["git",*a],cwd=ROOT,text=True).strip()
def split(path):
    d=json.loads(path.read_text());groups=defaultdict(list)
    for s in d["series"]:
        g=s["frequency"] if s["frequency"]!="monthly" else "monthly_"+s["indicator"][2]
        groups[g].append(s)
    assert len(groups)==7
    manifest=[]
    for g,ss in sorted(groups.items()):
        cid="seemhn_"+g;p="docs/atlas-03/"+cid+".json"
        assert not (ROOT/p).exists()
        rows=sum(len(s["observations"]) for s in ss)
        write(p,{**{k:v for k,v in d.items() if k not in ("series","counts")},"series":ss,"counts":{"rows":rows,"series":len(ss),"non_null":sum(x["value"] is not None for s in ss for x in s["observations"])}},True)
        manifest.append({"id":cid,"path":p,"rows":rows})
    write("docs/atlas-03/seemhn-expanded-manifest.json",{"schema":1,"counts":d["counts"],"collections":manifest,"index_codes":d["index_codes"],"excluded_existing":d["excluded_existing"]})
def register(ref):
    assert re.fullmatch(r"[a-f0-9]{40}",ref) and git("rev-parse","HEAD")==ref
    m=read("docs/atlas-03/seemhn-expanded-manifest.json")
    cp="docs/atlas-02/collections.json";sp="docs/atlas-02/sources.json";ip="docs/atlas-02/research-intake.json"
    c=read(cp);s=read(sp);i=read(ip);oldids={x["id"] for x in c["collections"]}
    labels={"annual":"ετήσιες σειρές","date_of_change":"μεταβολές επιτοκίων","monthly_1":"μηνιαία νομισματικά μεγέθη","monthly_2":"μηνιαία επιτόκια και ομόλογα","monthly_3":"μηνιαίες συναλλαγματικές ισοτιμίες","monthly_5":"μηνιαίες τιμές και παραγωγή","monthly_7":"μηνιαία μεγέθη πολέμου και ανασυγκρότησης"}
    ids=set()
    for x in m["collections"]:
        cid=x["id"];p=x["path"];d=read(p);blob=git("rev-parse",ref+":"+p)
        assert cid not in oldids and git("hash-object",p)==blob
        assert x["rows"]==d["counts"]["rows"]
        c["collections"].append({"id":cid,"label":"SEEMHN — "+labels[cid.removeprefix("seemhn_")],"path":p.removeprefix("docs/"),"adapter":"external_economics","domain":"economic","commit":ref,"blob":blob,"rights":"Non-commercial educational and scientific reproduction with acknowledgement","count":x["rows"],"unit":"observations","origin_path":p})
        for v in d["series"]:
            code=v["indicator"];assert code not in ids;ids.add(code)
            s["entries"].append({"id":cid+":"+code,"collection":cid,"url":v["source"],"rights":v["rights"],"kind":"official_historical_workbook_series","terms":v["terms"],"source_sheet":v["source_sheet"],"index_row":v["index_row"]})
        s["counts"][cid]=len(d["series"])
    assert len(ids)==123 and not ids.intersection(m["excluded_existing"])
    for x in i["entries"]:
        if x["id"] in {"seemhn-nbs","seemhn-albania"}:
            x["status"]="integrated";x["retrieval"]="All 141 coded workbook columns integrated across original and expanded collections; 315 sequence-inferred wartime date labels explicitly flagged"
            x.setdefault("evidence",{}).update({"expanded_rows":18289,"expanded_series":123,"expanded_data_commit":ref,"total_coded_series":141,"total_observations":20362})
    write(cp,c);write(sp,s);write(ip,i)
    print(json.dumps({"rows":sum(x["count"] for x in c["collections"]),"collections":len(c["collections"]),"source_references":len(s["entries"])}))
if __name__=="__main__":
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--split",type=pathlib.Path);g.add_argument("--register");a=p.parse_args()
    if a.split:split(a.split)
    else:register(a.register)
