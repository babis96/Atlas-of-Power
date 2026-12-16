"""Archive installed Worker WDI snapshots and index them as citable Atlas records."""
import hashlib
import json
import os
import time
from pathlib import Path
if __name__ == "__main__":
    from atlas_worker_pagecache import ResidentPages
    resident_pages = ResidentPages()

import atlas
import atlas_history
from atlas_worker_indexes import EvidenceIndexes
from atlas_worker_onb import import_manifest
from atlas_worker_oecd import reconcile
from atlas_worker_discovery import advance

CACHE = Path(os.environ['LOCALAPPDATA'])/'AtlasWorker'/'research-cache'


def import_series(path):
    raw = path.read_bytes()
    header, observations = json.loads(raw)
    if header['pages'] != 1 or len(observations) != header['total']:
        raise ValueError('Partial World Bank response')
    indicator = observations[0]['indicator']['id']
    url = 'https://api.worldbank.org/v2/country/GRC/indicator/'+indicator
    sha = hashlib.sha256(raw).hexdigest()
    cid = 'worker:wdi:'+indicator+':'+sha
    with atlas.db() as db:
        existing = db.execute('select status from collections where id=?',(cid,)).fetchone()
        if existing and existing[0]=='indexed':
            return False
    rows = []
    for item in observations:
        if item['countryiso3code']!='GRC' or item['indicator']['id']!=indicator:
            raise ValueError('Mixed series')
        if item['value'] is None:
            continue
        rows.append(dict(id=item['date'],kind='economic_indicator',label=item['indicator']['value']+' · Ελλάδα · '+item['date'],
                         year=int(item['date']),detail=str(item['value']),source=url,rights='World Bank WDI',status='worker_snapshot',payload=item))
    atlas.put_object(raw,url)
    (atlas.DATA/"resident-chronology.pending").touch()
    with atlas.db() as db:
        atlas.collection(db,cid,'World Bank · '+observations[0]['indicator']['value']+' · '+header['lastupdated'],'economy',len(rows),'World Bank WDI',url,header)
    atlas.insert_records(cid,rows,sha,len(rows))
    return True


def run():
    import msvcrt
    lock = (atlas.DATA/'resident-worker.lock').open('a+b')
    lock.seek(0)
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    # Keep repeatedly consulted source pages available for local provenance checks.
    reader = atlas.db()
    reader.execute('PRAGMA query_only=ON')
    reader.execute('PRAGMA cache_size=-3000')
    indexes = EvidenceIndexes()
    indexes.inspect(atlas.DATA)
    next_sources = 0
    last_key = 0
    while True:
        dirty = atlas.DATA/'resident-chronology.pending'
        discovered = atlas.DATA/"worker-wdi"
        try:
            advance(discovered)
        except Exception as exc:
            print("WDI catalogue",str(exc),flush=True)
        for path in sorted([*CACHE.glob("wdi-gr-*.json"),*discovered.glob("wdi-gr-*.json")]):
            try:
                import_series(path)
            except Exception as exc:
                print(path.name,str(exc),flush=True)
        if time.monotonic() >= next_sources:
            next_sources = time.monotonic()+3600
            for path in (CACHE/"snapshots").glob("*.json"):
                try:
                    import_manifest(path)
                    reconcile(path)
                except Exception as exc:
                    print(path.name,str(exc),flush=True)
        if dirty.exists():
            atlas_history.build(atlas.DATA)
            dirty.unlink()
        counts = indexes.inspect(atlas.DATA)
        # Audit a bounded batch of records against its collection and raw object.
        # Release the read snapshot between batches so writers can checkpoint.
        audit = reader.execute("""
            SELECT r.pk, length(r.payload), o.bytes, r.collection
            FROM records r JOIN collections c ON c.id=r.collection
            LEFT JOIN objects o ON o.sha256=c.object_sha
            WHERE r.pk>? ORDER BY r.pk LIMIT 12000
        """,(last_key,)).fetchall()
        missing = sum(row[1] is None or row[2] is None for row in audit)
        last_key = audit[-1][0] if audit else last_key
        state = atlas.DATA/'resident-audit.json'
        tmp = state.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(time=time.time(),last_key=last_key,
                                       checked=len(audit),missing=missing,index_records=counts,sqlite_cache_used=resident_pages.occupied())),encoding='utf8')
        os.replace(tmp,state)
        time.sleep(2 if audit else 120)


if __name__=='__main__':
    run()








