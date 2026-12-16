"""Read-only, source-linked annual summaries."""
from collections import defaultdict
from functools import lru_cache
import hashlib
import json

ELECTION='parlgov_greece_election_tb102'
CABINET='parlgov_greece_cabinet_tb102'


@lru_cache(maxsize=12)
def original(root,sha):
    raw=(root/'objects'/sha[:2]/sha).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError('Ασυμφωνία αρχείου')
    return json.loads(raw[raw.index(b'{'):raw.rindex(b'}')+1])


def number(x):
    return f'{x:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.','.,'))


def political(group,election):
    rows=[r for r,ref in group]
    first=rows[0]
    if election:
        title={'ep':'Ευρωεκλογές','parliament':'Βουλευτικές εκλογές'}[first['election_type']]
        ranked=sorted((r for r in rows if r['vote_share'] is not None and r['party_name_short'] not in ('none','no-seat')),
                      key=lambda r:-r['vote_share'])
        if not ranked:
            return 'Κατανομή εδρών κατά ParlGov','Δεν δίνονται ποσοστά ψήφων. Η ημερομηνία της βάσης δεν επιβεβαιώνει διεξαγωγή ψηφοφορίας.'
        def result(r):
            seats=r['seats']
            return r['party_name_short']+' '+number(r['vote_share'])+'%'+(
                f" ({seats}/{r['seats_total']} έδρες)" if seats is not None else '')
        return title,'Υψηλότερα καταγεγραμμένα ποσοστά — '+', '.join(map(result,ranked[:3]))+'.'
    parties=[r['party_name_short'] for r in rows if r['cabinet_party']==1 and r['party_name_short']!='none']
    title=('Υπηρεσιακή κυβέρνηση ' if first['caretaker']==1 else 'Κυβέρνηση ')+first['cabinet_name']
    return title,('Στην κυβέρνηση συμμετείχαν τα κόμματα '+', '.join(parties)+'.'
                  if len(parties)>1 else 'Κυβερνητική συμμετοχή του κόμματος '+parties[0]+'.'
                  if parties else 'Δεν καταγράφεται κομματική συμμετοχή στις διαθέσιμες εγγραφές.')


def period(c,root,p):
    lo=int(p.get('from') or 1821)
    hi=int(p.get('to') or lo)
    if not 1821<=lo<=hi<=2026:
        raise ValueError('Διάλεξε περίοδο από το 1821 έως το 2026.')
    c.execute('BEGIN')
    years={y:[] for y in range(lo,hi+1)}
    def add(y,date,title,text,refs):
        years[y].append(dict(date=date,title=title,text=text,refs=refs))
    def records(key):
        return {r['source_id']:dict(r) for r in c.execute("""SELECT pk,year,source_id,label,detail,source
                FROM records WHERE collection=? AND year BETWEEN ? AND ? ORDER BY year,pk""",
                ('master:'+key,lo,hi))}
    gdp=[]
    for key in (ELECTION,CABINET,'economy'):
        refs=records(key)
        if not refs:
            continue
        sha=c.execute('SELECT object_sha FROM collections WHERE id=?',('master:'+key,)).fetchone()[0]
        data=original(root,sha)
        if key=='economy':
            if data['units']!={'gdppc':'2011 international dollars','population_thousands':'thousands of people'}:
                raise ValueError('Αλλαγή μονάδων Maddison')
            for item in data['records']:
                y=item['year']
                if y not in years:
                    continue
                text=[]
                if item['population_thousands'] is not None:
                    text.append('Εκτίμηση πληθυσμού '+number(item['population_thousands'])+' χιλ. άτομα.')
                if item['gdppc'] is not None:
                    gdp.append((y,item['gdppc'],refs[f'economy:{y}']))
                    text.append('Κατά κεφαλήν ΑΕΠ '+number(item['gdppc'])+' διεθνή δολάρια του 2011.')
                if text:
                    add(y,str(y),'Maddison Project 2023',' '.join(text),[refs[f'economy:{y}']])
            continue
        election=key==ELECTION
        groups=defaultdict(list)
        for item in data['items']:
            r=item['raw']
            date=r['election_date' if election else 'start_date']
            if int(date[:4]) in years:
                ref=refs.pop(key+':'+item['id'])
                groups[date,r['election_id' if election else 'cabinet_id']].append((r,ref))
        if refs:
            raise ValueError('Ασύνδετη εγγραφή ParlGov')
        for (date,_),group in groups.items():
            title,text=political(group,election)
            add(int(date[:4]),date,title,text,[ref for r,ref in group])
    for key in ('geopolitics','elstat_census_historical','federico_tena_population',
                'clio_life_expectancy_greece','un_wpp_estimates','democracy','wdi'):
        for r in records(key).values():
            y=r['year']
            if key=='un_wpp_estimates' and ':TPopulation1July:' not in r['source_id']:
                continue
            if key=='elstat_census_historical' and not any(t in r['source_id'] for t in (':census_1930_table1:',':census_1930_area:')):
                continue
            add(y,str(y),r['label'],r['detail'],[r])
    import atlas_ibrd
    overview=[]
    atlas_ibrd.integrate(c,root,years,overview,original,number)
    import atlas_fiscal
    atlas_fiscal.integrate(c,root,years,overview,original,number)
    import atlas_industry
    atlas_industry.integrate(c,years,number)
    import atlas_society
    atlas_society.integrate(c,root,years,overview,original,number)
    import atlas_press_history
    atlas_press_history.integrate(c,root,years)
    import atlas_frus
    atlas_frus.integrate(c,years)
    for events in years.values():
        events.sort(key=lambda e:(len(e['date'])==4,e['date']))
    gdp.sort()
    if len(gdp)>1 and gdp[0][1]>0:
        a,b=gdp[0],gdp[-1]
        delta=100*(b[1]/a[1]-1)
        overview.append(dict(title='Μεταβολή κατά κεφαλήν ΑΕΠ κατά Maddison',
            text=f'Από {number(a[1])} το {a[0]} σε {number(b[1])} διεθνή δολάρια του 2011 το {b[0]} ({number(delta)}%). Σύγκριση της πρώτης και της τελευταίας διαθέσιμης τιμής μέσα στην περίοδο.',
            refs=[a[2],b[2]]))
    import atlas_usda
    atlas_usda.integrate(c,years,overview)
    press=dict(c.execute("SELECT year,count(*) FROM records WHERE kind='press' AND year BETWEEN ? AND ? GROUP BY year",(lo,hi)))
    return dict(years=years,overview=overview,press=press)
