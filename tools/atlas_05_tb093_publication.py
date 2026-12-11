#!/usr/bin/env python3
"""TB093: integrate only staged, source-local records after exact base and identity checks."""
import sys, collections
from pathlib import Path
from atlas_05_tb047_publication import read, write, digest, git, A, R
K=Path("docs/atlas-04/elstat_refugees_1923_table_iv_p38_40_kilkis.json")
P=A/"press_amorgos_elia_catalogue_093.json"
E=A/"tb093-kilkis-staged.json"
N=A/"tb093-national-after-review.json"
BASE="385ec84946c4f3cf63cfee621ff67c6b562380b2"
def registries():
    return [read(R/x) for x in ("collections.json","sources.json","research-intake.json")]
def baseline(c,s,i):
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(i["entries"]))==(339,532552,21204,250)
def normalize():
    c,s,i=registries();baseline(c,s,i)
    assert not P.exists() and not N.exists()
    e=read(E);d=read(K)
    assert e["base"]==BASE and git("hash-object",str(K))==e["expected_blob"]
    assert len(d["series"])==321 and len(d["excluded"])==15
    existing={x["indicator"]:x for x in d["series"]}
    staged=e["series"];assert len(staged)==2 and len({x["indicator"] for x in staged})==2
    assert {x["indicator"]:x["observations"][0]["value"] for x in staged}=={"ELSTAT:REF1923:IV:KILK38_40:1:11:3":21,"ELSTAT:REF1923:IV:KILK38_40:2:2:3":71}
    for x in staged:
        k=x["indicator"];a=x["dimensions"];o=x["observations"][0];stem=k.rsplit(":",1)[0]
        assert k not in existing and a["pdf_page"]==38 and a["column"]==3 and o["state"]=="reported_value"
        assert sum(existing[stem+":"+str(j)]["observations"][0]["value"] for j in (1,2))==o["value"]
        assert all(existing[stem+":"+str(j)]["dimensions"]["settlement"]==a["settlement"] for j in (1,2))
        a["total_visual_review"]="second_assistant_visual_read_tb093";o["attributes"]=dict(a)
    matches={(x["dimensions"]["pdf_page"],x["dimensions"]["community_number"],x["dimensions"]["settlement"]) for x in staged}
    removed=[x for x in d["excluded"] if (x["pdf_page"],x["community_number"],x["settlement"]) in matches and x["column"]==3]
    assert len(removed)==2
    d["excluded"]=[x for x in d["excluded"] if x not in removed]
    d["series"]+=staged
    d["counts"].update(rows=323,series=323,excluded_cells=13)
    d["visual_review_tb093"]=dict(source=E.name,source_sha256=digest(E),new_reported_totals=2,new_total_sum=92,remaining_clipped_cells=13)
    d["policy"]="Historical spelling provisional. Sex columns retained. Totals for pages 39–40 and two page 38 cells visually re-read; 13 page 38 totals withheld. No computed totals asserted as observed."
    assert len({x["indicator"] for x in d["series"]})==323
    am=read(A/"tb093-amorgos-elpis-staged.json")
    el=read(A/"tb093-elia-newspapers-staged.json")
    assert am["base"]==el["base"]==BASE
    items=[]
    for x in am["items"]:
        assert x["item_rights"]=="CC0-1.0" and not x["whole_issue_verified"] and not x["fulltext_stored"]
        y=dict(x)
        y.update(title="Η Ελπίς — αρ. "+str(x["issue_number_as_catalogued"]),date_as_catalogued=x["date_in_title"] if x["date_in_title"]==x["date_field_as_catalogued"] else x["date_in_title"]+" / "+x["date_field_as_catalogued"]+" (catalogue conflict)",coverage_place_as_catalogued="Αθήνα",extent_as_catalogued="Advertised PDF; frontpage catalogue object, bytes not acquired")
        items.append(y)
    items+=el["items"]
    keys=[x["dataset"]+"/"+x["provider_identifier"] for x in items]
    assert len(items)==len(set(keys))==11 and len(am["items"])==7 and len(el["items"])==4
    urls={x["url"] for x in s["entries"]};ids={x["id"] for x in s["entries"]}
    for x,key in zip(items,keys):
        assert x["source_url"]=="https://www.searchculture.gr/aggregator/edm/"+key and x["source_url"] not in urls
        assert not any(key in ident for ident in ids)
        assert x["metadata_license"]=="CC0-1.0" and x["whole_issue_verified"] is False and x["fulltext_stored"] is False
    write(K,d)
    write(P,dict(schema=1,kind="legacy_catalogue_attestation",terms=el["terms"],rights="SearchCulture catalogue metadata CC0 1.0; linked objects retain item-specific rights; no content copied",items=items,whole_issue_count=None,ocr=None,scope="Seven Amorgos frontpage metadata objects and four ELIA catalogue objects; no issue completeness or OCR claimed. Dates may be catalogue ranges or conflicting fields."))
    print("TB093_NORMALIZE_PASS",len(staged),len(items))
