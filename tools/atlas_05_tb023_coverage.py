#!/usr/bin/env python3
"""Reproducible coverage/rights audit, metadata only, no mutation of collector branch."""
import collections,hashlib,json,pathlib,subprocess
P=pathlib.Path;REF="906b7733a9c76114e1c9f7ce08bf33e80acf2cde";BASE="research/greek_press/"
R=P("docs/atlas-02");D=P("docs/atlas-05")
def git(*a):return subprocess.check_output(["git",*a])
def read(p):return json.loads(p.read_bytes())
def upstream(p):return git("show",REF+":"+BASE+p)
def audit():
    reg=read(R/"collections.json");press=[c for c in reg["collections"] if c["domain"]=="press"]
    totals=collections.Counter()
    for c in press:totals[c["adapter"]]+=c["count"]
    assert dict(totals)=={"press":53,"press_page_compact":23400,"press_candidate_compact":756,"press_ekt_compact":3230,"press_legacy_catalogue":10}
    p=read(D/"press-pages-manifest.json");assert p["whole_issue_count"] is None and p["ocr_rows"]==0
    files={
      "gak_naxos_coded_holdings.json":"gak","gak_naxos_collection_claims.json":"gak","gak_regional_title_claims.json":"gak",
      "esiea_2024_additional_rows.json":"esiea","esiea_holdings_2024_sample.json":"esiea","esiea_rows_80_112.json":"esiea",
      "gge_holdings_2023_sample.json":"gge","gge_toc_2023.json":"gge","vikelaia_item_attestations_010.json":"vikelaia",
      "regional_press_attestations_008.json":"regional","targeted_issue_holdings_009.json":"mixed"}
    rights={
      "gak":{"status":"reference_only","terms":"https://greekarchivesinventory.gak.gr/","reason":"No applicable bulk metadata permission established; collection and holding attestations may overlap."},
      "esiea":{"status":"reference_only","terms":"https://www.vivliothikiesiea.gr/efimerides/","reason":"Public catalogue access; explicit bulk reuse not established."},
      "gge":{"status":"reference_only","terms":"https://media.gov.gr/oroi-chrisis/","reason":"Terms restrict reproduction for nonpersonal use absent permission."},
      "vikelaia":{"status":"reference_only","terms":"https://vikelaia.gr/όροι-χρήσης/","reason":"Main website CC BY-ND 3.0; scope for distinct newspaper portal and metadata adaptation not established."},
      "regional":{"status":"reference_only","terms":None,"reason":"Multiple providers; per-source rights not established."},
      "mixed":{"status":"reference_only","terms":"https://digitallibrary.parliament.gr/en/terms","reason":"Mixed factual catalogue references, permissions for bulk reuse not established."}}
    counts=collections.Counter();details=[];ids=set()
    for path,provider in files.items():
        raw=upstream(path);rows=json.loads(raw)["records"]
        for x in rows:assert x["id"] not in ids;ids.add(x["id"])
        counts[provider]+=len(rows)
        details.append({"path":BASE+path,"git_blob":git("rev-parse",REF+":"+BASE+path).decode().strip(),"sha256":hashlib.sha256(raw).hexdigest(),"records":len(rows),"provider":provider,"publication":"reference_only"})
    assert len(ids)==755
    assert dict(counts)=={"gak":209,"esiea":194,"gge":286,"vikelaia":5,"regional":19,"mixed":42}
    o=json.loads(upstream("qa_015b/summary.json"));native=o["native_canvas_samples"]
    assert len(native)==6 and o["verified_issue_boundaries"]==0
    assert all(not x["verified_issue_boundary"] and not x["rdf_equivalence_verified"] for x in native)
    assert all(x["range_count"]==0 for x in o["manifests"])
    old=o["old_rdf_probes"]
    assert len(old)==6 and all(x["signature"]=="unknown" for x in old)
    q=json.loads(upstream("catalogue_012/summary.json"))
    assert q["decoded_total_rows"]==7606 and q["records_imported"]==0
    return {"schema":1,"state":"coverage_audit_not_release","upstream_commit":REF,"registry_counts":{"rows":sum(c["count"] for c in reg["collections"]),"collections":len(reg["collections"]),"press_rows":sum(totals.values()),"press_collections":len(press)},"press_record_types":dict(totals),"unique_titles":None,"verified_whole_issues":None,"indexed_ocr_rows":0,"page_order_verified":False,"catalogue_review":{"records":len(ids),"provider_counts":dict(counts),"files":details,"rights":rights,"parliament_decoded_rows":q["decoded_total_rows"],"parliament_imported":0},"ocr_review":{"old_url_failures":len(old),"native_samples":len(native),"recognized_words":sum(x["recognized_words"] for x in native),"nonempty_samples":sum(x["recognized_words"]>0 for x in native),"verified_boundaries":0,"native_rdf_equivalence_verified":0,"range_count":sum(x["range_count"] for x in o["manifests"]),"source_sha256":hashlib.sha256(upstream("qa_015b/summary.json")).hexdigest()},"release_gates":{"metadata":"pass at pinned registry","rights":"metadata-only scope; held catalogues excluded","ocr":"open: licensed image samples and human-verified quality","issue_boundaries":"open: require independently validated front page and neighbouring canvas continuity","coverage_denominator":None,"release":"not certified as full 0.5 while OCR and boundaries remain open"}}
if __name__=="__main__":
    d=audit();out=P("staged/tb023-coverage.json");out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
    print("TB023_COVERAGE_PASS",json.dumps({k:v for k,v in d.items() if k!="catalogue_review"},ensure_ascii=False))
