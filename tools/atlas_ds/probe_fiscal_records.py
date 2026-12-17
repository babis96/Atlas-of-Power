"""Verify representative fiscal records over the Workstation HTTP handler on a staged copy."""
import argparse
from collections import Counter
from hashlib import sha256
from http.server import HTTPServer
import json
import os
from pathlib import Path
import sys
import threading
from urllib.request import build_opener, ProxyHandler


def verify(folder):
    stage = (folder / 'route-stage').resolve()
    if not (stage / 'atlas.sqlite').is_file():
        raise ValueError('Restored route staging database required')
    os.environ['ATLAS_DATA'] = str(stage)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'workstation-snapshot'))
    import atlas
    if atlas.DATA != stage:
        raise ValueError('Unexpected Workstation database')
    samples = {}
    strata = Counter()
    with atlas.db() as db:
        for row in db.execute('SELECT pk,source_id,detail FROM records WHERE collection=? ORDER BY pk',
                              ('master:seemhn_fiscal_trade',)):
            _, metric, period = row['source_id'].split(':')
            raw, status, cell = row['detail'].split(' · ')
            key = (metric, status)
            strata[key] += 1
            samples.setdefault(key, (row, period, raw, cell))
    if not samples:
        raise ValueError('No SEEMHN records in staging')
    server = HTTPServer(('127.0.0.1', 0), atlas.Handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    opener = build_opener(ProxyHandler({}))
    checks = []
    try:
        for (metric, status), (row, period, raw, cell) in samples.items():
            with opener.open(f'http://127.0.0.1:{server.server_port}/api/record?id={row["pk"]}',
                             timeout=30) as reply:
                body = json.load(reply)
            obs = body['fiscal_observation']
            value = obs['reported_text'] if status in ('reported_value', 'numeric_zero') else None
            detail = row['detail']
            if not (body['detail'] == detail and obs['status'] == status and obs['metric'] == metric
                    and obs['source_id'] == row['source_id'] and obs['period'] == period
                    and obs['frequency'] == metric[-1] and obs['worksheet_cell'] == cell
                    and raw == obs['reported_text'] + ' ' + obs['unit'] and obs['value'] == value
                    and detail[obs['start_char']:obs['end_char']] == obs['reported_text']
                    and sha256(detail.encode()).hexdigest() == obs['field_sha256']):
                raise ValueError(f'Fiscal endpoint mismatch for {row["source_id"]}')
            checks.append(dict(sample=row['source_id'], status=status, records=strata[metric, status]))
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
    return checks


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt_dir', type=Path)
    folder = parser.parse_args().receipt_dir
    checks = verify(folder)
    (folder / 'fiscal-http.json').write_text(json.dumps(checks, indent=2), encoding='utf8')
    print(len(checks), 'HTTP samples from', sum(c['records'] for c in checks), 'records')