def register():
    c,s,i=registries();baseline(c,s,i);d,p=read(K),read(P);ref=git("rev-parse","HEAD")
    ids={x["id"] for x in s["entries"]}
    k=K.stem;co=next(x for x in c["collections"] if x["id"]==k)
    assert co["count"]==321
    co.update(count=323,commit=ref,blob=git("rev-parse",ref+":"+str(K)))
    for x in read(E)["series"]:
        ident=k+":"+x["indicator"];assert ident not in ids;ids.add(ident)
        s["entries"].append(dict(id=ident,collection=k,url=x["source"],rights=x["rights"],terms=x["terms"],kind="official_statistical_source"))
    s["counts"][k]=323
    it=next(x for x in i["entries"] if x.get("collection")==k)
    it["scope"]=d["policy"];it["evidence"].update(rows=323,data_commit=ref,visual_review_tb093=d["visual_review_tb093"])
    pk=P.stem;assert not any(x["id"]==pk for x in c["collections"])
    label="ΕΛΙΑ και Αμοργός — ιστορικός Τύπος (καταλογογραφικές μαρτυρίες)"
    c["collections"].append(dict(id=pk,label=label,path=str(P).removeprefix("docs/"),adapter="press_legacy_catalogue",domain="press",commit=ref,blob=git("rev-parse",ref+":"+str(P)),rights=p["rights"],count=len(p["items"]),unit="catalogue objects, not issues",origin_path=str(P)))
    for x in p["items"]:
        key=x["dataset"]+"/"+x["provider_identifier"];ident=pk+":"+key
        assert ident not in ids;ids.add(ident)
        s["entries"].append(dict(id=ident,collection=pk,url=x["source_url"],rights=p["rights"]+"; "+x["item_rights"],terms=p["terms"],kind="catalogue_attestation"))
    s["counts"][pk]=11
    i["entries"].append(dict(id="amorgos-elia-press-tb093",title=label,url=p["items"][0]["source_url"],domain="press",coverage="1852–1861 frontpage catalogue dates; ELIA date ranges 1837–1931 and open ends",scope=p["scope"],status="integrated",rights=p["rights"],collection=pk,provenance=dict(type="public_catalogue_metadata",batch="ATLAS-MASTER-TB-093"),retrieval="Eleven item pages reviewed; exact source keys checked; no PDF bytes acquired",evidence=dict(rows=11,data_commit=ref)))
    assert (len(c["collections"]),sum(x["count"] for x in c["collections"]),len(s["entries"]),len(ids),len(i["entries"]))==(340,532565,21217,21217,251)
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
    print("TB093_REGISTRY_PASS",532565,340,21217,251)
def audit():
    c,s,i=registries()
    cc=[x for x in c["collections"] if x["id"].startswith("elstat_refugees_1923_table_iv_")]
    assert len(cc)==64 and sum(x["count"] for x in cc)==8231
    pref=collections.defaultdict(lambda:[0,0,0]);ids=set();groups=collections.defaultdict(dict)
    for co in cc:
        path=Path(co["origin_path"]);assert git("hash-object",str(path))==co["blob"]
        d=read(path);assert len(d["series"])==co["count"]
        for x in d["series"]:
            a=x["dimensions"];ind=x["indicator"];assert ind not in ids;ids.add(ind)
            k=("Άρρενες","Θήλεις","Σύνολο").index(a["measure"]);v=x["observations"][0]["value"]
            pref[a["prefecture"]][k]+=v;key=(co["id"],ind.rsplit(":",1)[0]);assert k not in groups[key];groups[key][k]=v
    prior=read(A/"tb091-national-after-review.json")
    expected=prior["reference_prefectures"];assert set(pref)==set(expected)
    bad={k:[a-b for a,b in zip(pref[k],expected[k])] for k in expected if pref[k]!=expected[k]}
    sums=[sum(v[j] for v in pref.values()) for j in range(3)]
    missing=[dict(collection=k[0],leaf=k[1],values=v) for k,v in groups.items() if 2 not in v or v.get(0,0)+v.get(1,0)!=v.get(2)]
    assert len(ids)==8231 and sums==[351312,435108,784376] and len(missing)==19
    assert bad=={"Λαρίσης":[-1,1,0],"Θεσσαλονίκης":[0,0,-1975],"Αιτωλίας και Ακαρνανίας":[0,-11,-80]}
    write(N,dict(schema=1,observations=len(ids),unique_indicators=len(ids),collections=64,national=sums,reference=prior["reference"],delta=[-1,-10,-2055],prefectures=dict(pref),reference_prefectures=expected,discrepant_prefectures=bad,unresolved_leaf_cells=missing,arithmetic_only_completion=prior["arithmetic_only_completion"]|{"reason":"19 withheld cells, one remaining sex discrepancy"},status="partial_direct_visual_repair_not_full_national_certification"))
    print("TB093_NATIONAL_PASS",len(ids),sums,"unresolved",len(missing))
if __name__=="__main__":
    {"normalize":normalize,"register":register,"audit":audit}[sys.argv[1]]()
