import json,tempfile,unittest,sqlite3,socket,threading,urllib.request,urllib.error
from pathlib import Path
from unittest.mock import patch
import atlas,atlas02,apply_update

class Atlas02Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.old=atlas.DATA;atlas.DATA=Path(self.tmp.name);atlas.init()
    def tearDown(self):atlas.DATA=self.old;self.tmp.cleanup()
    def test_migration_preserves_queue(self):
        with atlas.db() as c:
            c.execute("UPDATE meta SET value='1' WHERE key='schema'");c.execute("UPDATE jobs SET status='done' WHERE id='pilot'")
        atlas.init()
        with atlas.db() as c:
            self.assertEqual(c.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0],'2');self.assertEqual(c.execute("SELECT status FROM jobs WHERE id='pilot'").fetchone()[0],'done')
    def test_library_and_audit(self):
        sha=atlas.put_object(b'abc','https://example.org/source')
        self.assertEqual(atlas02.library(atlas,{'q':'source'})['total'],1)
        self.assertEqual(atlas02.library(atlas,{'q':'%'})['total'],0)
        self.assertEqual(atlas02.object_info(atlas,sha)['object']['bytes'],3)
        self.assertTrue(atlas02.audit_objects(atlas)['pass'])
        (atlas.DATA/'objects'/sha[:2]/sha).write_bytes(b'bad')
        self.assertFalse(atlas02.audit_objects(atlas)['pass'])
    def test_notes(self):
        n=atlas02.save_note(atlas,{'title':'Έρευνα','body':'Περιεχόμενο'});self.assertEqual(atlas02.notes(atlas)[0]['id'],n)
        with self.assertRaises(ValueError):atlas02.save_note(atlas,{'title':'x','body':'y','collection':'pilot','source_id':'missing'})
    def test_claim_filter(self):
        sha=atlas.put_object(b'abc','https://example.org/source')
        with atlas.db() as c:atlas.collection(c,'pilot','Pilot','historical',2,'test','test',{})
        rows=[{'id':str(i),'kind':'relation','label':'Test','year':y,'payload':{'id':str(i),'subject':'Τράπεζα','object':'Βιομηχανία','predicate':'loan'}} for i,y in enumerate([1948,None])]
        atlas.insert_records('pilot',rows,sha,2)
        self.assertEqual(atlas02.claims(atlas,{'q':'τραπεζα'})['total'],2)
        self.assertEqual(atlas02.claims(atlas,{'from':'1948','to':'1950'})['total'],1)
    def test_pdf_cache_no_network(self):
        key='wb-db32a';sha=atlas.put_object(b'%PDF-fixture',atlas02.PDFS[key][1])
        with atlas.db() as c:c.execute('INSERT INTO library_documents VALUES(?,?,?,?,?,?)',(key,'test',atlas02.PDFS[key][1],sha,'test',atlas.now()))
        with patch('urllib.request.build_opener',side_effect=AssertionError('unexpected network')):atlas02.get_pdf(atlas,key)
    def test_updater_refuses_running_port(self):
        with tempfile.TemporaryDirectory() as p,socket.socket() as s:
            t=Path(p);(t/'atlas.py').touch();(t/'Start-Atlas.ps1').touch();s.bind(('127.0.0.1',0));s.listen()
            with self.assertRaisesRegex(RuntimeError,'Stop'):apply_update.install(t,s.getsockname()[1])
    def test_http_new_routes(self):
        srv=atlas.ThreadingHTTPServer(('127.0.0.1',0),atlas.Handler);t=threading.Thread(target=srv.serve_forever,daemon=True);t.start();url=f'http://127.0.0.1:{srv.server_port}'
        try:
            for path in ['library','notes','claims','object-qa']:
                with urllib.request.urlopen(url+'/api/'+path) as r:self.assertEqual(r.status,200)
            req=urllib.request.Request(url+'/api/note',data=b'{"title":"test","body":"test"}',headers={'X-Atlas-Token':atlas.TOKEN},method='POST')
            with urllib.request.urlopen(req) as r:self.assertTrue(json.load(r)['id'])
        finally:srv.shutdown();srv.server_close();t.join()


class AtlasTLSFixTest(unittest.TestCase):
    def test_windows_pdf_https_and_redirect(self):
        import os,subprocess
        from types import SimpleNamespace
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);curl=base/'System32'/'curl.exe';curl.parent.mkdir();curl.touch()
            a=SimpleNamespace(DATA=base,MAX_BYTES=1000)
            def run(args,**kw):
                self.assertIn('--disable',args);self.assertNotIn('--insecure',args);self.assertNotIn('--location',args)
                self.assertEqual(args[args.index('--proto')+1],'=https')
                Path(args[args.index('--output')+1]).write_bytes(b'%PDF-fixture')
                return subprocess.CompletedProcess(args,0,'200\n','')
            with patch.dict(os.environ,{'SystemRoot':td}),patch('subprocess.run',side_effect=run):
                self.assertEqual(atlas02.windows_pdf(a,atlas02.PDFS['wb-965'][1]),b'%PDF-fixture')
            with patch.dict(os.environ,{'SystemRoot':td}),patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,'302\nhttps://evil.example/x','')) as p:
                with self.assertRaisesRegex(ValueError,'Unapproved'):atlas02.windows_pdf(a,atlas02.PDFS['wb-965'][1])
                self.assertEqual(p.call_count,1)
    def test_windows_pdf_keeps_tls_failure(self):
        import os,subprocess
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as td:
            base=Path(td);curl=base/'System32'/'curl.exe';curl.parent.mkdir();curl.touch()
            a=SimpleNamespace(DATA=base,MAX_BYTES=1000)
            with patch.dict(os.environ,{'SystemRoot':td}),patch('subprocess.run',return_value=subprocess.CompletedProcess([],60,'','certificate error')):
                with self.assertRaisesRegex(RuntimeError,'certificate error'):atlas02.windows_pdf(a,atlas02.PDFS['wb-965'][1])
