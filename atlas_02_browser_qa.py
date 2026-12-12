"""End-to-end Atlas 0.2 browser checks on static local snapshots."""
import functools
import json
import threading
import time
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

class Atlas02Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler=functools.partial(SimpleHTTPRequestHandler,directory=str(Path("docs").resolve()))
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),handler)
        threading.Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.p=sync_playwright().start()
        cls.browser=cls.p.chromium.launch(headless=True)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.p.stop()
        cls.server.shutdown()
        cls.server.server_close()
    def setUp(self):
        self.page=self.browser.new_page(viewport={"width":320,"height":700},is_mobile=True,has_touch=True)
        self.errors=[]
        self.page.on("pageerror",lambda e:self.errors.append(str(e)))
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/atlas-02/")
        self.page.wait_for_function("!document.querySelector('#submit').disabled")
    def tearDown(self):
        self.page.close()
        self.assertEqual(self.errors,[])
    def query(self,q,collection="",start="",end="",status=""):
        self.page.locator("#q").fill(q)
        self.page.locator("#collection").select_option(collection)
        self.page.locator("#from").fill(start)
        self.page.locator("#to").fill(end)
        self.page.locator("#evidence").select_option(status)
        self.page.locator("#submit").click()
        self.page.wait_for_function("!document.querySelector('#submit').disabled")
        self.assertNotIn("Αδυναμία",self.page.locator("#status").inner_text())
    def test_mobile_all(self):
        self.query("Εθνικη Τραπεζα")
        self.assertGreater(self.page.locator("#results article").count(),0)
        self.assertGreaterEqual(self.page.locator("#results section").count(),2)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        self.assertEqual(self.page.locator("#results article a").first.inner_text(),"Πηγή")
    def test_year(self):
        self.query("ΑΕΠ","economy","1950","1950")
        self.assertEqual(self.page.locator("#results article").count(),1)
        self.assertIn("1950",self.page.locator("#results article").inner_text())
    def test_press_and_reported(self):
        self.query("εφημεριδα","press")
        self.assertGreater(self.page.locator("#results article").count(),0)
        self.assertIn("σελίδες ευρετηρίου",self.page.locator("#results article").first.inner_text())
        self.query("reported","history",status="reported")
        self.assertGreater(self.page.locator("#results article").count(),0)
        self.assertIn("reported",self.page.locator("#results article").first.inner_text())
    def test_pagination(self):
        self.query("βουλευτης","eie")
        self.assertEqual(self.page.locator("#results article").count(),30)
        self.page.get_by_role("button",name="Επόμενα αποτελέσματα").click()
        self.page.wait_for_function("document.querySelectorAll(\'#results article\').length === 60")
        self.assertEqual(self.page.locator("#results article").count(),60)
    def test_early_press(self):
        self.query("Ημερησια","press_013","1986","1986")
        self.assertEqual(self.page.locator("#results article").count(),1)
        self.assertIn("165",self.page.locator("#results article").inner_text())
    def test_source_local_identifier(self):
        data=json.loads(Path("docs/military-political-1941-1974.json").read_text(encoding="utf-8"))
        node=next(x for x in data["nodes"] if len("history_nodes:"+x["id"])>15)
        ident="history_nodes:"+node["id"]
        self.query(ident,"history_nodes")
        self.assertIn(ident,self.page.locator("#results").inner_text())
    def test_geopolitics(self):
        self.query("ΝΑΤΟ","geopolitics","1952","1952")
        self.assertIn("1952-02-18",self.page.locator("#results").inner_text())
        self.query("ESM","geopolitics","2015","2018")
        text=self.page.locator("#results").inner_text()
        self.assertIn("86000000000 EUR",text)
        self.assertIn("61900000000 EUR",text)
    def test_expanded_economic_states(self):
        self.query("GR7A_M:1949-12","seemhn_monthly_7","1949","1949")
        result=self.page.locator("#results").inner_text()
        self.assertIn("1858613000",result)
        self.assertIn("ρητή εκτίμηση",result)
        self.query("B1GQ:2025","oecd_national_accounts","2025","2025","provisional_value")
        self.assertEqual(self.page.locator("#results article").count(),1)
        self.assertIn("provisional_value",self.page.locator("#results").inner_text())
        self.query("GR1A_M","seemhn_monthly_1","1842","1842","not_applicable_or_not_calculated")
        self.assertGreater(self.page.locator("#results article").count(),0)
        self.assertIn("not_applicable_or_not_calculated",self.page.locator("#results").inner_text())
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
    def test_tb007_full_mobile_search(self):
        registry=json.loads(Path("docs/atlas-02/collections.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(sum(c["count"] for c in registry["collections"]),81160)
        t=time.perf_counter()
        self.query("NE.TRD.GNFS.ZS")
        cold=time.perf_counter()-t
        self.assertIn("Trade",self.page.locator("#results").inner_text())
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        t=time.perf_counter()
        self.query("P008434")
        warm=time.perf_counter()-t
        self.assertIn("Forestry Project",self.page.locator("#results").inner_text())
        print(json.dumps({"viewport_width":320,"collections":len(registry["collections"]),"cold_search_seconds":round(cold,3),"warm_search_seconds":round(warm,3),"environment":"headless Chromium CI; not physical phone"}),flush=True)
    def test_worker_cache_bounds(self):
        result=self.page.evaluate("""async () => {
          const registry=await (await fetch(\"collections.json\")).json();
          const w=new Worker(\"search-worker.js\");let last=null;
          try { for(const [i,c] of registry.collections.slice(0,12).entries()) {
            last=await new Promise((resolve,reject)=>{w.onmessage=e=>resolve(e.data);w.onerror=reject;w.postMessage({id:i,collection:c,query:\"zzzz-no-match\",options:{limit:30}})});
            if(last.error||last.page.total!==0||last.cache.collections>4||last.cache.rows>24000||last.cache.indexChars>4000000)throw Error(JSON.stringify(last));
          } return last.cache; } finally {w.terminate();}
        }""")
        self.assertLessEqual(result["collections"],4)
        self.assertLessEqual(result["rows"],24000)
    def test_worker_repeated_index(self):
        result=self.page.evaluate("""async () => {
          const registry=await (await fetch("collections.json")).json();
          const c=registry.collections.find(x=>x.id==="eie");
          const w=new Worker("search-worker.js");
          async function request(id,options){return await new Promise((resolve,reject)=>{w.onmessage=e=>resolve(e.data);w.onerror=reject;w.postMessage({id,collection:c,query:"βουλευτης",options})})}
          try {
            const a=await request(1,{limit:30}),b=await request(2,{limit:30}),d=await request(3,{limit:30,offset:30});
            if(a.error||b.error||d.error)throw Error(JSON.stringify([a,b,d]));
            return {equal:JSON.stringify(a.page)===JSON.stringify(b.page),first:a.cache.indexedCollections,warm:b.cache.indexedCollections,chars:b.cache.indexChars,total:b.page.total,next:d.page.total,distinct:!d.page.results.some(x=>a.page.results.some(y=>y.id===x.id))};
          } finally {w.terminate();}
        }""")
        self.assertTrue(result["equal"])
        self.assertEqual(result["first"],0)
        self.assertEqual(result["warm"],1)
        self.assertGreater(result["chars"],0)
        self.assertLessEqual(result["chars"],4000000)
        self.assertEqual(result["total"],result["next"])
        self.assertTrue(result["distinct"])
    def test_empty(self):
        self.query("zzzz-no-match","eie")
        self.assertEqual(self.page.locator("#results article").count(),0)

    def test_tb118_atlas06_mobile(self):
        self.page.locator('a[href="../atlas-06/"]').click()
        self.page.wait_for_function("!document.querySelector('#run').disabled")
        self.page.locator("#a").fill("1967")
        self.page.locator("#b").fill("1967")
        self.page.locator("#run").click()
        self.assertIn("director_of", self.page.locator("#edges").inner_text())
        self.assertGreater(self.page.locator("#network g").count(),0)
        self.assertGreater(self.page.locator("#edges a").count(),0)
        self.page.locator("#a").fill("2015")
        self.page.locator("#b").fill("2018")
        self.page.locator("#run").click()
        self.assertIn("86000000000",self.page.locator("#geo").inner_text())
        self.assertIn("61900000000",self.page.locator("#geo").inner_text())
        self.assertEqual(self.page.locator("#econ table tr").count(),5)
        self.page.locator("#s2").select_option(index=2)
        self.page.locator("#compare").click()
        self.assertIn("compatible units",self.page.locator("#econ-status").inner_text())
        self.page.locator("#a").fill("1821")
        self.page.locator("#b").fill("1821")
        self.page.locator("#run").click()
        self.assertGreater(self.page.locator("#press article").count(),0)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        print("TB118_ATLAS06_MOBILE_ANALYSIS_PASS",flush=True)


    def test_tb119_institution_geo(self):
        self.page.locator('a[href="../atlas-06/"]').click()
        self.page.wait_for_function("!document.querySelector('#run').disabled")
        self.page.locator("#a").fill("1821")
        self.page.locator("#b").fill("2026")
        self.page.locator("#run").click()
        self.assertIn("1928",self.page.locator("#institution-edges").inner_text())
        self.page.locator("#institution").select_option("development_finance:ate")
        self.assertEqual(self.page.locator("#institution-edges article").count(),0)
        self.page.locator("#undated").check()
        self.assertEqual(self.page.locator("#institution-edges article").count(),2)
        self.page.locator("#geo-predicate").select_option("military_command_reintegration")
        self.assertEqual(self.page.locator("#geo article").count(),1)
        self.assertIn("1980-10-20",self.page.locator("#geo").inner_text())
        self.assertIn("research_sidecar_not_indexed",self.page.locator("#geo").inner_text())
        self.assertEqual(self.page.locator("#geo a").count(),3)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        print("TB119_INSTITUTION_GEO_MOBILE_PASS",flush=True)


    def test_tb138_unga_mobile(self):
        self.page.locator('a[href="../atlas-06/"]').click()
        self.page.locator('a[href="unga.html"]').click()
        self.page.wait_for_function("!document.querySelector('#run').disabled")
        self.assertIn("6.053",self.page.locator("#metrics").inner_text())
        self.assertEqual(self.page.locator("#evidence article").count(),25)
        self.page.locator("#kind").select_option("opposite")
        self.assertIn("1.591",self.page.locator("#evidence-status").inner_text())
        self.page.locator("#more").click()
        self.assertEqual(self.page.locator("#evidence article").count(),50)
        self.page.locator("#topic").select_option("nu")
        self.page.locator("#run").click()
        self.assertIn("838",self.page.locator("#metrics").inner_text())
        self.assertGreater(self.page.locator("#ranking button").count(),0)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        print("TB138_UNGA_MOBILE_PASS",flush=True)


    def test_tb139_unga_context_mobile(self):
        self.page.locator('a[href="../atlas-06/"]').click()
        self.page.locator('a[href="unga.html"]').click()
        self.page.wait_for_function("!document.querySelector('#run').disabled")
        self.assertIn("5.735",self.page.locator("#shared-institutions").inner_text())
        self.assertEqual(self.page.locator("#period-results tbody tr").count(),8)
        self.page.locator("#period").select_option("early")
        self.assertIn("297",self.page.locator("#period-results").inner_text())
        self.assertIn("Δεν υπάρχει",self.page.locator("#shared-institutions").inner_text())
        self.assertGreater(self.page.locator("#membership-edges a").count(),0)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        print("TB139_UNGA_CONTEXT_MOBILE_PASS",flush=True)


    def test_tb147_pwt_world_mobile(self):
        requests=[]
        self.page.on("request",lambda r:requests.append(r.url) if "/pwt-world/part-" in r.url else None)
        self.page.locator('a[href="../atlas-06/"]').click()
        self.page.locator('a[href="pwt-world.html"]').click()
        self.page.wait_for_function("document.querySelector('#status').textContent.includes('επιτυχής')")
        self.assertEqual(self.page.locator("#country option").count(),185)
        self.assertEqual(self.page.locator("#metric option").count(),43)
        self.assertEqual(self.page.locator("#rows tr").count(),74)
        self.assertEqual(len(requests),1)
        self.assertEqual(self.page.locator("#rows tr").nth(50).locator("td").first.inner_text(),"100")
        self.page.locator("#second").select_option("FIN")
        self.page.locator("#run").click()
        self.page.wait_for_function("!document.querySelector('#run').disabled")
        self.assertIn("επιτυχής",self.page.locator("#status").inner_text())
        self.assertIn("2023: EEC_EU:FI, NATO:FI",self.page.locator("#context").inner_text())
        self.assertEqual(self.page.locator("#rows tr").nth(50).locator("td").nth(1).inner_text(),"100")
        count=len(requests)
        self.page.locator("#metric").select_option("rgdpo")
        self.page.locator("#run").click()
        self.page.wait_for_function("!document.querySelector('#run').disabled")
        self.assertEqual(len(requests),count)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        print("TB147_PWT_WORLD_MOBILE_BROWSER_PASS",flush=True)

    def test_tb147_pwt_world_checksum_failure(self):
        self.page.route("**/pwt-world/part-*.json",lambda route:route.fulfill(status=200,content_type="application/json",body="{}"))
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/atlas-06/pwt-world.html")
        self.page.wait_for_function("document.querySelector('#status').textContent.includes('Αποτυχία ανάκτησης')")
        self.assertIn("checksum",self.page.locator("#status").inner_text())
        self.assertEqual(self.page.locator("#rows tr").count(),0)
        print("TB147_PWT_WORLD_CHECKSUM_REJECTION_PASS",flush=True)


    def test_tb148_trade_context_mobile(self):
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/atlas-06/pwt-world.html")
        self.page.wait_for_function("document.querySelector('#status').textContent.includes('επιτυχής')")
        self.assertIn("GATT:GR",self.page.locator("#context").inner_text())
        self.assertIn("WTO:GR",self.page.locator("#context").inner_text())
        self.assertEqual(self.page.locator("#events a").count(),8)
        self.page.locator("#second").select_option("CHN")
        self.page.locator("#run").click()
        self.page.wait_for_function("!document.querySelector('#run').disabled")
        self.assertIn("WTO:CN",self.page.locator("#context").inner_text())
        self.assertIn("WT/L/432",self.page.locator("#events").inner_text())
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
        print("TB148_TRADE_CONTEXT_MOBILE_PASS",flush=True)

if __name__=="__main__":
    unittest.main()
