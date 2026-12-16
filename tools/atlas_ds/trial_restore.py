"""Exercise rollback on copies of the actual Workstation review provider."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
from restore_reviews import readonly,reconcile


def trial(source):
    with tempfile.TemporaryDirectory() as folder:
        folder=Path(folder)
        old,later,out=[folder/f'{key}.sqlite' for key in ('old','later','out')]
        with closing(readonly(source)) as src,closing(sqlite3.connect(old)) as db:
            src.backup(db)
            db.execute('CREATE VIEW ds_trial_view AS SELECT 1 AS revision')
            db.execute("INSERT INTO claim_review(claim_id,decision,rationale,recorded) SELECT id,'unreviewed','fixture','2000-01-01' FROM claim_ref LIMIT 1")
            db.commit()
            with closing(sqlite3.connect(later)) as live:
                db.backup(live)
        with closing(sqlite3.connect(later)) as live:
            live.execute('PRAGMA foreign_keys=ON')
            live.execute('DROP VIEW ds_trial_view')
            live.execute('CREATE VIEW ds_trial_view AS SELECT 2 AS revision')
            live.execute("INSERT INTO identity_review(a,b,decision,rationale,recorded) SELECT a,b,'uncertain','fixture','2000-01-02' FROM identity_candidate LIMIT 1")
            live.execute("INSERT INTO claim_review(claim_id,decision,rationale,recorded) SELECT id,'contested','fixture','2000-01-02' FROM claim_ref LIMIT 1")
            live.commit()
        counts=reconcile(old,later,out)
        with closing(readonly(out)) as checked,closing(readonly(later)) as live:
            if checked.execute('SELECT revision FROM ds_trial_view').fetchone()!=(1,):
                raise ValueError('Prior view not restored')
            for table,count in counts.items():
                query=f'SELECT * FROM {table} ORDER BY seq'
                if count!=1 or list(checked.execute(query))!=list(live.execute(query)):
                    raise ValueError('Review record mismatch')
        with closing(sqlite3.connect(later)) as db:
            db.execute("UPDATE claim_review SET rationale='diverged' WHERE seq=(SELECT min(seq) FROM claim_review)")
            db.commit()
        rejected=folder/'rejected.sqlite'
        try:
            reconcile(old,later,rejected)
        except ValueError:
            if rejected.exists():
                raise RuntimeError('Partial restore published')
        else:
            raise RuntimeError('Diverging history accepted')
        return dict(appended=counts,restored_view_revision=1,divergence_rejected=True,scope='disposable copies')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('receipt',type=Path)
    args=parser.parse_args()
    result=trial(args.source)
    with args.receipt.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2)
    print(result)
