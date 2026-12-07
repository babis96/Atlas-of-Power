#!/usr/bin/env python3
"""Normalize remaining coded workbook columns without guessing numeric ranges."""
import argparse,calendar,hashlib,io,json,math,re
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook
SHA='448c742483a65bbd9a4be1fc666c345e2ca695b4ed25519b5daf1585db27b903'
SOURCE='https://www.nbs.rs/en/drugi-nivo-navigacije/publikacije-i-istrazivanja/seemhn/seemhn-dctf/seemhn-dctf-download/'
RIGHTS='Non-commercial educational and scientific reproduction with acknowledgement; not a blanket open licence'
ATTR='SEEMHN 2014, Bank of Greece, Bulgarian National Bank, National Bank of Romania, Oesterreichische Nationalbank; Greek chapter Sophia Lazaretou; reformatted by Atlas of Power'
EXCLUDE={'GR4'+c+'_A' for c in 'ABCDEFGHI'}|{'GR6'+c+'_A' for c in 'ABCDEFG'}|{'GR6E_M','GR6F_M'}
MONTH={m.lower():i for i,m in enumerate(calendar.month_name) if i}
def scalar(c,cache):
    v=c.value
    if c.data_type=='f':
        x=cache[c.coordinate].value
        ok=type(x) in (int,float) and math.isfinite(x)
        return x if ok else None,'formula_cached' if ok else 'formula_uncached',v
    if v is None:return None,'blank_cell',None
    if type(v) in (int,float):
        if not math.isfinite(v):raise ValueError(c.coordinate)
        return v,'numeric_zero' if v==0 else 'reported_value',v
    if not isinstance(v,str):raise ValueError((c.coordinate,type(v)))
    m={'..':(None,'not_applicable_or_not_calculated'),'.':(None,'missing_value'),'-':(0,'absolute_zero'),'0.0':(0,'rounded_zero'),'':(None,'blank_text')}
    x,state=m.get(v.strip(),(None,'qualified_text'));return x,state,v
def norm(v):return str(v or '').strip()
def merged_value(ws,c,r):
    cell=ws.cell(r,c)
    if cell.value is not None:return cell.value
    for area in ws.merged_cells.ranges:
        if area.min_col<=c<=area.max_col and area.min_row<=r<=area.max_row:return ws.cell(area.min_row,area.min_col).value
    return None
