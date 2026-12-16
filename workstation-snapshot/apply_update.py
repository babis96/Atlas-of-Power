"""Install reviewed code only. Never replace the data directory."""
import argparse, datetime, json, os, shutil, socket, sqlite3, subprocess, sys, tempfile
from pathlib import Path
FILES=('atlas.py','atlas02.py','adapt.cjs','Start-Atlas.ps1','README.md','apply_update.py','Update-Atlas.ps1','web/index.html','web/app.js','web/style.css','tests/test_atlas.py','tests/test_atlas02.py','atlas03.py','tests/test_atlas03.py')
SOURCE=Path(__file__).resolve().parent

def install(target,port=8765):
    target=Path(target).resolve()
    if not (target/'atlas.py').is_file() or not (target/'Start-Atlas.ps1').is_file():raise RuntimeError('Existing Atlas installation not found')
    if target==SOURCE:raise RuntimeError('Extract the update into a separate temporary directory')
    with socket.socket() as sock:
        sock.settimeout(.5)
        if sock.connect_ex(('127.0.0.1',port))==0:raise RuntimeError('Stop the existing Atlas server with Ctrl+C before updating')
    data=Path(os.environ.get('ATLAS_DATA',target/'data')).resolve(); data.mkdir(parents=True,exist_ok=True)
    # Validate package in isolation, using temporary database and fixtures only.
    for name in FILES:
        if not (SOURCE/name).is_file():raise RuntimeError('Missing package file: '+name)
    with tempfile.TemporaryDirectory() as testdata:
        env=dict(os.environ,ATLAS_DATA=testdata)
        subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=SOURCE,env=env,check=True)
    b=data/'backups'/('upgrade-031-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'));b.mkdir(parents=True)
    dbfile=data/'atlas.sqlite'
    if dbfile.exists():
        with sqlite3.connect(dbfile,timeout=5) as src,sqlite3.connect(b/'atlas.sqlite') as dst:
            src.backup(dst); check=dst.execute('PRAGMA integrity_check').fetchone()[0]
            if check!='ok':raise RuntimeError('Backup integrity check failed: '+check)
    old=[]
    for name in FILES:
        p=target/name
        if p.is_file():
            saved=b/'code'/name;saved.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,saved);old.append(name)
    (b/'manifest.json').write_text(json.dumps({'previous_files':old,'installed_files':FILES,'version':'0.3.1'},indent=2),encoding='utf-8')
    changed=[]
    try:
        for name in FILES:
            p=target/name;p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.atlas-update-tmp');shutil.copy2(SOURCE/name,tmp);os.replace(tmp,p);changed.append(name)
    except BaseException:
        for name in reversed(changed):
            p=target/name
            if name in old:shutil.copy2(b/'code'/name,p)
            else:p.unlink(missing_ok=True)
        raise
    print('Atlas 0.3.1 installed. Existing data and queue preserved. Backup:',b,flush=True)
    return b
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--target',required=True);p.add_argument('--port',type=int,default=8765);a=p.parse_args();install(a.target,a.port)
