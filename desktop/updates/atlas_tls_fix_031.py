import argparse, ast, os, shutil, socket, subprocess, sys, tempfile
from pathlib import Path

HELPER = '''
def windows_pdf(a,url):
    import os, subprocess, tempfile
    from pathlib import Path
    from urllib.parse import urlsplit
    host='documents1.worldbank.org'
    curl=Path(os.environ['SystemRoot'])/'System32'/'curl.exe'
    if not curl.is_file():raise RuntimeError('Windows curl.exe unavailable')
    with tempfile.TemporaryDirectory(dir=a.DATA) as td:
        out=Path(td)/'report.pdf'
        for _ in range(5):
            u=urlsplit(url)
            if u.scheme!='https' or u.hostname!=host or u.username or u.password or u.port not in (None,443):
                raise ValueError('Unapproved PDF URL or redirect')
            cmd=[str(curl),'--disable','--silent','--show-error','--fail','--proto','=https','--connect-timeout','20','--max-time','90','--max-filesize',str(a.MAX_BYTES),'--output',str(out),'--write-out','%{http_code}\\n%{redirect_url}','--',url]
            r=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=100)
            if r.returncode:raise RuntimeError('Windows HTTPS failed: '+r.stderr.strip()[:500])
            code,_,nxt=r.stdout.partition('\\n')
            if code=='200':
                if out.stat().st_size>a.MAX_BYTES:raise ValueError('PDF too large')
                return out.read_bytes()
            if code not in ('301','302','303','307','308') or not nxt.strip():raise ValueError('Unexpected HTTP status: '+code)
            url=nxt.strip()
        raise ValueError('Too many PDF redirects')
'''
OLD='    with urllib.request.build_opener(SameHost()).open(req,timeout=60) as r:raw=r.read(a.MAX_BYTES+1)'
NEW='''    try:
        with urllib.request.build_opener(SameHost()).open(req,timeout=60) as r:raw=r.read(a.MAX_BYTES+1)
    except urllib.error.URLError as e:
        import ssl
        if os.name!='nt' or host!='documents1.worldbank.org' or not isinstance(e.reason,ssl.SSLCertVerificationError):raise
        raw=windows_pdf(a,url)'''
TEST='''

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
                return subprocess.CompletedProcess(args,0,'200\\n','')
            with patch.dict(os.environ,{'SystemRoot':td}),patch('subprocess.run',side_effect=run):
                self.assertEqual(atlas02.windows_pdf(a,atlas02.PDFS['wb-965'][1]),b'%PDF-fixture')
            with patch.dict(os.environ,{'SystemRoot':td}),patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,'302\\nhttps://evil.example/x','')) as p:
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
'''

def stage(target,root):
    updater=(target/'apply_update.py').read_text(encoding='utf-8-sig')
    files=next(ast.literal_eval(n.value) for n in ast.parse(updater).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FILES' for t in n.targets))
    for name in files:
        src=target/name;dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dest)
    p=root/'atlas02.py';s=p.read_text(encoding='utf-8-sig')
    if s.count(OLD)!=1 or s.count("VERSION='0.3.0'")!=1:raise RuntimeError('Unexpected base version or code')
    p.write_text(s.replace("VERSION='0.3.0'","VERSION='0.3.1'").replace(OLD,NEW)+HELPER,encoding='utf-8')
    p=root/'tests/test_atlas02.py';p.write_text(p.read_text(encoding='utf-8-sig')+TEST,encoding='utf-8')
    (root/'apply_update.py').write_text(updater.replace('0.3.0','0.3.1').replace('upgrade-03-','upgrade-031-'),encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--target',required=True);a=p.parse_args();target=Path(a.target).resolve()
    with socket.socket() as sock:
        sock.settimeout(.5)
        if sock.connect_ex(('127.0.0.1',8765))==0:raise RuntimeError('Stop existing Atlas server first')
    if "VERSION='0.3.1'" in (target/'atlas02.py').read_text(encoding='utf-8-sig'):print('Hotfix already installed');return
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);stage(target,root)
        subprocess.run([sys.executable,str(root/'apply_update.py'),'--target',str(target),'--port','8765'],check=True)
if __name__=='__main__':main()
