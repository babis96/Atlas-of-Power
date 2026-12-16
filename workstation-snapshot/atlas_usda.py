"""Visual transcription of USDA ERS Foreign 66, tables 16–17. No writes to Pilot."""
import json
from collections import defaultdict

SHA='a65421f43a4c53f653074302f4870384dcac1394e550d8fa82916b7b5851ccbb'
M='USD million'
T='thousand metric tons'
I='index 1953=100'
F='index 1954=100'
MACRO=[
 ('Gross national product','Ακαθάριστο εθνικό προϊόν',M,[1215,2095,2219,2591,2797,2907,3007,3193,3656,3770]),
 ('National income','Εθνικό εισόδημα',M,[1076,1783,1875,2196,2356,2438,2523,2684,3059,3318]),
 ('Per capita income','Κατά κεφαλήν εισόδημα','USD per person',[142,231,235,273,291,298,305,323,357,363]),
 ('Gross investment','Ακαθάριστες επενδύσεις',M,[341,495,336,403,448,537,619,804,667,756]),
 ('Per capita consumption','Κατανάλωση ανά άτομο','calories',[2605,2695,2590,2600,2650,None,2900,2940,None,None]),
 ('Cost of living','Κόστος ζωής',I,[63,94,122,126,129,131,134,136,138,137]),
 ('Prices paid by farmers','Τιμές που πλήρωσαν οι αγρότες',F,[62,89,107,118,117,112,112,117,122,125]),
 ('Prices received by farmers','Τιμές που εισέπραξαν οι αγρότες',F,[53,82,107,119,115,110,111,112,118,123]),
 ('Industrial production','Βιομηχανική παραγωγή',I,[52,98,128,130,140,154,156,172,181,187]),
 ('Agricultural production','Αγροτική παραγωγή','index 1952/53–1956/57=100',[None,94,109,111,128,121,126,115,130,125]),
 ('Wheat','Σιτάρι',T,[800,1090,1337,1245,1720,1786,1767,1692,1594,1702]),
 ('Tobacco','Καπνός',T,[37,59,97,82,109,84,80,65,73,90]),
 ('Cotton','Βαμβάκι',T,[21,32,61,51,58,62,57,63,96,93]),
 ('Dried fruit','Αποξηραμένα φρούτα',T,[123,139,133,159,167,None,161,150,175,199]),
 ('Citrus fruit','Εσπεριδοειδή',T,[101,160,196,209,240,276,259,295,317,321])]
AID=[
 ('military_aid','Military Greek-Turkish aid',1948,[120,175,75,9,3]),
 ('grant','UNRRA',1946,[185,94]),('grant','Post-UNRRA',1948,[37,'<0.5']),
 ('grant','Marshall Plan',1948,[11,113,126,135]),
 ('grant','Greek-Turkish aid',1948,[101,18]),
 ('grant','Mutual Security Act',1952,[199,109,65,40,29,29,4,24,21,24,9]),
 ('grant','Lend-lease',1948,[6]),('grant','Sec. 416 voluntary donations',1953,['<0.5']),
 ('loan_credit','Merchant Sales Act',1947,[41]),
 ('loan_credit','Surplus property',1946,['<0.5',30,24,'<0.5']),
 ('loan_credit','Export-Import Bank',1947,[5,10]),
 ('loan_credit','Mutual Security Act',1951,[1,1,'<0.5','<0.5',22,2,5,1,None,None,None,4]),
 ('grant','PL480 Title II',1961,[3]),
 ('grant','PL480 Title III',1954,[2,8,14,10,9,7,5,6,6]),
 ('grant','Agricultural commodity transportation',1962,[1]),
 ('loan_credit','PL480 Title I government',1958,[22,8,2,4,8]),
 ('loan_credit','PL480 Title I private enterprise',1960,[1,2,1]),
 ('loan_credit','Export-Import Bank',1958,['<0.5']),
 ('loan_credit','Development Loan Fund',1960,[11,'<0.5',1])]
TOTALS=[('Military aid',1504,-14,1490),('Economic grants',1475,-73,1402),
        ('Loans and credits',210,-82,129),('Other assistance',None,None,20),
        ('Total economic aid',None,None,1551),('PL480 assistance',None,None,141)]


