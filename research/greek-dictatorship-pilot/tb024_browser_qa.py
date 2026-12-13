"""Offline browser QA for TB024; run from an actual checkout, no installation required."""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright
root = Path(__file__).resolve().parent
data = json.loads((root / "tb024-evidence-index.json").read_text(encoding="utf-8"))
errors = []
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, **({"executable_path": os.environ["CHROMIUM_EXECUTABLE"]} if os.environ.get("CHROMIUM_EXECUTABLE") else {}))
    try:
        for width in (360, 1280):
            page = browser.new_page(viewport={"width": width, "height": 900}, offline=True)
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.set_content((root / "index.html").read_text(encoding="utf-8"), wait_until="load")
            assert page.evaluate("JSON.parse(document.getElementById('data').textContent)") == data
            assert page.locator("#metrics strong").first.inner_text() == str(len(data["rows"]))
            page.locator("#tb15recent").click()
            assert page.locator("#count").inner_text().startswith("28 / ")
            page.locator("#tb23routes").click()
            assert page.locator("#tb23RoutePanel").is_visible()
            assert page.locator("#tb23RouteResults > section").count() == 4
            page.locator("#tb23routes").click()
            assert page.locator("#tb23RoutePanel").is_hidden()
            page.locator("#tb23law").click()
            assert page.locator("#q").input_value() == "1245/1972"
            page.locator("#tb24lawGroups").click()
            assert page.locator("#tb24LawPanel").is_visible()
            assert page.locator("#tb24LawResults > section").count() == 5
            assert "12" in page.locator("#tb24LawResults > p").inner_text()
            page.locator("#tb24LawResults > section button").first.click()
            assert page.locator("#q").input_value() == "dict024-005"
            assert page.locator("#count").inner_text().startswith("1 / ")
            page.locator("#tb24lawGroups").click()
            assert page.locator("#tb24LawPanel").is_hidden()
            page.locator("#tb24ert").click()
            assert page.locator("#q").input_value() == "dict024-001"
            page.locator("#tb22watch").click()
            assert page.locator("#watchSelect option").count() == 11
            assert page.locator("#reviewResults .warning").count() >= 10
            page.locator("#watchSelect").select_option("Αναστάσιος Σούλης")
            assert "Σούλης" in page.locator("#reviewResults").inner_text()
            page.locator("#watchSelect").select_option("Ευθύμιος Πετρίδης")
            assert "dict022-003" in page.locator("#reviewResults").inner_text()
            page.locator("#watchSelect").select_option("Εμμανουήλ Φθενάκης")
            assert "dict024-005" in page.locator("#reviewResults").inner_text()
            page.locator("#watchSelect").select_option("Κωνσταντίνος Παναγιωτάκης")
            assert "dict024-016" in page.locator("#reviewResults").inner_text()
            page.locator('[data-view="compare"]').click()
            assert page.locator("#watchLabel").is_hidden()
            page.locator("#tb20primary").click()
            assert page.locator("#grade").input_value() == "primary_document"
            assert page.locator("#count").inner_text().startswith(str(sum(r.get("grade") == "primary_document" for r in data["rows"])) + " / ")
            page.close()
        assert not errors, errors
    finally:
        browser.close()
print("DICT_TB024_BROWSER_PASS", len(data["rows"]), "360,1280")
