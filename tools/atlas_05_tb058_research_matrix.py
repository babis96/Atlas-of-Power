#!/usr/bin/env python3
"""Source-linked research matrix: declared ranges are not annual observation coverage."""
import json,re,hashlib,sys
from pathlib import Path
R=Path("docs/atlas-02");A=Path("docs/atlas-05")
def load(p):return json.loads(Path(p).read_bytes())
TRACKS={
"geopolitics":(r"^(un-members|nato-members|ec-accession-gr|eu-gr|truman-doctrine|frus-|esm-gr|eu-gr-assistance|council-gr-programme|ecb-gr-euro|wb-historical-debt|lon-|worldbank-projects|ibrd-loans|imf-article)",["geopolitics"],"Dated loans, terms, interventions and international relations; primary diplomatic and debt archives"),
"state":(r"^(wdi-social-institutions|wdi-social-public-sector|clio-uealpe|clio-hopfwk)",["history","history_nodes","institutions","institution_nodes","ekt","ekt_relations","democracy","eie"],"Office/tenure and legal changes; verify date precision and source-specific role coverage"),
"finance":(r"^(seemhn|nbg-archive|greek-fiscal-state|wdi-credit|bis-|dfih-|oecd-fdi|eurostat-fiscal|ecb-gr-euro|wb-historical-debt|wdi-bulk-financial-sector)",["economy"],"Ownership vs governance and credit; historical bank balance sheets, rights and dated relations"),
"production":(r"^(wdi-manufacturing|wdi-capital|wdi-social-infrastructure|wdi-social-environment|faostat-|federico-tena-trade|elstat-railways|elstat-telecommunications|elstat-mining|elstat-livestock|usbm-|bgs-|oe-w-mineral|gounaris-|malanima-|unsd-energy|railway1825|iiasa-|clio-subsets-totalcattle)",["sealit"],"Pre-1960 industrial, energy and transport geography; original units and concessions"),
"demography":(r"^(elstat-census|elstat-refugees|un-wpp|federico-tena-population|clio-urban-population|clio-total-population)",[],"Historical settlement names/borders, migration, census definitions; complete source inventory"),
"labour":(r"^(ilostat|wdi-social-(labour|education|health|gender)|who-health|unesco-|eurostat-esspros|clio-(height|booktitlespercapita|averageyearsofeducation|life-expectancy))",[],"Historical wages, prices, insurance, health and education; Tixier/Schoenbaum/ILO and ELSTAT 1930"),
"distribution":(r"^(wdi-social-poverty|eurostat-fiscal|greek-fiscal-state|malanima-energy-inequality)",[],"Income concepts and wealth distribution; original WIID/Clio rights and overlap; no individual class inference"),
"press":(r"^(press-|medusa-|elia-naxos)",["press","press_013"],"Verified dates, issue boundaries, OCR and item rights; no equation of page references with whole issues"),
"collective":(r"^$",["eie","ekt_relations","history"],"Typed and dated collective organization roles; existing collections are leads, not verified membership subsets")
}
PERIODS=[(1821,1843),(1844,1913),(1914,1944),(1945,1973),(1974,1989),(1990,2009),(2010,2026)]
def span(s):
    # Only explicit closed ranges or exact year; never extract dates from IDs.
    m=re.fullmatch(r"(\d{4})(?:[–-](\d{4}))?",s or "")
    if m:return (int(m[1]),int(m[2] or m[1]))
    return None
def build():
    reg=load(R/"collections.json")["collections"];by={x["id"]:x for x in reg};src=load(R/"research-intake.json")["entries"]
    assert len(by)==len(reg)
    sources={x["id"]:x for x in src};assert len(sources)==len(src)
    matrix=[];undated={}
    for track,(pattern,leads,gap) in TRACKS.items():
        relevant=[x for x in src if re.search(pattern,x["id"])]
        def detail(x):
            cid=x.get("collection")
            if cid is not None:assert cid in by
            return dict(id=x["id"],coverage=x.get("coverage"),status=x["status"],rights=x["rights"],collection=cid,quality="integrated_source_provenance_not_exhaustive" if x["status"]=="integrated" else "catalogue_or_candidate_not_data")
        undated[track]=dict(sources=[detail(x) for x in relevant if span(x.get("coverage")) is None],collection_leads=[dict(id=c,rights=by[c]["rights"],count=by[c]["count"],coverage_state="not_period_verified") for c in leads])
        for lo,hi in PERIODS:
            hit=[detail(x) for x in relevant if (v:=span(x.get("coverage"))) and v[0]<=hi and v[1]>=lo]
            integrated=sum(x["status"]=="integrated" for x in hit)
            matrix.append(dict(track=track,period=[lo,hi],sources=hit,integrated_source_references=integrated,coverage_denominator=None,coverage_fraction=None,coverage_state="declared_range_overlap_not_row_coverage" if hit else "no_dated_source_mapped_in_this_inventory",gap=gap,priority="P1" if (lo<=1974 and hi>=1941) or not integrated else "P2"))
    assert len(matrix)==len({(x["track"],tuple(x["period"])) for x in matrix})==63
    return dict(schema=1,state="research_inventory_not_coverage_certification",policy="Explicit ID prefix relevance; one source may appear in multiple fields. Exact year/range metadata only; unknown/complex coverage separate; empty cells are mapping gaps, not evidence of no data. Priority provisional, not 0–18 packet score. No coverage percentage.",registry_sha256=hashlib.sha256((R/"research-intake.json").read_bytes()).hexdigest(),matrix=matrix,undated_or_unclassified_period=undated,counts=dict(fields=63,fields_with_declared_source_overlap=sum(bool(x["sources"]) for x in matrix),fields_with_integrated_source_overlap=sum(bool(x["integrated_source_references"]) for x in matrix)))
if __name__=="__main__":
    d=build();Path(sys.argv[1]).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n");print("TB058_MATRIX",d["counts"])
