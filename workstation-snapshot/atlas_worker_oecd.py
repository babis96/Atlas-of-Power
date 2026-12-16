"""Reconcile the installed Worker's Greek GDP snapshot with Atlas national accounts."""
import csv
from decimal import Decimal
import hashlib
import io
import re

import atlas

SOURCE = ('https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE1_EXPENDITURE,2.0/'
          'A.GRC.S1..B1GQ....XDC.V..?startPeriod=2000&endPeriod=2024&dimensionAtObservation=AllDimensions&format=csvfile')
DIMENSIONS = dict(FREQ='A',REF_AREA='GRC',SECTOR='S1',COUNTERPART_SECTOR='S1',TRANSACTION='B1GQ',
                  UNIT_MEASURE='XDC',PRICE_BASE='V',TRANSFORMATION='N',UNIT_MULT='6',CURRENCY='EUR',
                  INSTR_ASSET='_Z',ACTIVITY='_Z',EXPENDITURE='_Z',TABLE_IDENTIFIER='T0102')
BASE = 'master:oecd_national_accounts'


def reconcile(path):
    raw = path.read_bytes()
    if not raw.startswith(b'DATAFLOW,FREQ,REF_AREA,'):
        return False
    rows = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    if not rows or rows[0]['DATAFLOW']!='OECD.SDD.NAD:DSD_NAMAIN10@DF_TABLE1_EXPENDITURE(2.0)':
        return False
    sha = hashlib.sha256(raw).hexdigest()
    if sha!=path.stem:
        raise ValueError('OECD snapshot checksum mismatch')
    cid = 'worker:oecd:gdp-check:'+sha
    checks = []
    with atlas.db() as c:
        if c.execute("SELECT 1 FROM collections WHERE id=? AND status='indexed'",(cid,)).fetchone():
            return False
        for obs in rows:
            if any(obs[k]!=v for k,v in DIMENSIONS.items()) or obs['DATAFLOW']!=rows[0]['DATAFLOW']:
                raise ValueError('Unexpected OECD dimensions')
            year = int(obs['TIME_PERIOD'])
            key = f'oecd_national_accounts:B1GQ:{year}'
            ref = c.execute('SELECT detail FROM records WHERE collection=? AND source_id=?',(BASE,key)).fetchone()
            match = re.match(r'^(-?[0-9.]+) million EUR, current prices',ref[0]) if ref else None
            value = Decimal(obs['OBS_VALUE'])
            if not value.is_finite():
                raise ValueError('Invalid OECD value')
            status = 'unmatched' if not match else 'equal' if value==Decimal(match[1]) else 'different'
            checks.append(dict(year=year,record=key,source_value=str(value),atlas_value=match[1] if match else None,status=status))
    if sorted(x['year'] for x in checks)!=list(range(2000,2025)):
        raise ValueError('Incomplete series')
    equal = sum(x['status']=='equal' for x in checks)
    title = 'ΟΟΣΑ · Έλεγχος ελληνικού ΑΕΠ 2000–2024'
    detail = f'{equal} από 25 ετήσιες τιμές συμφωνούν. Μονάδα: εκατομμύρια ευρώ σε τρέχουσες τιμές.'
    row = dict(id='B1GQ',kind='source_comparison',label=title,detail=detail,source=SOURCE,status='compared',
               rights='OECD',payload=dict(comparison_collection=BASE,checks=checks,source_sha256=sha))
    atlas.put_object(raw,SOURCE)
    marker = atlas.DATA/'resident-chronology.pending'
    marker.touch()
    with atlas.db() as c:
        atlas.collection(c,cid,title,'economy',1,'OECD',SOURCE,dict(source_sha256=sha))
    atlas.insert_records(cid,[row],sha,1)
    marker.touch()
    return True
