import unittest,threading,functools
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler=functools.partial(SimpleHTTPRequestHandler,directory=str(Path("docs").resolve()))
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),handler)
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.p=sync_playwright().start()
        cls.browser=cls.p.chromium.launch(headless=True)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.p.stop();cls.server.shutdown();cls.server.server_close()
    def setUp(self):
        self.page=self.browser.new_page(viewport={"width":360,"height":800})
        self.errors=[]
        self.page.on("pageerror",lambda e:self.errors.append(str(e)))
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/index.html")
        self.page.wait_for_function("document.querySelectorAll('#institution-rows tr').length > 0")
    def tearDown(self):
        self.assertEqual(self.errors,[])
        self.page.close()
    def test_mobile_width(self):
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    def test_snapshot(self):
        self.page.locator("#snapshot").select_option("0")
        self.assertEqual(self.page.locator("#target").get_attribute("value"),"20630")
    def test_relationship_filter(self):
        self.page.locator("#category").select_option("economic")
        self.assertIn("17 ακμές",self.page.locator("#results").inner_text())
    def test_institution_filter(self):
        self.page.locator("#institution-search").fill("πρωθυπουργος")
        self.assertEqual(self.page.locator("#institution-rows tr").count(),1)
    def test_history(self):
        self.page.locator("#history-source").select_option("congress_terms")
        self.assertIn("42.749",self.page.locator("#history-summary").inner_text())
    def test_quality(self):
        self.assertEqual(self.page.locator("#quality-rows tr").count(),3)
        self.assertIn("OK",self.page.locator("#quality-cards").inner_text())
    def test_desktop(self):
        self.page.set_viewport_size({"width":1280,"height":900})
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
if __name__=="__main__": unittest.main()
