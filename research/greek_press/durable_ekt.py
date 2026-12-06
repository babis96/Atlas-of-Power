"""Durable, metadata-only EKT collection. No images, PDFs, or article text."""
import argparse, hashlib, json, pathlib, sqlite3, tempfile, time, unicodedata, sys
from collections import Counter
import harvest_ekt as h

SETS = ('venizelosdig', 'ELIA', 'EDIK', 'KEINE', 'DigEpiroticStud', 'dig_ASKI', 'Palaiofaliro', 'ASKIrep')
def fold(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.casefold()) if not unicodedata.combining(c)).replace('ς','σ')
def classify(row):
    t = [fold(x) for x in row.get('types', [])]
    codes = {x.rsplit('/',1)[-1] for x in t if x.startswith('http')}
    if codes.intersection({'apokomma','apokomma246'}) or any('press clipping' in x or 'αποκομμ' in x for x in t):
        return 'press_clipping_candidate'
    if 'efhmerida' in codes or any(x in ('newspaper','newspapers','εφημεριδα','εφημεριδεσ') for x in t):
        return 'newspaper_candidate'
    if 'newspaper-part' in codes or any('εφημερ' in x or 'newspaper' in x or 'periodical' in x or 'περιοδικο' in x for x in t):
        return 'other_press_candidate'
    return 'non_press_or_unclassified'
def canonical(row):
    ident=row['id']
    prefix='oai:searchculture.gr:/'
    if ident.startswith(prefix):
        return ident[len(prefix):]
    return None
def encode(row):
    return json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def restore(db, directory, dataset):
    h.init(db)
    if not directory.exists(): return
    state=json.loads((directory/'checkpoint.json').read_text())
    assert state['dataset']==dataset and state['schema_version']==1
    count=0
    with db:
        for path in sorted(directory.glob('*.jsonl')):
            for line in path.read_text(encoding='utf-8').splitlines():
                row=json.loads(line)
                assert row['dataset']==dataset and not row['deleted']
                db.execute('INSERT INTO metadata VALUES (?,?,?)',(dataset,row['id'],encode(row)))
                count+=1
        assert count==state['metadata_count']
        db.execute('INSERT INTO progress VALUES (?,?,?)',(dataset,state['token'],int(state['done'])))
def atomic(path, content):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(content,encoding='utf-8')
    tmp.replace(path)
def export(db, directory, dataset, pages, error=None):
    directory.mkdir(parents=True,exist_ok=True)
    state=db.execute('SELECT token,done FROM progress WHERE dataset=?',(dataset,)).fetchone()
    buckets={}
    classes=Counter()
    for ident, body in db.execute('SELECT id,body FROM metadata WHERE dataset=? ORDER BY id',(dataset,)):
        row=json.loads(body)
        assert row['dataset']==dataset and row['id']==ident and not row['deleted']
        row['press_class']=classify(row)
        row['canonical_provider_key']=canonical(row)
        row['fulltext_stored']=False
        classes[row['press_class']]+=1
        name=hashlib.sha256(ident.encode()).hexdigest()[:2]+'.jsonl'
        buckets.setdefault(name,[]).append(encode(row))
    total=sum(classes.values())
    for name,rows in buckets.items():
        path=directory/name
        contents='\n'.join(rows)+'\n'
        if not path.exists() or path.read_text(encoding='utf-8')!=contents: atomic(path,contents)
    for path in directory.glob('*.jsonl'):
        if path.name not in buckets: path.unlink()
    token,done=state or ('',False)
    summary={'schema_version':1,'dataset':dataset,'metadata_count':total,'classification_counts':dict(sorted(classes.items())),'token':token,'done':bool(done),'last_run_pages':pages,'last_run_error':error}
    atomic(directory/'checkpoint.json',json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    return summary
def one(root,dataset,max_pages,delay):
    directory=root/dataset
    with tempfile.TemporaryDirectory() as tmp, sqlite3.connect(pathlib.Path(tmp)/'harvest.sqlite') as db:
        restore(db,directory,dataset)
        before=db.execute('SELECT count(*) FROM metadata').fetchone()[0]
        pages=0; error=None
        try:
            # One page per transaction, preserve already fetched pages on a later failure.
            for _ in range(max_pages):
                n=h.harvest(db,dataset,1,delay)
                pages+=n
                if not n or db.execute('SELECT done FROM progress WHERE dataset=?',(dataset,)).fetchone()[0]: break
                time.sleep(max(delay,3))
        except Exception as exc:
            error=type(exc).__name__+': '+str(exc)[:300]
        state=export(db,directory,dataset,pages,error)
        result={k:v for k,v in state.items() if k!='token'}
        result['before']=before
        result['net_added']=state['metadata_count']-before
        print('EKT_RESULT '+json.dumps(result,ensure_ascii=False),flush=True)
        return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',required=True,type=pathlib.Path)
    p.add_argument('--plan',required=True,type=pathlib.Path)
    p.add_argument('--metadata-rights-reviewed',action='store_true')
    a=p.parse_args()
    plan=json.loads(a.plan.read_text())
    if not a.metadata_rights_reviewed or not plan or any(k not in SETS or type(v) is not int or not 1<=v<=100 for k,v in plan.items()) or sum(plan.values())>400: p.error('invalid bounded plan or missing rights review')
    results=[one(a.root,k,v,3) for k,v in plan.items()]
    a.root.mkdir(parents=True,exist_ok=True)
    atomic(a.root/'last_run.json',json.dumps({'schema_version':1,'results':results},ensure_ascii=False,indent=2)+'\n')
    if any(x['last_run_error'] for x in results): sys.exit(2)
if __name__=='__main__': main()
