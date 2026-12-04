"""Validate the separated RICardo historical trade selection and source receipt."""
import json
from pathlib import Path
from decimal import Decimal
def verify():
    receipt=json.loads(Path("docs/ricardo-inventory.json").read_text(encoding="utf-8"))
    data=json.loads(Path("data/ricardo-greece/national-totals.json").read_text(encoding="utf-8"))
    assert receipt["rows"]==733 and len(receipt["files"])==13
    assert data["scanned"]==receipt["rows"]
    for field in ("rows_by_year","rows_by_reporting","rows_by_direction","rows_by_currency"):
        assert sum(receipt[field].values())==receipt["rows"],field
    assert sum(r["rows"] for r in receipt["files"])==receipt["rows"]
    assert data["source"]==receipt["source"] and data["attribution"]==receipt["attribution"]
    assert data["license_database"]==receipt["license_database"]=="ODbL 1.0"
    assert data["license_contents"]==receipt["license_contents"]=="DbCL 1.0"
    sources={r["upstream_path"]:r for r in receipt["files"]}
    assert len(sources)==13
    seen=set()
    for r in data["records"]:
        s=sources[r["upstream_path"]]
        assert s["git_blob"]==r["git_blob"]
        assert 1<=r["data_row"]<=s["rows"]
        key=(r["git_blob"],r["data_row"])
        assert key not in seen;seen.add(key)
        assert r["reporting"]=="grèce" and r["partner"]=="total"
        assert r["world_trade_type"]=="total_reporting"
        assert r["export_import"] in ("exp","imp")
        assert 1821<=int(r["year"])<=2026
        assert Decimal(r["flow"]).is_finite()
        assert Decimal(r["unit"])>0 and r["currency"]
        assert "notes" not in r
    assert len(seen)==15 and data["excluded_invalid"]==0
    print("Verified 15 national totals against 13 pinned file receipts (733 source records). No monetary aggregation.")
if __name__=="__main__":verify()
