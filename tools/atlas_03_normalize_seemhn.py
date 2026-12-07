#!/usr/bin/env python3
"""Normalize exact SEEMHN artifact; directly coded fiscal, accounts and trade series only."""
import argparse, calendar, hashlib, json, math, pathlib, re
WORKBOOK_SHA='448c742483a65bbd9a4be1fc666c345e2ca695b4ed25519b5daf1585db27b903'
CELLS_SHA='84b7ed936474a97dcc305ea1489ce6684b068d886085dc4f1afbc4bf609c5552'
RUN=47765084602
ARTIFACT=16036215587
SOURCE='https://www.nbs.rs/en/drugi-nivo-navigacije/publikacije-i-istrazivanja/seemhn/seemhn-dctf/seemhn-dctf-download/'
ATTR='SEEMHN 2014, Bank of Greece, Bulgarian National Bank, National Bank of Romania, Oesterreichische Nationalbank; Greek chapter Sophia Lazaretou; reformatted by Atlas of Power'
RIGHTS='Non-commercial educational and scientific reproduction with acknowledgement; not a blanket open licence'
CODES={'GR4'+c+'_A' for c in 'ABCDEFGHI'}|{'GR6'+c+'_A' for c in 'ABCDEFG'}|{'GR6E_M','GR6F_M'}
LABELS=dict(zip(['GR4'+c+'_A' for c in 'ABCDEFGHI']+['GR6'+c+'_A' for c in 'ABCDEFG']+['GR6E_M','GR6F_M'],['Δημόσια έσοδα','Συνολικοί φόροι','Άμεσοι φόροι','Έμμεσοι φόροι','Κρατικές δαπάνες','Πληρωμές τόκων','Αμυντικές δαπάνες','Απαιτήσεις έναντι του Δημοσίου','Απαιτήσεις έναντι του Δημοσίου ως ποσοστό ενεργητικού','ΑΕΠ','ΑΕΠ σε σταθερές τιμές 1914','Αποπληθωριστής ΑΕΠ','Πραγματικό κατά κεφαλήν ΑΕΠ','Εισαγωγές','Εξαγωγές','Πληθυσμός','Εισαγωγές','Εξαγωγές']))
MONTHS={v.lower():i for i,v in enumerate(calendar.month_name) if i}
def colnum(s):
    n=0
    for c in s:n=n*26+ord(c)-64
    return n
def colname(n):
    s=''
    while n:n,r=divmod(n-1,26);s=chr(65+r)+s
    return s
def pos(s):
    m=re.fullmatch(r'([A-Z]+)(\d+)',s);return colnum(m[1]),int(m[2])
def sheet(raw):
    cells={pos(c['cell']):c for c in raw['cells']}
    merged=[]
    for span in raw['merged_ranges']:
        a,b=map(pos,span.split(':'));merged.append((a,b))
    def get(c,r,resolve=False):
        x=cells.get((c,r))
        if x is None and resolve:
            for a,b in merged:
                if a[0]<=c<=b[0] and a[1]<=r<=b[1]:return cells.get(a)
        return x
    def value(c,r,resolve=False):
        x=get(c,r,resolve);return x['value'] if x else None
    return get,value
def decode(cell):
    if cell is None:return None,'blank_cell',None,None
    raw=cell['value'];fmt=cell.get('format')
    if cell.get('type')=='f':return cell.get('cached_value'),'formula_cached' if cell.get('cached_value') is not None else 'formula_uncached',raw,fmt
    if type(raw) in (float,int):
        if not math.isfinite(raw):raise ValueError('nonfinite value')
        return raw,'numeric_zero' if raw==0 else 'reported_value',raw,fmt
    if not isinstance(raw,str):raise ValueError('unrecognized cell type')
    s=raw.strip()
    if s=='..':return None,'not_applicable_or_not_calculated',raw,fmt
    if s=='.':return None,'missing_value',raw,fmt
    if s=='-':return 0,'absolute_zero',raw,fmt
    if s=='0.0':return 0,'rounded_zero',raw,fmt
    if not s:return None,'blank_text',raw,fmt
    return None,'qualified_text',raw,fmt
