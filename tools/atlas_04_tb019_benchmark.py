#!/usr/bin/env python3
"""Compare baseline and candidate real Chromium workers on the published corpus."""
import functools,json,threading
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory="docs"))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":320,"height":700},is_mobile=True)
        page.goto(f"http://127.0.0.1:{server.server_port}/atlas-02/")
        result=page.evaluate("""async()=>{
          const reg=await(await fetch('collections.json')).json();
          const cases=[
            ['NE.TRD.GNFS.ZS',{}],['NE.TRD.GNFS.ZS',{}],
            ['Εθνικη Τραπεζα',{}],['BA:317',{from:2020,to:2025}],
            ['unreliable_value',{status:'unreliable_value'}],['zzzz-no-match',{}],
            ['AA',{from:1951,to:1951}]
          ];
          async function run(file){
            const w=new Worker(file),out=[];let id=0;
            try{
              for(const [q,opts] of cases){
                const start=performance.now(),results=[];let total=0,skips=0,peakRows=0,peakChars=0,peakCollections=0;
                for(const c of reg.collections){
                  const x=await new Promise((resolve,reject)=>{w.onmessage=e=>resolve(e.data);w.onerror=reject;w.postMessage({id:++id,collection:c,query:q,options:{...opts,limit:30}})});
                  if(x.error)throw Error(c.id+': '+x.error);
                  if(x.cache.rows>24000||x.cache.collections>4||x.cache.indexChars>4000000)throw Error('cache bounds');
                  peakRows=Math.max(peakRows,x.cache.rows);peakChars=Math.max(peakChars,x.cache.indexChars);peakCollections=Math.max(peakCollections,x.cache.collections);
                  if(x.prefilterSkipped)skips++;
                  total+=x.page.total;if(x.page.total)results.push([c.id,x.page.total,x.page.results.map(r=>r.id)]);
                }
                out.push({q,opts,total,results,skips,ms:Math.round(performance.now()-start),peakRows,peakChars,peakCollections});
              }
              return out;
            }finally{w.terminate()}
          }
          const baseline=await run('search-worker-baseline.js'),candidate=await run('search-worker.js');
          for(let i=0;i<baseline.length;i++){
            if(JSON.stringify(baseline[i].results)!==JSON.stringify(candidate[i].results)||baseline[i].total!==candidate[i].total)throw Error('parity '+i);
            delete baseline[i].results;delete candidate[i].results;
          }
          return {rows:reg.collections.reduce((n,c)=>n+c.count,0),collections:reg.collections.length,baseline,candidate,scope:'Real Chromium workers, local HTTP, 320px viewport, same browser; second identical query warm; cache counters not physical Android RAM'};
        }""")
        assert result["rows"]>=493751
        assert result["candidate"][0]["skips"]>0
        assert result["candidate"][5]["skips"]>0
        # Gate on aggregate speed and both identical selective query runs.
        assert sum(x["ms"] for x in result["candidate"])<sum(x["ms"] for x in result["baseline"]),result
        assert result["candidate"][0]["ms"]<result["baseline"][0]["ms"],result
        assert result["candidate"][1]["ms"]<result["baseline"][1]["ms"],result
        browser.close()
        Path("staged").mkdir(exist_ok=True)
        Path("staged/tb019-search-benchmark.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
        print("TB019_CHROMIUM_PARITY_PASS",json.dumps(result,ensure_ascii=False))
finally:server.shutdown();server.server_close()
