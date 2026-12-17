"""Read-only inventory and independently restorable SQLite backups of an Atlas installation."""
from contextlib import closing
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import sys
import time


def physical_memory():
    if os.name == 'nt':
        class MemoryStatus(ctypes.Structure):
            _fields_ = [('length', ctypes.c_uint32), ('load', ctypes.c_uint32)] + [
                (name, ctypes.c_uint64) for name in
                ('total', 'available', 'page_total', 'page_available',
                 'virtual_total', 'virtual_available', 'extended_available')]

        status = MemoryStatus()
        status.length = ctypes.sizeof(status)
        query = ctypes.WinDLL('kernel32', use_last_error=True).GlobalMemoryStatusEx
        query.argtypes = [ctypes.POINTER(MemoryStatus)]
        query.restype = ctypes.c_int
        if not query(ctypes.byref(status)):
            raise ctypes.WinError(ctypes.get_last_error())
        return {'total_bytes': status.total, 'available_bytes': status.available}
    page_size = os.sysconf('SC_PAGE_SIZE')
    return {'total_bytes': page_size * os.sysconf('SC_PHYS_PAGES')}


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def literal(name):
    return "'" + name.replace("'", "''") + "'"


def inventory(db):
    ddl = list(db.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name"))
    tables = {}
    for kind,name,_,sql in ddl:
        if kind != 'table':
            continue
        quoted = literal(name)
        indices = list(db.execute(f'PRAGMA index_list({quoted})'))
        tables[name] = {
            'columns': list(db.execute(f'PRAGMA table_xinfo({quoted})')),
            'foreign_keys': list(db.execute(f'PRAGMA foreign_key_list({quoted})')),
            'indices': indices,
            'index_columns': {index[1]: list(db.execute(
                f'PRAGMA index_xinfo({literal(index[1])})')) for index in indices},
            'rows': db.execute(f'SELECT count(*) FROM {quoted}').fetchone()[0],
        }
    return dict(schema_sha256=hashlib.sha256(json.dumps(ddl,ensure_ascii=False).encode()).hexdigest(),
                ddl=ddl,tables=tables,user_version=db.execute('PRAGMA user_version').fetchone()[0])


def inspect(source, destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    src = sqlite3.connect(source.resolve().as_uri()+'?mode=ro', uri=True,timeout=10)
    try:
        src.execute('PRAGMA query_only=ON')
        src.execute('BEGIN')
        src.execute('SELECT count(*) FROM sqlite_master').fetchone()
        # A savepoint also protects the source if the connection guard regresses.
        src.execute('SAVEPOINT readonly_probe')
        try:
            src.execute('CREATE TABLE main."atlas_precheck_' + os.urandom(16).hex() + '" (id INTEGER)')
        except sqlite3.OperationalError as exc:
            if exc.sqlite_errorcode != sqlite3.SQLITE_READONLY:
                raise
        else:
            raise RuntimeError('Source connection accepted a schema write')
        finally:
            src.execute('ROLLBACK TO readonly_probe')
            src.execute('RELEASE readonly_probe')
        with closing(sqlite3.connect(destination)) as backup:
            src.backup(backup,pages=1024)
        expected = inventory(src)
    finally:
        src.close()
    restore = destination.with_name(destination.name+'.restore')
    shutil.copyfile(destination,restore)
    db = sqlite3.connect(restore.as_uri()+'?mode=ro',uri=True)
    try:
        if db.execute('PRAGMA quick_check').fetchall()!=[('ok',)] or inventory(db)!=expected:
            raise RuntimeError(f'Restore mismatch: {source.name}')
    finally:
        db.close()
    restore.unlink()
    return dict(**expected,backup_sha256=digest(destination),wal_present=Path(str(source)+'-wal').exists(),
                source_mode='ro',write_probe='SQLITE_READONLY',restored=True)


def run(root,output):
    if not (root/'atlas.py').is_file() or not (root/'data').is_dir():
        raise ValueError('Missing workstation root')
    if root==output or root in output.parents:
        raise ValueError('Use a new receipt directory outside the installation')
    files = sorted(p for p in (root/'data').rglob('*.sqlite') if 'backups' not in p.relative_to(root).parts)
    if not files:
        raise ValueError('No databases discovered')
    sizes = [p.stat().st_size for p in files]
    output.mkdir(parents=True,exist_ok=False)
    report = dict(root=str(root),started=time.time(),python=sys.version,sqlite=sqlite3.sqlite_version,
                  platform=platform.platform(),cpu_count=os.cpu_count(),free_bytes=shutil.disk_usage(output).free,
                  databases={},code={})
    receipt = output/'precheck.json'
    def persist():
        tmp=receipt.with_suffix('.tmp')
        tmp.write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
        os.replace(tmp,receipt)
    try:
        report['physical_memory'] = physical_memory()
        if report['free_bytes']<sum(sizes)+max(sizes)+512*1024**2:
            raise OSError('Insufficient space for backup and staging restore')
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE VIRTUAL TABLE probe USING fts5(body)')
        report['fts5']=True
        for p in [*(p for p in root.iterdir() if p.suffix.lower() in {'.py','.ps1','.cjs','.js','.json','.toml'}), *(root/'web').rglob('*'), *(root/'tests').rglob('*.py')]:
            if p.is_file():
                rel=p.relative_to(root)
                target=output/'code'/rel
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(p,target)
                report['code'][rel.as_posix()]=digest(target)
        for source in files:
            rel=source.relative_to(root)
            report['databases'][rel.as_posix()] = inspect(source,output/'backup'/rel)
            persist()
            print('RESTORED',rel,flush=True)
        report['backup_status']='PASS'
    except Exception as exc:
        report.update(backup_status='BLOCKED',error=str(exc))
        raise
    finally:
        persist()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    run(args.root.resolve(),args.output.resolve())


