"""Acquire Greek WDI series one at a time from the public source-2 catalogue."""
import json
import os
import re
import time
from urllib.request import urlopen

API = 'https://api.worldbank.org/v2'


def read(url):
    with urlopen(url,timeout=45) as response:
        raw = response.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError('Oversize response')
    return raw,json.loads(raw)


def save(path,data):
    temp = path.with_suffix('.tmp')
    temp.write_bytes(data)
    os.replace(temp,path)


def advance(directory):
    directory.mkdir(exist_ok=True)
    state_path = directory/'cursor.json'
    state = json.loads(state_path.read_bytes()) if state_path.exists() else {'page':1,'index':0,'due':0}
    if time.time()<state['due']:
        return
    state['due'] = time.time()+3600
    save(state_path,json.dumps(state).encode())
    page = state['page']
    catalogue = directory/f'catalogue-{page}.json'
    if not catalogue.exists() or time.time()-catalogue.stat().st_mtime>30*86400:
        raw, response = read(f'{API}/source/2/indicator?format=json&per_page=50&page={page}')
        if len(response)!=2 or not response[1]:
            raise ValueError('Missing indicator list')
        save(catalogue,raw)
    header,indicators = json.loads(catalogue.read_bytes())
    indicator = indicators[state['index']]['id']
    retries = state.setdefault('retries', {})
    turn = state.get('turn', 0)
    overdue = [key for key,entry in retries.items() if entry['due'] <= time.time()]
    retry = min(overdue,key=lambda key: retries[key]['due']) if overdue and turn % 4 == 3 else None
    selected = retry or indicator
    error = None
    try:
        fetch_series(directory,selected)
        retries.pop(selected,None)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        previous = retries.get(selected, {})
        failures = previous.get('failures',0)+1
        retries[selected] = dict(failures=failures, due=time.time()+min(failures,7)*86400,
                                 error=str(exc)[:300])
        error = exc
    state['turn'] = turn+1
    if not retry:
        state['index'] += 1
        if state['index'] >= len(indicators):
            state.update(index=0,page=page+1 if page<int(header['pages']) else 1)
    save(state_path,json.dumps(state).encode())
    if error is not None:
        raise error


def fetch_series(directory,indicator):
    if not re.fullmatch(r'[A-Za-z0-9._-]+',indicator):
        raise ValueError('Unexpected indicator')
    raw,response = read(f'{API}/country/GRC/indicator/{indicator}?format=json&per_page=100&source=2')
    meta,rows = response
    if int(meta['pages'])>1:
        raise ValueError('Partial series')
    if rows and any(r['value'] is not None for r in rows):
        if not all(r['indicator']['id']==indicator and r['countryiso3code']=='GRC' for r in rows):
            raise ValueError('Series mismatch')
        save(directory/f'wdi-gr-{indicator}.json',raw)
