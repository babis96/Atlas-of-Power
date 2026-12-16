"""Import page-level OCR supplied by the Austrian National Library's IIIF manifests."""
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.request import urlopen

import atlas


def page_text(url):
    if not re.fullmatch(r'https://api\.onb\.ac\.at/rest/v1/ie/\w+/file/\w+\?format=text',url):
        raise ValueError('Unexpected OCR endpoint')
    with atlas.db() as c:
        row = c.execute('SELECT sha256 FROM acquisitions WHERE url=? LIMIT 1',(url,)).fetchone()
    if row:
        raw = atlas.read_object(row[0])
        return raw.decode('utf-8-sig'),row[0]
    with urlopen(url,timeout=12) as response:
        if response.headers.get_content_type() != 'text/plain':
            raise ValueError('Expected plain-text OCR')
        raw = response.read(2_000_001)
    if len(raw)>2_000_000 or not raw.decode('utf-8-sig').strip():
        raise ValueError('Invalid OCR')
    sha = atlas.put_object(raw,url)
    time.sleep(1)
    return raw.decode('utf-8-sig'),sha


def import_manifest(path):
    raw = path.read_bytes()
    if not raw.lstrip().startswith(b'{'):
        return False
    manifest = json.loads(raw)
    origin = manifest.get('id','')
    if manifest.get('type')!='Manifest' or not re.fullmatch(r'https://api\.onb\.ac\.at/iiif/presentation/v3/manifest/\w+',origin):
        return False
    sha = hashlib.sha256(raw).hexdigest()
    if sha!=path.stem:
        raise ValueError('Manifest checksum mismatch')
    cid = 'worker:onb:'+sha
    with atlas.db() as c:
        if c.execute("SELECT 1 FROM collections WHERE id=? AND status='indexed'",(cid,)).fetchone():
            return False
    title = next(iter(manifest['label'].values()))[0]
    date = re.search(r'\b(\d{4})-\d\d-\d\d\b',title)
    rows = []
    for n,page in enumerate(manifest['items'],1):
        url = next(link['id'] for link in page['seeAlso'] if link.get('format')=='text/plain')
        excerpt,object_sha = page_text(url)
        rows.append(dict(id=page['id'],kind='press',label=f'{title} · σελ. {n}',year=int(date[1]) if date else None,
                         detail=excerpt,source=url,rights=manifest.get('rights',origin),status='source_ocr',
                         payload=dict(canvas=page['id'],manifest=origin,ocr_sha256=object_sha)))
    if not rows:
        raise ValueError('Empty manifest')
    atlas.put_object(raw,origin)
    (atlas.DATA/"resident-chronology.pending").touch()
    with atlas.db() as c:
        atlas.collection(c,cid,title,'press',len(rows),manifest.get('rights',origin),origin,dict(sha256=sha))
    atlas.insert_records(cid,rows,sha,len(rows))
    return True

