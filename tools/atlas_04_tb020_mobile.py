#!/usr/bin/env python3
"""Real browser worker transfer/fallback audit. Server-side throttling, not physical Android."""
import functools,gzip,json,threading,time
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
ROOT=Path("docs").resolve()
MODE="normal"
EVENTS=[]
RATE=200000 # bytes/sec, approximately 1.6 Mbit/s
LATENCY=.12
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        path=urlsplit(self.path).path
        if not path.startswith("/") or ".." in path.split("/"):
            self.send_error(400);return
        file=ROOT/path.lstrip("/")
        if not file.is_file():
            if file.is_dir():return super().do_GET()
            self.send_error(404);return
        raw=file.read_bytes()
        if path.endswith("/search-prefilter.json"):
            if MODE=="missing":self.send_error(404);return
            if MODE in ("stale","stale_blob","malformed"):
                d=json.loads(raw)
                if MODE=="stale":d["coreSha"]="0"*64
                elif MODE=="stale_blob":
                    for v in d["collections"].values():v["blob"]="0"*40
                else:
                    for v in d["collections"].values():v["hex"]="invalid"
                raw=json.dumps(d).encode()
        # A server-side mobile-link model applied to all worker data/JS requests.
        encoded=gzip.compress(raw,mtime=0) if file.suffix in (".json",".js",".html") else raw
        mime=self.guess_type(str(file))
        time.sleep(LATENCY)
        self.send_response(200);self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(encoded)))
        self.send_header("Cache-Control","no-store")
        if encoded is not raw:self.send_header("Content-Encoding","gzip")
        self.end_headers()
        try:
            for i in range(0,len(encoded),16384):
                chunk=encoded[i:i+16384];self.wfile.write(chunk);self.wfile.flush();time.sleep(len(chunk)/RATE)
        except (BrokenPipeError,ConnectionResetError):pass
        EVENTS.append({"path":path,"raw":len(raw),"wire":len(encoded)})
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Handler,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":320,"height":700},is_mobile=True)
        page.goto(f"http://127.0.0.1:{server.server_port}/atlas-02/")
        js="""async ({full})=>{
          const r=await(await fetch('collections.json')).json(),w=new Worker('search-worker.js');
          const chosen=full?r.collections:r.collections.filter(c=>['economy','institutions','eie','history_nodes'].includes(c.id));
          const qs=full?['NE.TRD.GNFS.ZS','NE.TRD.GNFS.ZS']:['ΑΕΠ','zzzz-no-match','βουλευτης'];
          let id=0,out=[];
          try{for(const q of qs){let total=0,skips=0,ids=[],peakRows=0,peakChars=0,peakCollections=0;const start=performance.now();
            for(const c of chosen){const x=await new Promise((resolve,reject)=>{w.onmessage=e=>resolve(e.data);w.onerror=reject;w.postMessage({id:++id,collection:c,query:q,options:{limit:30}})});
              if(x.error)throw Error(x.error);
              if(x.cache.rows>24000||x.cache.collections>4||x.cache.indexChars>4000000)throw Error('cache bounds');
              total+=x.page.total;if(x.prefilterSkipped)skips++;ids.push(...x.page.results.map(v=>v.id));
              peakRows=Math.max(peakRows,x.cache.rows);peakChars=Math.max(peakChars,x.cache.indexChars);peakCollections=Math.max(peakCollections,x.cache.collections);
            }out.push({q,total,ids,skips,ms:Math.round(performance.now()-start),peakRows,peakChars,peakCollections});
          }return out}finally{w.terminate()}
        }"""
        def run(mode,full=False):
            global MODE
            MODE=mode;EVENTS.clear()
            results=page.evaluate(js,{"full":full})
            return {"results":results,"requests":len(EVENTS),"wire_bytes":sum(x["wire"] for x in EVENTS),"filter":next((x for x in EVENTS if x["path"].endswith("/search-prefilter.json")),None)}
        normal=run("normal");fallback={}
        for mode in ("missing","stale","stale_blob","malformed"):
            d=run(mode);fallback[mode]=d
            assert [(x["total"],x["ids"]) for x in d["results"]]==[(x["total"],x["ids"]) for x in normal["results"]],mode
            assert all(x["skips"]==0 for x in d["results"]),mode
        assert normal["results"][1]["skips"]>0
        mobile=run("normal",True)
        assert mobile["results"][0]["total"]>0
        assert mobile["results"][0]["ids"]==mobile["results"][1]["ids"]
        assert mobile["results"][0]["skips"]>0
        browser.close()
        result={"model":{"bytes_per_second":RATE,"per_request_latency_ms":120,"gzip":True,"cache_control":"no-store","scope":"local HTTP server throttling, not end-to-end cellular or physical device RAM"},"normal":normal,"fallback":fallback,"full_mobile":mobile}
        for d in [normal,*fallback.values(),mobile]:
            for x in d["results"]:x.pop("ids")
        Path("staged").mkdir(exist_ok=True)
        Path("staged/tb020-mobile.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
        print("TB020_MOBILE_FALLBACK_PASS",json.dumps(result,ensure_ascii=False))
finally:server.shutdown();server.server_close()