def build(raw):
    if hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError('workbook hash mismatch')
    w=load_workbook(io.BytesIO(raw),data_only=False,keep_links=False);cached=load_workbook(io.BytesIO(raw),data_only=True,keep_links=False)
    idx=w['GR index table'];meta={}
    for r in range(3,113):
        code=norm(idx.cell(r,5).value)
        if not code.startswith('GR'):continue
        fields=[norm(merged_value(idx,c,r)) for c in range(1,5)]
        meta[code]={'index_row':r,'index_code':code,'index_title':fields[0],'declared_span':fields[1],'declared_frequency':fields[2],'unit':fields[3]}
    for k,m in meta.items():
        if k.endswith('_I') and k[:-2] in meta:
            for f in ('declared_span','declared_frequency'):
                if not m[f]:m[f]=meta[k[:-2]][f]
    series=[];excluded=[];seen=set();unmapped=[]
    for sheet_name in ['GR data tables A','GR data tables M']:
        ws=w[sheet_name];cw=cached[sheet_name];yearcol=monthcol=datecol=None;table=''
        for c in range(1,ws.max_column+1):
            h=norm(ws.cell(3,c).value);h2=norm(ws.cell(4,c).value)
            if ws.cell(2,c).value:table=norm(ws.cell(2,c).value)
            if h.lower()=='year':yearcol=c;monthcol=datecol=None
            if h.lower()=='month':monthcol=c
            if h.lower()=='date of change':datecol=c;yearcol=monthcol=None
            if not h2.startswith('GR'):continue
            original=h2;code=re.sub(r'\s*\(\d+\)$','',h2)
            freq='date_of_change' if datecol else 'monthly' if monthcol else 'annual'
            correction=None
            if freq=='monthly' and code in ('GR1I_A','GR1J_A'):
                correction='Source monthly table carries annual suffix; mapped to monthly index code by table and matching variable title';code=code[:-1]+'M'
            if code in EXCLUDE:excluded.append(code);continue
            key=code
            if key not in meta:
                if re.fullmatch(r'GR2[GH]\d+_[AM]',code):
                    matches=[k for k in meta if k.startswith(code[:4]+'(') and k.endswith(code[-2:])]
                    if len(matches)==1:key=matches[0]
                elif re.fullmatch(r'GR2F[1-6]_D',code):key='GR2F_D'
            if key not in meta or code in seen:
                unmapped.append({'sheet':sheet_name,'column':c,'code':original,'reason':'missing index mapping or duplicate code'});continue
            m=meta[key].copy()
            if not m['unit']:raise ValueError((code,'missing unit'))
            rows=[];periods=set();last_year=None;notes=[]
            for r in range(5,ws.max_row+1):
                cell=ws.cell(r,c);raw_date=None;raw_month=None;date_basis='source_date_columns'
                if freq=='date_of_change':
                    raw_date=ws.cell(r,datecol).value
                    if raw_date is None:continue
                    t=norm(raw_date)
                    if t.lower().startswith(('note','source')):notes.append(t);continue
                    if cell.value is None:continue
                    yy=re.findall(r'(?<!\d)(?:18|19)\d{2}(?!\d)',t);y=int(yy[0]) if len(set(yy))==1 and not re.search(r'\d{4}\s*[-–]\s*\d{2}(?!\d)',t) else None
                    period=t
                    if period in periods:period=t+' @'+cell.coordinate
                else:
                    if yearcol is None:raise ValueError((code,'no year column'))
                    y0=ws.cell(r,yearcol).value
                    if y0 is not None:last_year=y0
                    y=last_year if freq=='monthly' else y0;raw_date=y0
                    special=code.startswith('GR7') and freq=='annual' and isinstance(y,str) and re.fullmatch(r'1944\s*\(.*\)',y.strip())
                    if special:y=1944
                    if isinstance(y,str) and re.fullmatch(r'(?:18|19)\d{2}',y.strip()):y=int(y.strip())
                    if not (type(y) in (int,float) and int(y)==y and 1800<=y<=1950):
                        if cell.value is not None:notes.append(str(cell.value))
                        continue
                    y=int(y);period=str(raw_date).strip() if special else str(y)
                    if freq=='monthly':
                        raw_month=ws.cell(r,monthcol).value;month=MONTH.get(norm(raw_month).lower())
                        if code.startswith('GR7') and 75<=r<=139:
                            y=1944 if r<=79 else 1945+(r-80)//12
                            if r>=77:date_basis='sequence_inferred_from_1939_1949_index_and_month_labels'
                            if r in (75,76,77):month=11;period=f'{y}-11-'+str({75:10,76:11,77:30}[r])
                            else:period=f'{y}-{month:02d}' if month else ''
                        else:period=f'{y}-{month:02d}' if month else ''
                        if not month:
                            if cell.value is not None:notes.append(str(cell.value))
                            continue
                if period in periods:raise ValueError((code,period,'duplicate'))
                periods.add(period);v,state,original_value=scalar(cell,cw)
                rows.append({'period':period,'year':y,'value':v,'state':state,'raw':original_value,'format':cell.number_format,'source_cell':cell.coordinate,'source_date_cell':ws.cell(r,datecol or yearcol).coordinate,'source_month_cell':ws.cell(r,monthcol).coordinate if monthcol else None,'raw_date':raw_date,'raw_month':raw_month,'date_basis':date_basis,'flag':cell.comment.text if cell.comment else None})
            if not rows:raise ValueError((code,'empty'))
            seen.add(code);series.append({'indicator':code,'original_code':original,'title':h,'frequency':freq,'source_sheet':sheet_name,'table':table,'source_column':c,'code_correction':correction,'source':SOURCE,'terms':SOURCE,'attribution':ATTR,'rights':RIGHTS,**m,'notes':notes,'observations':rows})
    if set(excluded)!=EXCLUDE or len(excluded)!=len(EXCLUDE) or unmapped:raise ValueError((excluded,unmapped))
    missing=set(meta)-({s['index_code'] for s in series}|EXCLUDE)
    if missing:raise ValueError(('missing index',sorted(missing)))
    counts=Counter(x['state'] for s in series for x in s['observations'])
    # Preserve the shared source notes separately, including wartime re-denomination context.
    table_notes=[{'sheet':ws.title,'cell':c.coordinate,'text':c.value} for ws in w.worksheets[1:] for row in ws.iter_rows() for c in row if isinstance(c.value,str) and c.value.strip().lower().startswith(('notes:','note:'))]
    return {'schema':1,'country':'GRC','retrieved':'2026-12-07','state':'source_attributed_noncommercial_snapshot','acquisition':{'run':47765084602,'artifact':16036215587,'workbook_sha256':SHA,'independent_albania_artifact':16035638928},'scope':'Remaining coded columns; explicit dated grids including outside-span markers and blank cells; date-of-change labels verbatim; source notes preserved. Mixed market-price units not converted.','series':series,'counts':{'series':len(series),'rows':sum(counts.values()),'non_null':sum(x['value'] is not None for s in series for x in s['observations']),'states':dict(counts)},'excluded_existing':sorted(excluded),'index_codes':len(meta),'unmapped':unmapped,'table_notes':table_notes}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();d=build(a.input.read_bytes());a.out.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n');print(json.dumps(d['counts']))
