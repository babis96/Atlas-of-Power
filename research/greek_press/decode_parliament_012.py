"""Read XLSX shared strings on disk; export only header and aggregate diagnostics."""
import collections, json, pathlib, re, resource, sqlite3, tempfile, zipfile, xml.etree.ElementTree as ET
import stream_parliament_010 as old
X=old.X
def shared(z,db):
    db.execute('create table strings (id integer primary key, val text)')
    if 'xl/sharedStrings.xml' not in z.namelist():return 0
    batch=[];i=0
    with z.open('xl/sharedStrings.xml') as f:
        root=None
        for event,e in ET.iterparse(f,events=('start','end')):
            if root is None:root=e
            if event=='end' and e.tag==X+'si':
                val=''.join(t.text or '' for t in e.iter(X+'t'))
                batch.append((i,val));i+=1
                if len(batch)>=1000:db.executemany('insert into strings values (?,?)',batch);batch.clear()
                root.remove(e);e.clear()
    if batch:db.executemany('insert into strings values (?,?)',batch)
    db.commit();return i
def decode(c,db):
    v=c.findtext(X+'v')
    if c.get('t')=='s':
        if v is None:return ''
        r=db.execute('select val from strings where id=?',(int(v),)).fetchone()
        if r is None:raise ValueError('missing shared string')
        return r[0]
    if c.get('t')=='inlineStr':return ''.join(t.text or '' for t in c.iter(X+'t'))
    return v or ''
def sheet(z,name,db,header_row=False):
    counts=collections.Counter();kinds=collections.defaultdict(collections.Counter);n=0;headers={};nonempty=0;missing=0
    with z.open(name) as f:
        parent=None
        for event,e in ET.iterparse(f,events=('start','end')):
            if event=='start' and e.tag==X+'sheetData':parent=e
            if event!='end' or e.tag!=X+'row':continue
            n+=1;occupied=False
            for c in e:
                if c.tag!=X+'c':continue
                col=re.sub(r'[^A-Z]','',c.get('r',''))
                try:val=decode(c,db)
                except ValueError:missing+=1;continue
                if not val.strip():continue
                occupied=True;counts[col]+=1
                if header_row and n==1:headers[col]=val[:200]
                kinds[col]['formula' if c.find(X+'f') is not None else 'numeric' if c.get('t','n')=='n' else 'text']+=1
            nonempty+=int(occupied)
            if parent is not None:parent.remove(e)
            e.clear()
    return {'path':name,'rows':n,'decoded_nonempty_rows':nonempty,'column_nonempty_counts':dict(counts),'column_cell_kinds':{k:dict(v) for k,v in kinds.items()},'first_row_headers':headers,'unresolved_shared_strings':missing}
def inspect(path,dbpath):
    with zipfile.ZipFile(path) as z, sqlite3.connect(dbpath) as db:
        if sum(x.file_size for x in z.infolist())>8*1024**3:raise ValueError('expansion limit')
        n=shared(z,db)
        sheets=[sheet(z,name,db,name=='xl/worksheets/sheet1.xml') for name in sorted(z.namelist()) if re.fullmatch(r'xl/worksheets/sheet[0-9]+\.xml',name)]
        return {'shared_strings':n,'sheets':sheets,'decoded_total_rows':sum(s['decoded_nonempty_rows'] for s in sheets)}
def main():
    out=pathlib.Path(__file__).parent/'catalogue_012';out.mkdir(exist_ok=True)
    result={'source_url':old.URL,'rights':'header and statistics only; bulk redistribution not established','records_imported':0}
    try:
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'catalogue.xlsx'
            result.update(old.download(p));result.update(inspect(p,pathlib.Path(d)/'strings.sqlite'));result['status']='decoded'
    except Exception as e:result.update(status='failed_or_partial',error=type(e).__name__+': '+str(e)[:250])
    result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