def normalize(folder):
    workbook=(folder/'Data_3_GREECE.xlsx').read_bytes();raw=(folder/'workbook-cells.json').read_bytes()
    if hashlib.sha256(workbook).hexdigest()!=WORKBOOK_SHA or hashlib.sha256(raw).hexdigest()!=CELLS_SHA:raise ValueError('artifact hash mismatch; review changed input')
    doc=json.loads(raw);sheets={s['name']:s for s in doc['sheets']}
    if doc['sha256']!=WORKBOOK_SHA or doc['source']!=SOURCE:raise ValueError('source metadata mismatch')
    _,iv=sheet(sheets['GR index table']);meta={}
    for r in range(3,sheets['GR index table']['rows']+1):
        code=iv(5,r)
        if not isinstance(code,str) or code.strip() not in CODES:continue
        code=code.strip()
        if code in meta:raise ValueError('duplicate index code')
        fields=[iv(c,r,True) for c in range(1,5)]
        if not all(isinstance(v,str) and v.strip() for v in fields):raise ValueError((code,'missing metadata',fields))
        meta[code]=[v.strip() for v in fields]+[r]
    if set(meta)!=CODES:raise ValueError('index coverage mismatch')
    series=[]
    for freq,name in [('annual','GR data tables A'),('monthly','GR data tables M')]:
        sh=sheets[name];get,val=sheet(sh);year_col=None;month_col=None
        for c in range(1,sh['columns']+1):
            header=val(c,3);header=header.strip().lower() if isinstance(header,str) else ''
            if header=='year':year_col=c;month_col=None
            if header=='month':month_col=c
            code=val(c,4);code=code.strip() if isinstance(code,str) else ''
            if code not in meta:continue
            title,span,declared,unit,indexrow=meta[code]
            if declared!=freq or not code.endswith('_'+('A' if freq=='annual' else 'M')):raise ValueError((code,'frequency mismatch'))
            if year_col is None or (freq=='monthly' and month_col is None):raise ValueError((code,'no date columns'))
            yy=[int(x) for x in re.findall(r'\b(?:18|19)\d{2}\b',span)]
            if len(yy)!=2:raise ValueError((code,span))
            if freq=='monthly' and not (span.lower().startswith('jan') and 'dec' in span.lower()):raise ValueError((code,'non-full-year span'))
            expected={str(y) if freq=='annual' else f'{y}-{m:02d}' for y in range(yy[0],yy[1]+1) for m in ([1] if freq=='annual' else range(1,13))}
            rows={}
            for row in range(5,sh['rows']+1):
                y=val(year_col,row,True)
                if isinstance(y,str) and re.fullmatch(r'(?:18|19)\d{2}',y.strip()):y=int(y.strip())
                if type(y) not in (int,float) or int(y)!=y or not yy[0]<=y<=yy[1]:continue
                y=int(y);period=str(y)
                if freq=='monthly':
                    m=val(month_col,row,True);m=MONTHS.get(m.strip().lower()) if isinstance(m,str) else None
                    if m is None:continue
                    period=f'{y}-{m:02d}'
                if period not in expected:continue
                if period in rows:raise ValueError((code,'duplicate period',period))
                cell=get(c,row);v,state,original,fmt=decode(cell)
                rows[period]={'period':period,'year':y,'value':v,'state':state,'raw':original,'format':fmt,'source_cell':colname(c)+str(row),'flag':cell.get('comment') if cell else None}
            if set(rows)!=expected:raise ValueError((code,'date-grid mismatch',sorted(expected-set(rows))[:10]))
            series.append({'indicator':code,'title':title,'title_el':LABELS[code],'unit':unit,'frequency':freq,'declared_span':span,'source':SOURCE,'terms':SOURCE,'attribution':ATTR,'rights':RIGHTS,'source_sheet':name,'index_row':indexrow,'observations':[rows[p] for p in sorted(rows)]})
    if len(series)!=len(CODES) or {s['indicator'] for s in series}!=CODES:raise ValueError('series coverage mismatch')
    counts={}
    for s in series:
        for x in s['observations']:counts[x['state']]=counts.get(x['state'],0)+1
    return {'schema':1,'country':'GRC','retrieved':'2026-12-07','state':'source_attributed_noncommercial_snapshot','acquisition':{'run':RUN,'artifact':ARTIFACT,'workbook_sha256':WORKBOOK_SHA,'cells_sha256':CELLS_SHA,'independent_albania_artifact':16035638928},'scope':'18 directly coded fiscal, national accounts and trade series only; no inferred mappings for ambiguous or grouped codes; source units unchanged','series':series,'counts':{'series':len(series),'rows':sum(counts.values()),'non_null':sum(x['value'] is not None for s in series for x in s['observations']),'states':counts}}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);a=p.parse_args();d=normalize(a.input);a.out.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8');print(json.dumps(d['counts'],ensure_ascii=False))
