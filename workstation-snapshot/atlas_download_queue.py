"""Durable local queue for NLG full documents. Run with --loop or --once."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

import atlas

ROOT = atlas.DATA / 'worker-downloads'
ROOT.mkdir(exist_ok=True)
HOST = 'digitalcollections.nlg.gr'


def trusted(url):
    p = urlsplit(url)
    return p.scheme == 'https' and p.netloc == HOST


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, url):
        if not trusted(url):
            raise ValueError('External redirect requires review')
        return super().redirect_request(req, fp, code, msg, headers, url)


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        for key in ('href','src','data','data-url'):
            value = fields.get(key) or ''
            if re.search(r'\.pdf\b|download|bitstream|getfile',value,re.I) or fields.get('type') == 'application/pdf':
                self.links.append(value)


def acquire(url, directory):
    opener = build_opener(Redirect())
    with opener.open(Request(url,headers={'User-Agent':'Atlas-Workstation/1.0'}),timeout=30) as response:
        prefix = response.read(1024)
        if not prefix.startswith(b'%PDF-'):
            page = prefix + response.read(4_000_001)
            if len(page)>4_000_000:
                raise ValueError('Oversize catalogue page')
            return page
        target = directory / 'document.part'
        size = len(prefix)
        with target.open('wb') as out:
            out.write(prefix)
            while chunk := response.read(1024*1024):
                size += len(chunk)
                if size > 512*1024*1024:
                    raise ValueError('Size exceeds 512 MiB')
                out.write(chunk)
        if response.headers.get('Content-Length') and int(response.headers['Content-Length']) != size:
            raise ValueError('Incomplete HTTP response')
    return target


def fetch(key,url):
    directory = ROOT/key
    directory.mkdir(exist_ok=True)
    file = acquire(url,directory)
    source = url
    if isinstance(file,bytes):
        parser = Links()
        parser.feed(file.decode('utf8','replace'))
        links = list(dict.fromkeys(urljoin(url,s) for s in parser.links))
        for source in [s for s in links if trusted(s)][:5]:
            time.sleep(60)
            file = acquire(source,directory)
            if isinstance(file,Path):
                break
        else:
            raise ValueError('No verified PDF found on item page')
    info = subprocess.run(['pdfinfo',str(file)],capture_output=True,timeout=90,check=True)
    pages = int(re.search(rb'(?m)^Pages:\s*(\d+)',info.stdout)[1])
    with file.open('rb') as stream:
        digest = hashlib.file_digest(stream,'sha256').hexdigest()
        stream.seek(max(0,file.stat().st_size-4096))
        if not pages or b'%%EOF' not in stream.read():
            raise ValueError('Incomplete PDF')
    target = directory/(digest+'.pdf')
    os.replace(file,target)
    return (str(target),source,digest,pages)


def run(mode):
    db = sqlite3.connect(ROOT/'queue.sqlite',timeout=30)
    db.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,url TEXT,state TEXT DEFAULT "pending",due REAL DEFAULT 0,attempts INTEGER DEFAULT 0,error TEXT,path TEXT,source TEXT,sha256 TEXT,pages INTEGER)')
    with atlas.db() as c, db:
        records = c.execute("SELECT source_id,source FROM records WHERE collection='worker:nlg:2104346' ORDER BY source_id!='2104901',source_id")
        db.executemany('INSERT OR IGNORE INTO jobs(id,url) VALUES(?,?)',records)
    if mode=='init':
        print(db.execute('SELECT state,count(*) FROM jobs GROUP BY state').fetchall())
        return
    while True:
        if (ROOT/'parliament-catalogue.json').exists():
            import atlas_parliament_worker
            try:
                atlas_parliament_worker.step()
            except Exception as exc:
                print('Parliament collection',str(exc),flush=True)
        db.execute('BEGIN IMMEDIATE')
        now=time.time()
        row=db.execute("SELECT id,url FROM jobs WHERE state!='done' AND due<=? ORDER BY attempts,rowid LIMIT 1",(now,)).fetchone()
        if row:
            db.execute("UPDATE jobs SET state='active',attempts=attempts+1,due=? WHERE id=?",(now+3600,row[0]))
        db.commit()
        if row:
            try:
                result=fetch(*row)
                db.execute("UPDATE jobs SET state='done',path=?,source=?,sha256=?,pages=?,error=NULL WHERE id=?",(*result,row[0]))
            except Exception as exc:
                db.execute("UPDATE jobs SET state='retry',error=?,due=? WHERE id=?",(str(exc)[:500],time.time()+86400,row[0]))
            db.commit()
        if mode=='once':
            return
        time.sleep(60)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('mode',choices=['init','once','loop'])
    run(args.parse_args().mode)

