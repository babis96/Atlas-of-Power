import json, tempfile, unittest, threading, urllib.request, urllib.error, shutil, os
from pathlib import Path
import atlas

class AtlasTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.old=atlas.DATA;atlas.DATA=Path(self.temp.name);atlas.init()
    def tearDown(self):
        atlas.DATA=self.old;self.temp.cleanup()
    def seed(self):
        records=[{'id':'one','kind':'financial_observation','date':'1948','subject':'Τράπεζα της Ελλάδος','object':'Βιομηχανία','predicate':'credit','amount':5,'unit':'USD','category':'banking','evidence_status':'reported','source':'https://example.org/a'},{'id':'two','kind':'financial_observation','date':'1949','subject':'Τράπεζα της Ελλάδος','object':'Βιομηχανία','predicate':'credit','amount':8,'unit':'USD','category':'banking','evidence_status':'reported','source':'https://example.org/b'}]
        raw=('<script type="application/json" id="data">'+json.dumps({'rows':records})+'</script>').encode();sha=atlas.put_object(raw,'https://example.org/test')
        rows=atlas.pilot_rows(raw,2,2)
        with atlas.db() as c:atlas.collection(c,'pilot','Test','historical',2,'test','test',{})
        atlas.insert_records('pilot',rows,sha,2);return sha,rows
    def test_hash(self):self.assertEqual(atlas.git_blob(b'hello\n'),'ce013625030ba8dba906f756967f9e9ca394464a')
    def test_acquisition(self):
        sha=atlas.put_object(b'abc','https://example.org/1');self.assertEqual(atlas.read_object(sha),b'abc');self.assertEqual(atlas.put_object(b'abc','https://example.org/2'),sha)
        with atlas.db() as c:self.assertEqual(c.execute('select count(*) from acquisitions').fetchone()[0],2)
    def test_cache(self):
        sha=atlas.put_object(b'abc','https://example.org/cache');self.assertEqual(atlas.acquire('https://raw.githubusercontent.com/test/path',atlas.git_blob(b'abc')),(b'abc',sha))
    def test_hash_rejects_nonapproved_url(self):
        with self.assertRaises(ValueError):atlas.acquire('https://example.org/file')
    def test_search_and_replay(self):
        sha,rows=self.seed();atlas.insert_records('pilot',rows,sha,2)
        self.assertEqual(atlas.query({'q':'τραπεζα βιομηχανια'})['total'],2)
        self.assertEqual(atlas.query({'q':'Τράπεζα','from':'1949','to':'1950'})['total'],1)
        self.assertEqual(atlas.query({'collection':'pilot','kind':'document'})['total'],0)
        self.assertTrue(atlas.verify()['pass'])
    def test_count_rejection_preserves_records(self):
        sha,rows=self.seed()
        with self.assertRaises(ValueError):atlas.insert_records('pilot',rows,sha,3)
        with self.assertRaises(ValueError):atlas.insert_records('pilot',[rows[0],rows[0]],sha,2)
        self.assertEqual(atlas.stats()['pilot'],2)
    def test_pilot_projection(self):
        with self.assertRaises(ValueError):atlas.pilot_rows(b'<script type="application/json" id="data">{"rows":[]}</script>')
    def test_economics(self):
        self.seed();d=atlas.economics();self.assertEqual(len(d),1);self.assertEqual([x['value'] for x in d[0]['points']],[5,8])
    def test_queue_recovery(self):
        with atlas.db() as c:c.execute("update jobs set status='running' where id='pilot'")
        atlas.init()
        with atlas.db() as c:self.assertEqual(c.execute("select status from jobs where id='pilot'").fetchone()[0],'queued')
    def test_backup(self):
        self.seed();self.assertTrue(Path(atlas.backup()).is_file())
    def test_frus(self):
        raw=b'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><div xml:id="d1"><head>Document one</head><dateline><date when="1947-01-03"/></dateline><p>Greek economy</p></div><div xml:id="preface"><p>ignore</p></div></body></text></TEI>'
        r=atlas.frus_rows(raw,'frus1947v05');self.assertEqual(len(r),1);self.assertEqual(r[0]['year'],1947);self.assertIn('Greek economy',r[0]['detail'])
    def test_path(self):
        self.assertEqual(atlas.safe_path('docs/a b.json'),'docs/a%20b.json')
        for p in ['../bad','/bad','docs//bad']:
            with self.assertRaises(ValueError):atlas.safe_path(p)
    @unittest.skipUnless(os.environ.get('ATLAS_NODE') or shutil.which('node'),'Node not installed')
    def test_node_adapter(self):
        core=b'module.exports={parse:JSON.parse,adapt:(c,d)=>d.items.map(x=>({id:c.id+":"+x.id,label:x.title}))};'
        self.assertEqual(atlas.master_rows(core,b'{"items":[{"id":"1","title":"Greek"}]}',{'id':'demo','adapter':'test'}),[{'id':'demo:1','label':'Greek'}])
    def test_http(self):
        self.seed();srv=atlas.ThreadingHTTPServer(('127.0.0.1',0),atlas.Handler);t=threading.Thread(target=srv.serve_forever,daemon=True);t.start();url=f'http://127.0.0.1:{srv.server_port}'
        try:
            with urllib.request.urlopen(url+'/api/stats') as r:self.assertEqual(json.load(r)['pilot'],2)
            with urllib.request.urlopen(url+'/') as r:self.assertIn(b'Workstation',r.read())
            with self.assertRaises(urllib.error.HTTPError) as e:urllib.request.urlopen(urllib.request.Request(url+'/api/pause',data=b'',method='POST'))
            self.assertEqual(e.exception.code,403)
            req=urllib.request.Request(url+'/api/pause',data=b'',method='POST',headers={'X-Atlas-Token':atlas.TOKEN})
            with urllib.request.urlopen(req) as r:self.assertTrue(json.load(r)['ok'])
            self.assertTrue(atlas.stats()['paused'])
        finally:srv.shutdown();srv.server_close();t.join()
if __name__=='__main__':unittest.main()