def cells():
    for obj,label,unit,values in MACRO:
        dates=['1948','1950–1954',*map(str,range(1955,1963))]
        if obj=='Per capita consumption':dates[0]='1935–1938'
        if obj=='Cotton':dates[0]='1948–1952'
        if obj in ('Cotton','Agricultural production'):dates[1]='1952–1954'
        for date,value in zip(dates,values,strict=True):
            if value is not None:
                yield (40,date,obj,'published_macro_indicator'),(value,unit,label)
    for pred,obj,start,values in AID:
        for i,value in enumerate(values):
            if value is not None:
                yield (38,str(start+i),obj,pred),(value,M,obj)
    for obj,gross,returns,net in TOTALS:
        back='principal_repayment' if obj=='Loans and credits' else 'returns'
        for pred,value in [('gross',gross),(back,returns),('net',net)]:
            if value is not None:
                yield (39,'1946–1962',obj,pred),(value,M,obj)


def audit(c):
    doc=c.execute("SELECT source,sha256 FROM library_documents WHERE id='usda-pl480'").fetchone()
    if not doc or doc[1]!=SHA:return []
    match=defaultdict(list)
    for row in c.execute("""SELECT pk,year,source_id,label,detail,source,payload FROM records
            WHERE collection='pilot' AND source IN (?,?,?)""",[doc[0]+'#page='+str(n) for n in (38,39,40)]):
        ref=dict(row)
        x=json.loads(ref.pop('payload'))
        key=(int(ref['source'].split('#page=')[1]),x['date'],x['object'],x['predicate'])
        amount=x.get('amount')
        if amount is None and x.get('amount_upper_bound')==0.5 and x.get('amount_display')=='<0.5':
            amount='<0.5'
        match[key].append((amount,x['unit'],ref))
    out=[]
    for key,(amount,unit,label) in cells():
        found=match.get(key,[])
        ok=len(found)==1 and found[0][:2]==(amount,unit)
        out.append((key,amount,unit,label,'match' if ok else 'review' if found else 'pdf',
                    [r[2] for r in found]))
    return out

UNITS={M:'εκατ. δολάρια ΗΠΑ',T:'χιλ. μετρικοί τόνοι',I:'δείκτης 1953 = 100',
       F:'δείκτης 1954 = 100','index 1952/53–1956/57=100':'δείκτης 1952/53–1956/57 = 100',
       'calories':'θερμίδες ανά ημέρα','USD per person':'δολάρια ανά άτομο'}
TYPES={'military_aid':'Στρατιωτική βοήθεια','grant':'Επιχορήγηση','loan_credit':'Δάνειο ή πίστωση',
       'gross':'Ακαθάριστο','net':'Καθαρό','returns':'Επιστροφές','principal_repayment':'Αποπληρωμή κεφαλαίου'}


def integrate(c,years,overview):
    lo,hi=min(years),max(years)
    if lo>1962 or hi<1935:return
    groups={}
    for (page,date,obj,pred),value,unit,label,status,refs in audit(c):
        bounds=list(map(int,date.split('–')))
        if bounds[0]<lo or bounds[-1]>hi:continue
        if page==40:
            title='Οικονομία και διατροφή · '+('μέσος όρος ' if len(bounds)>1 else '')+date
            note='USDA · Πίνακας 17. Οι χρηματικές τιμές δεν έχουν προσαρμοστεί για τον πληθωρισμό.'
        elif page==38:
            title='Αμερικανική βοήθεια · οικονομικό έτος '+date
            note='USDA · Πίνακας 16. Οι παύλες του πίνακα δεν υπολογίζονται ως μηδενικές ροές.'
        else:
            title='Αμερικανική βοήθεια · σύνοψη 1946–1962'
            note=('USDA · Πίνακας 16. Οι καθαρές επιχορηγήσεις, τα καθαρά δάνεια και η λοιπή βοήθεια συνθέτουν την καθαρή οικονομική βοήθεια. Το PL480 δεν προστίθεται ξανά. Η υποσημείωση 1 εξηγεί ότι τα επιμέρους ποσά ενδέχεται να μη συμφωνούν με τα σύνολα λόγω στρογγυλοποίησης και κενών.')
        if title not in groups:
            card=dict(title=title,text=note,refs=[],rows=[],pages=[38,39] if page==38 else [page],date=date)
            groups[title]=card
            (overview if len(bounds)>1 else years[bounds[0]]).append(card)
        card=groups[title]
        flag={'match':'Συμφωνία με Pilot','review':'Χρειάζεται έλεγχο','pdf':'Μόνο PDF'}[status]
        if obj=='Agricultural production' and date=='1962':flag+=' · προσωρινή εκτίμηση'
        if obj=='Per capita consumption' and date=='1935–1938':flag+=' · υποσημείωση 4'
        if page==38 and date=='1962' and pred=='grant' and obj in ('Mutual Security Act','Agricultural commodity transportation'):
            flag+=' · έως 31/12/1962'
        card['rows'].append([label,TYPES.get(pred,''),str(value).replace('.',','),UNITS[unit],flag])
        card['refs'].extend(refs)
