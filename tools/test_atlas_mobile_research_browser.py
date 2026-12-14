#!/usr/bin/env python3
"""Exercise the actual research UI, including the portable HTML on file://.
For repeatable CI only, a local CORS server substitutes for the immutable public raw endpoint.
"""
import functools,http.server,pathlib,threading,sys,tempfile
from playwright.sync_api import sync_playwright
root=pathlib.Path(sys.argv[1]).resolve()
portable=pathlib.Path(sys.argv[2]).resolve()
class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin","*")
        super().end_headers()
    def do_GET(self):
        if self.path.startswith("/fixture/"):
            self.path="/central-data/"+self.path.split("/docs/",1)[1]
        super().do_GET()
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
try:
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":360,"height":800},is_mobile=True,has_touch=True,device_scale_factor=1,accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("dialog",lambda d:d.accept())
        page.goto(base+"/central-workspace.html")
        page.wait_for_function("!document.querySelector('#search-btn').disabled")
        page.select_option("#scope","institution_nodes")
        page.locator("summary").click()
        page.fill("#phrase","Εθνική Τράπεζα")
        page.fill("#q","Εθνική")
        page.fill("#exclude","xyz-not-present")
        page.click("#search-btn")
        page.wait_for_function("document.querySelector('#stop').hidden && document.querySelector('#status').textContent.includes('1/1')")
        assert page.get_by_text("Καρτέλα οντότητας",exact=True).count()>=2
        page.get_by_text("Καρτέλα οντότητας",exact=True).first.click()
        page.wait_for_function("document.querySelector('#entity-profile h2')!==null")
        assert page.locator("#entity-profile a").count()>0
        page.get_by_text("Ανάλυση δικτύου",exact=True).click()
        page.get_by_text("Τοπικό δίκτυο",exact=True).wait_for()
        assert page.locator("#entity-profile svg").count()==1
        page.get_by_text("Ορισμός δικτύου Α",exact=True).click()
        page.get_by_text("Σύγκριση με δίκτυο Α",exact=True).click()
        assert page.get_by_text("Σύγκριση θεσμικών δικτύων",exact=True).count()==1
        assert page.get_by_label("Οντότητα προορισμού").locator("option").count()>0
        page.get_by_text("Εύρεση διαδρομής",exact=True).click()
        assert page.get_by_text("Στιγμιότυπο",exact=True).count()>0
        with page.expect_download() as dl:
            page.get_by_text("Εξαγωγή δικτύου JSON").click()
        assert dl.value.suggested_filename=="atlas-network.json"
        page.get_by_text("Κλείσιμο καρτέλας").click()
        page.get_by_text("Αποθήκευση τεκμηρίου",exact=True).first.click()
        page.click("#tab-evidence")
        assert page.locator("#evidence-list article").count()==1
        with page.expect_download() as dl:
            page.click("#export-evidence")
        assert dl.value.suggested_filename=="atlas-evidence.json"
        # Notebook annotations and saved-query persistence in the real central UI.
        card=page.locator("#evidence-list article").first
        card.get_by_label("Φάκελος",exact=True).fill("Τράπεζες")
        card.get_by_label("Σημείωση",exact=True).fill("Ερευνητική σημείωση")
        card.get_by_text("Αποθήκευση σημείωσης",exact=True).click()
        assert page.locator("#evidence-list textarea").first.input_value()=="Ερευνητική σημείωση"
        page.select_option("#folder-filter","Τράπεζες")
        assert page.locator("#evidence-list article").count()==1
        page.click("#tab-search")
        # Stub the naming prompt for deterministic automated testing.
        page.evaluate("window.prompt=()=> 'Τράπεζες — σύνθετο ερώτημα'")
        page.click("#save-query")
        page.click("#tab-evidence")
        assert page.get_by_text("Τράπεζες — σύνθετο ερώτημα",exact=True).count()==1
        with page.expect_download() as nb:
            page.click("#export-evidence")
        import json
        archive=json.loads(pathlib.Path(nb.value.path()).read_text())
        assert archive["schema"]==3
        assert archive["records"][0]["annotation"]["note"]=="Ερευνητική σημείωση"
        assert archive["queries"][0]["phrase"]=="Εθνική Τράπεζα"
        page.locator("#import-notebook").set_input_files({"name":"archive.json","mimeType":"application/json","buffer":json.dumps(archive).encode()})
        page.wait_for_function("document.querySelector('#evidence-info').textContent.includes('παραλείφθηκαν 1')")
        assert page.locator("#evidence-list article").count()==1
        page.reload()
        page.wait_for_function("!document.querySelector('#search-btn').disabled")
        page.click("#tab-evidence")
        assert page.locator("#evidence-list textarea").first.input_value()=="Ερευνητική σημείωση"
        page.get_by_text("Επαναφορά ερωτήματος",exact=True).click()
        assert page.locator("#q").input_value()=="Εθνική"
        assert page.locator("#phrase").input_value()=="Εθνική Τράπεζα"
        page.click("#tab-study")
        page.fill("#study-title","Ιστορία τραπεζών")
        page.fill("#study-question","Ερευνητικό ερώτημα δοκιμής")
        page.fill("#study-method","Έλεγχος τεκμηρίων")
        page.click("#add-claim")
        claim=page.locator("#claims article").first
        claim.locator("textarea").nth(0).fill("Υπόθεση προς εξέταση")
        claim.locator("textarea").nth(1).fill("Δεν αποδεικνύεται αιτιότητα")
        claim.locator("select").nth(0).select_option(index=1)
        claim.locator("select").nth(1).select_option("uncertain")
        claim.get_by_text("Σύνδεση τεκμηρίου",exact=True).click()
        page.click("#review-claims")
        assert page.get_by_text("Δεν έχει συνδεθεί υποστηρικτικό τεκμήριο",exact=True).count()==1
        page.fill("#study-conclusion","Απαιτείται ανεξάρτητη διασταύρωση")
        page.click("#save-study")
        with page.expect_download() as dl:
            page.click("#study-export")
        report=pathlib.Path(dl.value.path()).read_text()
        assert "Ιστορία τραπεζών" in report and "Στιγμιότυπο:" in report and "uncertain" in report
        with page.expect_download() as dl:
            page.click("#project-export")
        project=json.loads(pathlib.Path(dl.value.path()).read_text())
        assert project["schema"]==4 and len(project["study"]["claims"][0]["links"])==1
        page.reload()
        page.wait_for_function("!document.querySelector('#search-btn').disabled")
        page.click("#tab-study")
        assert page.locator("#study-title").input_value()=="Ιστορία τραπεζών"
        page.locator("#project-import").set_input_files({"name":"project.json","mimeType":"application/json","buffer":json.dumps(project).encode()})
        page.wait_for_function("document.querySelector('#study-status').textContent.includes('Προστέθηκαν')")
        assert page.locator("#claims article").count()==1
        page.click("#tab-discovery")
        page.fill("#discover-text","Εθνική Τράπεζα")
        page.select_option("#discover-scope","institution_nodes")
        page.click("#discover-run")
        page.wait_for_function("document.querySelector('#discover-stop').disabled && document.querySelectorAll('#discover-results article').length>0")
        assert page.locator("#discover-results article").first.inner_text().find("Κοινές λέξεις")>=0
        assert page.locator("#discover-results a").count()>0
        page.fill("#discover-text","banca")
        page.select_option("#discover-mode","concept")
        page.click("#discover-run")
        page.wait_for_function("document.querySelector('#discover-stop').disabled && document.querySelectorAll('#discover-results article').length>0")
        assert "Έννοιες:" in page.locator("#discover-results article").first.inner_text()
        page.select_option("#discover-mode","semantic")
        page.check("#discover-strict")
        page.click("#discover-run")
        page.wait_for_function("document.querySelector('#discover-stop').disabled && document.querySelectorAll('#discover-results article').length>0")
        assert "Κάλυψη εννοιών 1/1" in page.locator("#discover-results article").first.inner_text()
        page.click("#clear-cache")
        page.wait_for_function("document.querySelector('#cache-status').textContent.includes('αποδεσμεύτηκε')")
        # Save a synthetic test-only second record under a distinct collection, to exercise the proposal workflow.
        additional={**project["notebook"]["records"][0],"id":"test-only:bank","collection":"test-only","label":"Bank","year":1960}
        # The copied record carries an annotation; explicitly make this fixture unfiled.
        additional.pop("annotation",None)
        page.click("#tab-evidence")
        page.locator("#import-notebook").set_input_files({"name":"fixture.json","mimeType":"application/json","buffer":json.dumps({"schema":1,"records":[additional]}).encode()})
        page.wait_for_function("document.querySelector('#evidence-info').textContent.includes('Προστέθηκαν 1')")
        assert page.locator("#evidence-list article").count()==2
        page.click("#organize-preview")
        page.get_by_text("Εφαρμογή προτεινόμενων φακέλων",exact=True).click()
        assert "Ταξινομήθηκαν 1" in page.locator("#organization-results").inner_text()
        page.click("#cluster-sources")
        assert page.locator("#cluster-results article").count()>=1
        page.click("#overview-refresh")
        assert "2 τεκμήρια" in page.locator("#overview-text").inner_text()
        page.click("#audit-evidence")
        assert page.get_by_text("Έλεγχος πληρότητας τεκμηρίωσης",exact=True).count()==1
        with page.expect_download() as dl:
            page.get_by_text("Εξαγωγή ελέγχου JSON",exact=True).click()
        assert json.loads(pathlib.Path(dl.value.path()).read_text())["records"]==2
        page.click("#tab-study")
        page.click("#propose-hypotheses")
        page.get_by_text("Προσθήκη ως υπόθεση εργασίας",exact=True).first.click()
        assert page.locator("#claims article").count()==2
        page.click("#tab-analysis")
        page.click("#add-slot")
        slots=page.locator("#slots > div")
        assert slots.count()==3
        for i,k in enumerate(["gdppc","population_thousands","gdppc"]):
            s=slots.nth(i)
            s.locator("select").nth(0).select_option("economy")
            s.get_by_text("Διαθέσιμοι δείκτες").click()
            page.wait_for_function(f"document.querySelectorAll('#slots select')[{2*i+1}].options.length>=2")
            s.locator("select").nth(1).select_option(k)
            s.get_by_text("Επιλογή σειράς").click()
            page.wait_for_function(f"document.querySelectorAll('#slots small')[{i}].textContent.includes('έτη')")
        page.click("#compare")
        assert page.locator("#comparison svg").count()==3
        assert page.locator("#comparison table th").count()==4
        assert page.get_by_text("Θεσμικά τεκμήρια και οικονομικό πλαίσιο",exact=True).count()==1
        with page.expect_download() as dl:
            page.get_by_text("Εξαγωγή κοινού χρονολογίου",exact=True).click()
        timeline=json.loads(pathlib.Path(dl.value.path()).read_text())
        assert any(r["year"]==1960 for r in timeline["rows"])
        with page.expect_download() as dl:
            page.get_by_text("Εξαγωγή ανάλυσης JSON").click()
        assert dl.value.suggested_filename=="atlas-analysis.json"
        page.get_by_text("Έλεγχος αποκλίσεων",exact=True).click()
        assert page.get_by_text("Απαιτούνται δύο διαφορετικές σειρές",exact=False).count()==1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        # The delivered file has no external script dependencies. Only the data endpoint is substituted for test.
        text=portable.read_text(encoding="utf-8")
        assert "https://raw.githubusercontent.com/babis96/Atlas-of-Power/" in text
        local=pathlib.Path(tmp)/"atlas-mobile.html"
        local.write_text(text.replace("https://raw.githubusercontent.com/babis96/Atlas-of-Power/",base+"/fixture/"),encoding="utf-8")
        page.goto(local.as_uri())
        page.wait_for_function("!document.querySelector('#search-btn').disabled")
        assert "408" in page.locator("#coverage").inner_text()
        page.select_option("#scope","institutions")
        page.fill("#q","Εθνική Τράπεζα")
        page.click("#search-btn")
        page.wait_for_function("document.querySelector('#stop').hidden && document.querySelector('#status').textContent.includes('1/1')",timeout=30000)
        assert page.locator("#results article").count()>0
        assert not errors,errors
        print("PASS mobile 360px: structured query, exact graph, saved evidence, 3 series, exports, portable file:// worker with fixture endpoint")
        browser.close()
finally:
    server.shutdown();server.server_close()
