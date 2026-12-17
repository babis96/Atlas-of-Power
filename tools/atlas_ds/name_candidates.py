"""Enumerate observed name keys and their competing IDs in a frozen Atlas register."""
import argparse
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from precheck import digest


def enumerate_candidates(db):
    candidates = {}
    for key, namespace, ident, kind, label in db.execute(
        'SELECT name_key,namespace,id,kind,label FROM known_entity ORDER BY name_key,namespace,id'
    ):
        candidates.setdefault(key, []).append(dict(namespace=namespace, id=ident, kind=kind, label=label))
    for key, text, explicit, records in db.execute("""
        SELECT name_key, SUM(channel='text'), SUM(channel='explicit'), COUNT(DISTINCT pk)
        FROM mention_hit GROUP BY name_key ORDER BY name_key
    """):
        matches = candidates.get(key, [])
        status = 'multiple_candidates' if len(matches) > 1 else 'single_candidate' if matches else 'unmatched'
        yield dict(name_key=key, text_hits=text, explicit_hits=explicit, records=records,
                   status=status, candidates=matches)


def audit(folder):
    inventory = json.loads((folder / 'precheck.json').read_bytes())['databases']
    name, = [name for name, info in inventory.items() if 'mention_hit' in info['tables']]
    path = (folder / 'backup' / name).resolve()
    fingerprint = digest(path)
    if fingerprint != inventory[name]['backup_sha256']:
        raise ValueError('Mention database differs from its manifest')
    counts = Counter()
    total = 0
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
            with temporary.open('w', encoding='utf8') as out:
                for row in enumerate_candidates(db):
                    counts[row['status']] += 1
                    total += row['text_hits'] + row['explicit_hits']
                    out.write(json.dumps(dict(row, database_sha256=fingerprint), ensure_ascii=False) + '\n')
            if total != db.execute('SELECT count(*) FROM mention_hit').fetchone()[0]:
                raise ValueError('Mention hit totals differ')
        os.replace(temporary, folder / 'legacy-name-candidates.jsonl')
    finally:
        temporary.unlink(missing_ok=True)
    return total, counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    print(audit(parser.parse_args().folder))
