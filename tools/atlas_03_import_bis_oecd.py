#!/usr/bin/env python3
"""Normalize exact retrieved BIS XML and OECD CSV; retain all SDMX dimensions and flags."""
import argparse,csv,hashlib,io,json,math,pathlib,re,subprocess,xml.etree.ElementTree as ET
from collections import defaultdict,Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
BIS={
'Q.GR.G.A.M.770.A':('443b2ea0a7dd053f826a9a23d72802fc2195da9b8452218468807301d0994442',114),
'Q.GR.G.A.N.770.A':('dd8d6dc437fcdbff49e0046f9444e717d688ea96b3de8e1314ef11407745c6bd',105),
'Q.GR.P.B.M.770.A':('2c1ceb82d6625d61374bd73f3752664435c6702ddb9c8802c0861f063b20715d',222),
'Q.GR.H.A.M.770.A':('056768bab050eafa62696f3d82a31add074ebff69e3f2499463835ad092c9317',126)}
OECD_SHA='06eb16b42586ef917c01061be322608b003b307a3d9855609635d3a97d1f94ad'
OECD_URL='https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE1_EXPENDITURE,2.0/A.GRC.S1..B1GQ+P51G+P6+P7....XDC.V..?startPeriod=1995&dimensionAtObservation=AllDimensions'
BIS_TERMS='https://data.bis.org/help/legal';OECD_TERMS='https://www.oecd.org/en/about/terms-conditions.html'
BIS_RIGHTS='BIS permitted use with citation, no implied endorsement and no extra user charge; any translated label is unofficial'
OECD_RIGHTS='OECD data reuse with attribution subject to source-specific exceptions; EU national accounts via Eurostat questionnaires; ELSTAT/Eurostat acknowledged'
def checked(p,h):
    b=p.read_bytes()
    if hashlib.sha256(b).hexdigest()!=h:raise ValueError('raw hash mismatch: '+str(p))
    return b
def num(v):
    if v in (None,''):return None
    x=float(v)
    if not math.isfinite(x):raise ValueError('nonfinite value')
    return x
def bis(folder):
    series=[]
    for k,(sha,count) in BIS.items():
        raw=checked(folder/(k+'.csv'),sha)
        if b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:raise ValueError('unexpected XML declaration')
        root=ET.fromstring(raw);ss=[x for x in root.iter() if x.tag.split('}')[-1]=='Series']
        assert len(ss)==1
        s=ss[0];dims=s.attrib.copy()
        dimkeys=['FREQ','BORROWERS_CTY','TC_BORROWERS','TC_LENDERS','VALUATION','UNIT_TYPE','TC_ADJUST']
        assert '.'.join(dims[x] for x in dimkeys)==k and dims['UNIT_MULT']=='0' and dims['UNIT_MEASURE']=='367'
        obs=[]
        for x in s:
            a=x.attrib.copy();p=a['TIME_PERIOD'];v=num(a.get('OBS_VALUE'))
            assert re.fullmatch(r'\d{4}-Q[1-4]',p)
            obs.append({'period':p,'year':int(p[:4]),'value':v,'raw':a.get('OBS_VALUE'),'state':'reported_value' if v is not None else 'api_null','flag':a.get('OBS_STATUS'),'attributes':a})
        assert len(obs)==count and len({x['period'] for x in obs})==count
        series.append({'indicator':k,'title':dims['TITLE_TS'],'unit':'% GDP','frequency':'quarterly','source':'https://stats.bis.org/api/v1/data/WS_TC/'+k,'attribution':'Bank for International Settlements, Total credit to the non-financial sector (WS_TC), accessed 2026-12-07; original English title','rights':BIS_RIGHTS,'terms':BIS_TERMS,'dimensions':dims,'sha256':sha,'observations':sorted(obs,key=lambda x:x['period'])})
    return {'schema':1,'country':'GR','retrieved':'2026-12-07','acquisition':{'run':47768440721,'artifact':16036647730},'series':series,'counts':{'series':4,'rows':sum(len(s['observations']) for s in series)}}
