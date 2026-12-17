"""Verify the frozen precheck backups against their manifest and SQLite integrity rules."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import time

from precheck import digest


def verify(folder):
    manifest = json.loads((folder / 'precheck.json').read_bytes())
    if manifest.get('backup_status') != 'PASS' or not manifest['databases']:
        raise ValueError('A successful non-empty backup manifest is required')
    root = (folder / 'backup').resolve()
    results = {}
    for name, metadata in manifest['databases'].items():
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            raise ValueError('Backup path outside receipt directory')
        started = time.monotonic()
        row = {}
        try:
            row['sha256'] = digest(path)
            if row['sha256'] != metadata['backup_sha256']:
                raise ValueError('Backup digest differs from the frozen manifest')
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
                row['integrity_check'] = [r[0] for r in db.execute('PRAGMA integrity_check')]
            row['passed'] = row['integrity_check'] == ['ok']
        except (OSError, sqlite3.Error, ValueError) as exc:
            row.update(passed=False, error=str(exc))
        row['seconds'] = round(time.monotonic() - started, 3)
        results[name] = row
        print(name, row['passed'], flush=True)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt_dir', type=Path)
    folder = parser.parse_args().receipt_dir
    results = verify(folder)
    target = folder / 'backup-integrity.json'
    temporary = target.with_suffix('.tmp')
    temporary.write_text(json.dumps(results, indent=2), encoding='utf8')
    os.replace(temporary, target)
    raise SystemExit(0 if all(row['passed'] for row in results.values()) else 1)
