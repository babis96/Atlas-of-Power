"""Compare installed files with the exact source trees named by the DS contract."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

PINS = {
    'design':'02a97018604e04b1d74cfcf32d47422a5b137d38',
    'workstation':'f4fc60d34eb74634e5e11531b919d76554bdebe8',
    'population':'72ce8903e7c3a1e523781f995db2e6ad77d7579f',
    'sources':'5d71ce40ac8867ccc75265068ee3b011b50e0bf4',
}


def compare(repo,root):
    def git(*args):
        return subprocess.check_output(['git','-c','safe.directory='+repo.as_posix(),'-C',str(repo),*args])
    for name,pin in PINS.items():
        if git('rev-parse',pin+'^{commit}').decode().strip()!=pin:
            raise ValueError('Unverified '+name)
    tree = git('ls-tree','-r','-z',PINS['workstation'],'--','workstation-snapshot')
    expected = {}
    for entry in tree.split(b'\0'):
        if not entry:
            continue
        meta,path = entry.split(b'\t',1)
        rel = Path(path.decode()).relative_to('workstation-snapshot')
        if rel.parts[0] in ('data','qa','graph-v2-backups','runtime-logs'):
            continue
        expected[rel.as_posix()] = meta.split()[2].decode()
    local = {p.relative_to(root).as_posix() for p in root.iterdir() if p.is_file()}
    for folder in ('web','tests'):
        local.update(p.relative_to(root).as_posix() for p in (root/folder).rglob('*')
                     if p.is_file() and '__pycache__' not in p.parts)
    comparison = {}
    for rel in sorted(local|expected.keys()):
        path = root/rel
        blob = None
        if path.is_file():
            content = path.read_bytes()
            blob = hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()
        comparison[rel] = dict(pinned=expected.get(rel), installed=blob, equal=blob==expected.get(rel))
    return dict(pins=PINS,head=git('rev-parse','HEAD').decode().strip(),files=comparison)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('workstation',type=Path)
    args.add_argument('receipt',type=Path)
    ns=args.parse_args()
    report=compare(Path(__file__).resolve().parents[2],ns.workstation.resolve())
    ns.receipt.write_text(json.dumps(report,indent=2),encoding='utf8')
    print(len(report['files']),'files compared;',sum(x['equal'] for x in report['files'].values()),'byte-identical')
