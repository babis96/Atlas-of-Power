"""Stream the separately offered official catalogue to temporary disk; publish only statistics."""
import hashlib, json, pathlib, tempfile, time, urllib.request, urllib.parse, zipfile, xml.etree.ElementTree as ET, re, resource
URL='https://library.parliament.gr/Portals/1046/doc/digitalmicrofilms092025.xlsx'
LIMIT=400*1024*1024
X='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def download(path):
    req=urllib.request.Request(URL,headers={'User-Agent':'AtlasOfPower metadata research/1.0'})
    sha=hashlib.sha256(); size=0; start=time.monotonic()
    with urllib.request.urlopen(req,timeout=45) as r, path.open('wb') as out:
        if urllib.parse.urlsplit(r.geturl()).hostname!='library.parliament.gr':raise ValueError('unexpected host')
        expected=int(r.headers.get('Content-Length') or 0)
        if expected>LIMIT:raise ValueError('download size limit')
        while True:
            chunk=r.read(1024*1024)
            if not chunk:break
            size+=len(chunk)
            if size>LIMIT or time.monotonic()-start>420:raise ValueError('download limit')
            sha.update(chunk);out.write(chunk)
    if expected and size!=expected:raise ValueError('incomplete download')
    return {'size_bytes':size,'sha256':sha.hexdigest()}
def row_summary(z,name):
    n=0; nonempty=0; maxcells=0; sample_shape=[]
    with z.open(name) as f:
        parser=ET.iterparse(f,events=('start','end'))
        parent=None
        for event,elem in parser:
            if event=='start' and elem.tag==X+'sheetData':parent=elem
            if event=='end' and elem.tag==X+'row':
                n+=1
                cells=[c for c in elem if c.tag==X+'c' and (c.find(X+'v') is not None or c.find(X+'is') is not None)]
                if cells:nonempty+=1
                maxcells=max(maxcells,len(cells))
                if len(sample_shape)<5 and cells:
                    sample_shape.append({'row':elem.get('r'),'columns':[c.get('r') for c in cells][:40],'cell_types':[c.get('t','n') for c in cells][:40]})
                if parent is not None:parent.remove(elem)
                elem.clear()
    return {'xml_path':name,'rows':n,'nonempty_rows':nonempty,'max_nonempty_cells':maxcells,'first_rows_shape':sample_shape}
def inspect(path):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        if len(infos)>5000 or sum(i.file_size for i in infos)>8*1024**3:raise ValueError('archive expansion safety limit')
        if z.getinfo('xl/workbook.xml').file_size>4*1024*1024:raise ValueError('workbook header too large')
        w=ET.fromstring(z.read('xl/workbook.xml'))
        names=[s.get('name') for s in w.findall('.//'+X+'sheet')]
        sheets=[row_summary(z,n) for n in sorted(z.namelist()) if re.fullmatch(r'xl/worksheets/sheet[0-9]+\.xml',n)]
        return {'sheet_names':names,'sheets':sheets,'uncompressed_bytes':sum(i.file_size for i in infos),'total_nonempty_rows':sum(x['nonempty_rows'] for x in sheets)}
def main():
    out=pathlib.Path(__file__).parent/'catalogue_010';out.mkdir(exist_ok=True)
    result={'source_url':URL,'access_date':'2026-12-06','redistribution':'statistics only; catalogue reuse not established','records_imported':0}
    try:
        with tempfile.TemporaryDirectory() as d:
            path=pathlib.Path(d)/'catalogue.xlsx'
            result.update(download(path));result.update(inspect(path));result['status']='streaming_inspection_pass'
    except Exception as e:result.update(status='failed_or_partial',error=type(e).__name__+': '+str(e)[:250])
    result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    (out/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
