"""Reconcile legacy name keys with stored keys in the active knowledge provider snapshot."""
import argparse
from collections import Counter
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from name_candidates import enumerate_candidates
from precheck import digest


def audit(folder):
    profile = json.loads((folder / 'live-source-routes.json').read_bytes())['checks']['profile']
    if not profile['passed']:
        raise ValueError('Unverified knowledge provider')
    inventory = json.loads((folder / 'precheck.json').read_bytes())['databases']
    mentions, = [name for name, info in inventory.items() if 'mention_hit' in info['tables']]
    knowledge, = [name for name in inventory if Path(name).name in profile['databases']]
    uris = []
    fingerprints = {}
    for name in (mentions, knowledge):
        path = (folder / 'backup' / name).resolve()
        fingerprints[name] = digest(path)
        if fingerprints[name] != inventory[name]['backup_sha256']:
            raise ValueError(f'Backup hash differs for {name}')
        uris.append(path.as_uri() + '?mode=ro')
    counts = Counter()
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as tmp:
        temporary = Path(tmp.name)
    try:
        with closing(sqlite3.connect(uris[0], uri=True)) as db:
            db.execute('ATTACH ? AS knowledge', (uris[1],))
            keys = {}
            for key, ident, namespace, external, kind, label in db.execute("""
                WITH names AS (
                    SELECT name_key,entity_id FROM knowledge.adapter_name
                    UNION SELECT name_key,entity_id FROM knowledge.entity_origin
                )
                SELECT n.name_key,e.id,o.namespace,o.external_id,e.kind,e.label FROM names n
                JOIN knowledge.entity e ON e.id=n.entity_id
                LEFT JOIN knowledge.entity_origin o ON o.entity_id=e.id
                ORDER BY n.name_key,e.id"""):
                keys.setdefault(key, []).append(dict(id=ident, namespace=namespace,
                    external_id=external, kind=kind, label=label))
            with temporary.open('w', encoding='utf8') as out:
                for row in enumerate_candidates(db):
                    if row['status'] != 'unmatched':
                        continue
                    candidates = keys.get(row['name_key'], [])
                    counts[len(candidates)] += 1
                    row.update(knowledge_candidates=candidates, backup_hashes=fingerprints)
                    out.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(temporary, folder / 'unmatched-knowledge-candidates.jsonl')
    finally:
        temporary.unlink(missing_ok=True)
    return counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    print(dict(audit(parser.parse_args().folder)))
