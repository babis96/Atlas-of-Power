"""Stage 4F standalone coverage QA. Requires existing Chromium/Playwright; no downloads."""
from pathlib import Path
import json
import os
from playwright.sync_api import sync_playwright
base = Path(__file__).resolve().parent
data = json.loads((base / "stage4f-bank-year-register.json").read_text(encoding="utf-8"))
rows = data["rows"]
assert len(rows) == len({r["id"] for r in rows}) == 252
assert sum(r["status"] == "catalogue_listed" for r in rows) == 228
assert all(not r["graph_eligible"] and not r["primary_document_retrieved"] for r in rows)
html = (base / "stage4f-bank-coverage.html").read_text(encoding="utf-8")
checks = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH", "/usr/bin/chromium"), args=["--no-sandbox"])
    for width in [360, 768, 1280]:
        page = browser.new_page(viewport={"width": width, "height": 800})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(html)
        def check(name, condition):
            assert condition, (width, name)
            checks.append((width, name))
        def count(n):
            return page.locator(".year:visible").count() == n and page.locator("#count").inner_text() == f"{n} ορατοί στόχοι"
        check("all", count(252))
        check("no_overflow", page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        page.select_option("#status", "gap")
        check("gaps", count(24))
        page.select_option("#bank", "ETBA")
        check("etba_gaps", count(6))
        page.select_option("#status", "listed")
        check("etba_listed", count(16))
        page.select_option("#bank", "Pisteos")
        check("pisteos_listed", count(46))
        page.select_option("#status", "gap")
        check("pisteos_gaps", count(0))
        page.select_option("#bank", "Ionian-Popular")
        check("ionian_gaps", count(7))
        page.select_option("#status", "")
        page.select_option("#bank", "")
        check("reset", count(252))
        check("source_links", page.locator('.year[href^="https://www.bankofgreece.gr/"]').count() == 252)
        check("no_js_errors", not errors)
        page.close()
    browser.close()
print("DICT_STAGE4F_BANK_COVERAGE_BROWSER_PASS", len(checks))
