#!/usr/bin/env python3
"""Diagnostic only: preserve the baseline on experimental rejection, never certify fallback."""
import json,sys,hashlib
from pathlib import Path
BASE='adaptive_ell_grc'
METHODS=('gray_block','isolated_block','region_block')
def choose(scores,method):
    v=scores[method]
    if v.get('guard') is None:return dict(method=BASE,state='out_of_scope_baseline',prediction=scores[BASE]['prediction'])
    if v['guard']['accepted']:return dict(method=method,state='candidate_guard_accepted',prediction=v['prediction'])
    return dict(method=BASE,state='fallback_unverified',prediction=scores[BASE]['prediction'])
def norm(s):
    import unicodedata
    return ' '.join(unicodedata.normalize('NFC',s).split())
def ed(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1):q.append(min(q[-1]+1,p[j]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
def metrics(a,b):
    a,b=norm(a),norm(b);return dict(chars=len(a),edits=ed(a,b),words=len(a.split()),word_edits=ed(a.split(),b.split()))
def main(folder,out):
    base=Path(folder);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    ref=Path('docs/atlas-05/tb048-ocr-frozen-split.json');refs={r['id']:r for r in json.loads(ref.read_bytes())['samples']}
    # Selection is independent of references, scores and confidence thresholds.
    f={BASE:{'prediction':'ΑΒΓ'},'gray_block':{'prediction':'ΑΒ','guard':{'accepted':False}}}
    assert choose(f,'gray_block')==dict(method=BASE,state='fallback_unverified',prediction='ΑΒΓ')
    f['gray_block']['guard']['accepted']=True;assert choose(f,'gray_block')['method']=='gray_block'
    f['gray_block']['guard']=None;assert choose(f,'gray_block')['state']=='out_of_scope_baseline'
    policy=dict(state='archived_diagnostic_regression_only',production_switch=False,fitted=False,rule='Accept unchanged candidate only if original guard accepted; otherwise preserve unverified baseline separately from certification; no guard threshold changes.',reference_sha256=hashlib.sha256(ref.read_bytes()).hexdigest())
    (out/'policy.json').write_text(json.dumps(policy,indent=2))
    for split in ('calibration','holdout'):
        d=json.loads((base/(split+'.json')).read_bytes());rows=[]
        for r in d['rows']:
            assert r['split']==split
            for m in METHODS:
                q=choose(r['scores'],m);a=refs[r['id']]['reference'];q.update(id=r['id'],kind=r['kind'],candidate=m,metrics=metrics(a,q['prediction']))
                # Reuse frozen reference only to measure diagnostic cost; verify exact equality with archived chosen prediction metrics.
                assert q['metrics']=={k:r['scores'][q['method']]['metrics'][k] for k in q['metrics']}
                rows.append(q)
        summary=[]
        for k in sorted({r['kind'] for r in rows}):
            for m in METHODS:
                rr=[r for r in rows if r['kind']==k and r['candidate']==m];total={key:sum(r['metrics'][key] for r in rr) for key in ('chars','edits','words','word_edits')}
                summary.append(dict(kind=k,method=m,samples=len(rr),candidate_accepted=sum(r['state']=='candidate_guard_accepted' for r in rr),fallback_unverified=sum(r['state']=='fallback_unverified' for r in rr),baseline_out_of_scope=sum(r['state']=='out_of_scope_baseline' for r in rr),**total,cer=total['edits']/total['chars'],wer=total['word_edits']/total['words']))
        (out/(split+'.json')).write_text(json.dumps(dict(rows=rows,summary=summary),ensure_ascii=False,indent=2))
        print('TB050_'+split.upper(),json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main(*sys.argv[1:])
