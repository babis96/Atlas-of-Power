#!/usr/bin/env python3
"""Exercise the actual mobile page and worker with the pinned local corpus."""
import functools, http.server, pathlib, threading, sys
from playwright.sync_api import sync_playwright
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else "build/atlas-mobile").resolve()
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
url=f"http://127.0.0.1:{server.server_port}/central-workspace.html"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":360,"height":800},is_mobile=True,has_touch=True,device_scale_factor=1)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(url)
        page.wait_for_function("!document.querySelector('#search-btn').disabled")
        assert "408" in page.locator("#coverage").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.select_option("#scope","institutions")
        page.fill("#q","Εθνική Τράπεζα")
        page.click("#search-btn")
        page.wait_for_function("document.querySelector('#stop').hidden && document.querySelector('#status').textContent.includes('1/1')")
        assert page.locator("#results article").count()>0
        assert page.locator("#results a").count()>0
        page.click("#tab-analysis")
        slots=page.locator("#slots > div")
        slots.nth(0).locator("select").nth(0).select_option("economy")
        slots.nth(0).get_by_text("Διαθέσιμοι δείκτες").click()
        slots.nth(0).locator("select").nth(1).wait_for()
        page.wait_for_function("document.querySelectorAll('#slots select')[1].options.length>=2")
        slots.nth(0).locator("select").nth(1).select_option("gdppc")
        slots.nth(0).get_by_text("Επιλογή σειράς").click()
        page.wait_for_function("document.querySelectorAll('#slots small')[0].textContent.includes('έτη')")
        slots.nth(1).locator("select").nth(0).select_option("eurostat_fiscal")
        slots.nth(1).get_by_text("Διαθέσιμοι δείκτες").click()
        page.wait_for_function("document.querySelectorAll('#slots select')[3].options.length>0")
        slots.nth(1).get_by_text("Επιλογή σειράς").click()
        page.wait_for_function("document.querySelectorAll('#slots small')[1].textContent.includes('έτη')")
        page.click("#compare")
        assert page.locator("#comparison table tr").count()>1
        assert page.locator("#comparison svg").count()==2
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        result=page.evaluate("""async()=>{const reg=await (await fetch('central-registry.json')).json();const c=reg.collections.find(c=>c.id==='institutions');return await new Promise((resolve,reject)=>{const w=new Worker('central-worker.js');const timer=setTimeout(()=>{w.terminate();reject(Error('worker timeout'))},15000);const seen=[];w.onmessage=({data:m})=>{seen.push(m.type);if(m.type==='done'){clearTimeout(timer);w.terminate();resolve({seen,failed:m.failed,searched:m.searched})}};w.postMessage({id:42,type:'scan',collections:[{...c,blob:'0'.repeat(40)},c],query:'Τράπεζα',options:{}})})}""")
        assert result["failed"]==1 and result["searched"]==1 and "failure" in result["seen"],result
        assert not errors,errors
        print("PASS mobile Chromium 360px: search, comparison, hash rejection, continued scan, no uncaught page errors")
        browser.close()
finally:
    server.shutdown();server.server_close()
