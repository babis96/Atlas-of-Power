"""Local, offline browser regression checks for the dictatorship pilot.

Run from a checkout with existing Playwright and Chromium:
  python research/greek-dictatorship-pilot/tb020_browser_qa.py
Set CHROMIUM_EXECUTABLE if the Playwright-managed browser is unavailable.
No installs, downloads, CI triggers, or external requests are performed.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
expected = json.loads((root / "tb020-evidence-index.json").read_text(encoding="utf-8"))
errors = []
with sync_playwright() as pw:
    args = {"headless": True}
    if os.environ.get("CHROMIUM_EXECUTABLE"):
        args["executable_path"] = os.environ["CHROMIUM_EXECUTABLE"]
    browser = pw.chromium.launch(**args)
    try:
        for width in (360, 1280):
            page = browser.new_page(viewport={"width": width, "height": 900}, offline=True)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.goto((root / "index.html").as_uri())
            assert page.locator("#metrics strong").first.inner_text() == str(len(expected["rows"]))
            assert page.evaluate("JSON.parse(document.getElementById('data').textContent)") == expected
            page.locator("#tb15recent").click()
            assert page.locator("#q").input_value() == "dict020-"
            assert page.locator("#count").inner_text().startswith("12 / ")
            page.locator("#tb20primary").click()
            assert page.locator("#grade").input_value() == "primary_document"
            assert page.locator("#count").inner_text().startswith(str(sum(r.get("grade") == "primary_document" for r in expected["rows"])) + " / ")
            page.locator("#tb20metadata").click()
            assert page.locator("#grade").input_value() == "official_document_metadata"
            assert page.locator("#count").inner_text().startswith(str(sum(r.get("grade") == "official_document_metadata" for r in expected["rows"])) + " / ")
            page.locator("#reset").click()
            page.locator('[data-view="timeline"]').click()
            assert page.locator("#results article").count() > 0
            page.locator('[data-view="identity"]').click()
            page.locator("#reviewQuery").fill("Σούλης")
            assert page.locator("#reviewPanel").is_visible()
            assert "Σούλη" in page.locator("#reviewResults").inner_text()
            page.close()
        assert not errors, errors
    finally:
        browser.close()
print("DICT_TB020_BROWSER_PASS", len(expected["rows"]), "360,1280")
