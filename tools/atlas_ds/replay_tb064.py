"""Replay certified ontology scenarios on an empty copy of the live provider schema."""
import argparse
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

from compare_tb064 import PIN, compare


def replay(archive, receipts):
    crosswalk = compare(archive, receipts)
    root = json.loads((receipts / 'precheck.json').read_bytes())['root']
    provider = Path(root) / crosswalk['provider']
    with closing(sqlite3.connect(provider.as_uri() + '?mode=ro', uri=True)) as db:
        rows = db.execute(
            "SELECT sql FROM sqlite_schema WHERE sql IS NOT NULL "
            "AND name NOT GLOB 'sqlite_*' ORDER BY rowid"
        ).fetchall()
    schema = 'PRAGMA foreign_keys=ON;\n' + ';\n'.join(row[0] for row in rows) + ';\n'
    payload = archive.read_bytes()
    if hashlib.sha256(payload).hexdigest() != PIN:
        raise ValueError('TB064 archive mismatch')
    runs = {}
    with zipfile.ZipFile(io.BytesIO(payload)) as bundle, TemporaryDirectory() as temp:
        folder = Path(temp)
        (folder / 'schema.sql').write_text(schema, encoding='utf8')
        def member(name):
            return bundle.read('atlas_ontology_tb064/' + name)
        (folder / 'historical_case.json').write_bytes(member('historical_case.json'))
        for script, output in [('test_model.py', 'qa.json'),
                               ('test_historical_case.py', 'historical_qa.json')]:
            (folder / script).write_bytes(member(script))
            subprocess.run([sys.executable, '-I', '-X', 'utf8', script], cwd=folder,
                           timeout=60, check=True)
            actual = json.loads((folder / output).read_bytes())
            if actual != json.loads(member(output)):
                raise ValueError(f'{script} produced different results from the certified run')
            runs[script] = actual
    return dict(provider=str(provider), reference_sha256=PIN,
                replay_schema_sha256=hashlib.sha256(schema.encode()).hexdigest(), runs=runs)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('receipts', type=Path)
    args = parser.parse_args()
    result = replay(args.archive, args.receipts)
    (args.receipts / 'tb064-functional.json').write_text(json.dumps(result, indent=2), encoding='utf8')
