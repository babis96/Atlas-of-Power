"""Restore an older SQLite snapshot to a new file, carrying its later review history forward."""
import argparse
from contextlib import closing
from pathlib import Path
import os
import sqlite3
import tempfile

LEDGERS=('identity_review','claim_review')


def readonly(path):
    return sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro',uri=True)


def reconcile(old,current,destination):
    destination=destination.resolve()
    if destination.exists():
        raise FileExistsError(destination)
    fd,name=tempfile.mkstemp(dir=destination.parent,suffix='.sqlite')
    os.close(fd)
    temp=Path(name)
    appended={}
    try:
        with closing(readonly(old)) as original, closing(readonly(current)) as later, closing(sqlite3.connect(temp)) as out:
            original.backup(out)
            out.execute('PRAGMA journal_mode=DELETE')
            out.execute('PRAGMA foreign_keys=ON')
            later.execute('BEGIN')
            with out:
                for table in LEDGERS:
                    schema=lambda db:list(db.execute(f'PRAGMA table_xinfo({table})'))
                    if not schema(out) or schema(out)!=schema(later):
                        raise ValueError(f'Incompatible {table} schema')
                    existing=iter(out.execute(f'SELECT * FROM {table} ORDER BY seq').fetchall())
                    prior=next(existing,None)
                    appended[table]=0
                    for row in later.execute(f'SELECT * FROM {table} ORDER BY seq'):
                        if prior is not None:
                            if prior!=row:
                                raise ValueError(f'Diverging {table} history at sequence {row[0]}')
                            prior=next(existing,None)
                        else:
                            placeholders=','.join('?' for _ in row)
                            out.execute(f'INSERT INTO {table} VALUES({placeholders})',row)
                            appended[table]+=1
                    if prior is not None:
                        raise ValueError(f'Truncated {table} history')
                if out.execute('PRAGMA foreign_key_check').fetchone() or out.execute('PRAGMA quick_check').fetchall()!=[('ok',)]:
                    raise ValueError('Restored database failed integrity checks')
        os.link(temp,destination)
        return appended
    finally:
        temp.unlink(missing_ok=True)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    for arg in ('old','current','destination'):
        args.add_argument(arg,type=Path)
    ns=args.parse_args()
    print(reconcile(ns.old,ns.current,ns.destination))
