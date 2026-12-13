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
        page.get_by_text("Κλείσιμο καρτέλας").click()
        page.get_by_text("Αποθήκευση τεκμηρίου",exact=True).first.click()
        page.click("#tab-evidence")
        assert page.locator("#evidence-list article").count()==1
        with page.expect_download() as dl:
            page.click("#export-evidence")
        assert dl.value.suggested_filename=="atlas-evidence.json"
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
        with page.expect_download() as dl:
            page.get_by_text("Εξαγωγή ανάλυσης JSON").click()
        assert dl.value.suggested_filename=="atlas-analysis.json"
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