def oecd(folder):
    raw=checked(folder/'national_accounts.csv',OECD_SHA);rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))));assert len(rows)==124
    groups=defaultdict(list)
    for x in rows:
        assert all(x[k]==v for k,v in {'FREQ':'A','REF_AREA':'GRC','SECTOR':'S1','COUNTERPART_SECTOR':'S1','UNIT_MEASURE':'XDC','PRICE_BASE':'V','TRANSFORMATION':'N','UNIT_MULT':'6','CURRENCY':'EUR','CONF_STATUS':'F','TABLE_IDENTIFIER':'T0102'}.items())
        assert x['OBS_STATUS'] in {'A','P'} and x['TRANSACTION'] in {'B1GQ','P51G','P6','P7'}
        assert x['INSTR_ASSET']==('N11G' if x['TRANSACTION']=='P51G' else '_Z') and x['ACTIVITY']==('_T' if x['TRANSACTION']=='P51G' else '_Z') and x['EXPENDITURE']=='_Z'
        assert re.fullmatch(r'\d{4}',x['TIME_PERIOD'])
        groups[x['TRANSACTION']].append(x)
    titles={'B1GQ':'Gross domestic product','P51G':'Gross fixed capital formation','P6':'Exports of goods and services','P7':'Imports of goods and services'}
    series=[]
    for code,rr in sorted(groups.items()):
        assert len(rr)==31 and {int(x['TIME_PERIOD']) for x in rr}==set(range(1995,2026))
        obs=[]
        for x in sorted(rr,key=lambda v:v['TIME_PERIOD']):
            v=num(x['OBS_VALUE']);state='api_null' if v is None else 'provisional_value' if x['OBS_STATUS']=='P' else 'reported_value'
            obs.append({'period':x['TIME_PERIOD'],'year':int(x['TIME_PERIOD']),'value':v,'raw':x['OBS_VALUE'],'state':state,'flag':x['OBS_STATUS'],'attributes':x})
        series.append({'indicator':code,'title':titles[code],'unit':'million EUR, current prices','frequency':'annual','source':OECD_URL,'attribution':'OECD (2026), Annual GDP and components – expenditure approach, Greece, accessed 2026-12-07; EU national accounts via Eurostat questionnaires, ELSTAT/Eurostat; reformatted by Atlas of Power','rights':OECD_RIGHTS,'terms':OECD_TERMS,'sha256':OECD_SHA,'observations':obs})
    assert len(series)==4 and sum(x['state']=='provisional_value' for s in series for x in s['observations'])==8
    return {'schema':1,'country':'GRC','retrieved':'2026-12-07','acquisition':{'run':47768440721,'artifact':16037795785},'source_methodology':'https://www.oecd.org/en/data/insights/data-explainers/2024/03/tips-for-a-better-use-of-the-oecd-annual-national-accounts-statistics.html','elstat_terms':'https://www.statistics.gr/en/pneumatika-diakaiomata-kai-epanachresimopoiese-stoicheion','series':series,'counts':{'series':4,'rows':124}}
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def write(p,d):(ROOT/p).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def register(ref):
    assert re.fullmatch(r'[a-f0-9]{40}',ref)
    def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True).strip()
    assert git('rev-parse','HEAD')==ref
    cp='docs/atlas-02/collections.json';sp='docs/atlas-02/sources.json';ip='docs/atlas-02/research-intake.json'
    c=read(cp);s=read(sp);i=read(ip)
    for cid,label,p in [('bis_credit','BIS — πιστώσεις μη χρηματοπιστωτικού τομέα','docs/atlas-03/bis-credit.json'),('oecd_national_accounts','OECD — εθνικοί λογαριασμοί','docs/atlas-03/oecd-national-accounts.json')]:
        d=read(p);blob=git('rev-parse',ref+':'+p);assert git('hash-object',p)==blob
        assert not any(x['id']==cid for x in c['collections'])
        c['collections'].append({'id':cid,'label':label,'path':p.removeprefix('docs/'),'adapter':'external_economics','domain':'economic','commit':ref,'blob':blob,'rights':d['series'][0]['rights'],'count':d['counts']['rows'],'unit':'observations','origin_path':p})
        s['entries'].extend({'id':cid+':'+x['indicator'],'collection':cid,'url':x['source'],'rights':x['rights'],'kind':'official_api','terms':x['terms']} for x in d['series'])
        s['counts'][cid]=len(d['series'])
        iid='bis-total-credit' if cid=='bis_credit' else 'oecd-national-accounts'
        record=next((x for x in i['entries'] if x['id']==iid),None)
        if record is None:
            record={'id':iid,'title':label,'url':d['series'][0]['source'],'domain':'economic','coverage':'see collection','scope':label,'provenance':{'type':'official_api','batch':'ATLAS-MASTER-TB-006'}}
            i['entries'].append(record)
        record.update({'status':'integrated','collection':cid,'rights':d['series'][0]['rights'],'retrieval':'Exact acquisition artifact normalized with source dimensions and flags','evidence':{**d['acquisition'],'rows':d['counts']['rows'],'data_commit':ref}})
    # IMF data were not retrieved; preserve refusal rather than pretending source metadata are observations.
    imf=next(x for x in i['entries'] if x['id']=='imf-article-iv-2025')
    imf['api_acquisition']={'run':47768440721,'artifact':16036692408,'status':'HTTP 403','observations':0}
    write(cp,c);write(sp,s);write(ip,i)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bis',type=pathlib.Path);p.add_argument('--oecd',type=pathlib.Path);p.add_argument('--register');a=p.parse_args()
    if a.register:register(a.register)
    else:
        assert a.bis and a.oecd
        b=bis(a.bis);o=oecd(a.oecd)
        assert b['counts']['rows']==567 and o['counts']['rows']==124
        write('docs/atlas-03/bis-credit.json',b);write('docs/atlas-03/oecd-national-accounts.json',o)
        print(json.dumps({'bis':b['counts'],'oecd':o['counts']}))
