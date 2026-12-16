"""Compare Greek project commitments with IBRD loan accounts by project ID."""
from decimal import Decimal
from datetime import date

AUDIT='73f7bcd3d02d6fdcb6df8bfdad9a664014465ffc4c420f3dc769d96e0edb4254'
APPRAISAL='c2077063675c95818cd75a52d8a803c6a6ecf5aa2a63997e535ac975e6a988b5'
MONTHS='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
NIBID={'IBRD05300':'1968-03','IBRD06650':'1970-03','IBRD07910':'1971-10',
       'IBRD09450':'1973-11','IBRD11350':'1975-05'}


def iso(s):
    if not s:return 'άγνωστη'
    day,month,year=s.split('-')
    return date(int(year),MONTHS.index(month)+1,int(day)).isoformat()


def reconcile(loans,projects):
    by_id={p['id']:p for p in projects}
    if len(by_id)!=len(projects):
        raise ValueError('Διπλός κωδικός έργου')
    results=[]
    for loan in loans:
        x=loan['original']
        p=by_id.pop(x['project_id'],None)
        if not p or p['currency']!='USD' or x['loan_number']!=loan['id']:
            raise ValueError('Χρειάζεται έλεγχος αντιστοίχισης έργου και δανείου')
        amounts=tuple(Decimal(str(x[k])) for k in ('original_principal_amount','disbursed_amount','cancelled_amount'))
        a,b,d=amounts
        flags=[]
        approval=iso(x['board_approval_date'])
        signed=iso(x['agreement_signing_date'])
        if approval!=p['approval_date']:
            flags.append('Το μητρώο έργων δίνει '+p['approval_date']+
                         (' που συμπίπτει με την υπογραφή.' if signed==p['approval_date'] else '.'))
        if a!=Decimal(str(p['reported_amounts']['ibrdcommamt'])):
            flags.append('Διαφορά αρχικού κεφαλαίου και δέσμευσης IBRD.')
        if a!=b+d:
            flags.append('Το αρχικό κεφάλαιο δεν ισούται με εκταμιεύσεις και ακυρώσεις.')
        results.append((x,p,amounts,approval,signed,flags))
    if by_id:raise ValueError('Έργα χωρίς αντίστοιχο δάνειο')
    return results


def integrate(c,root,years,overview,original,number):
    if max(years)<1963 or min(years)>1979:return
    docs=dict(c.execute("SELECT id,sha256 FROM library_documents"))
    audit=docs.get('wb-965')==AUDIT
    def evidence(y,title,text,doc,page):
        if y in years:
            years[y].append(dict(date=str(y),title=title,text=text,refs=[],pdfDoc=doc,pages=[page]))
    if audit:
        evidence(1963,'Ίδρυση της NIBID','Η έκθεση 965 (§1.03) αποδίδει την ίδρυση της NIBID στην Εθνική Τράπεζα της Ελλάδος.','wb-965',11)
        evidence(1975,'Δάνειο 791-GR · ενδιάμεσο υπόλοιπο','Στις 30 Ιουνίου 1975 απέμεναν 37.000 δολάρια προς εκταμίευση (§1.02). Το ποσό αφορά εκείνη την ημερομηνία. Η τελική εικόνα του δανείου εμφανίζεται στο έτος έγκρισης, το 1971.','wb-965',11)
    if docs.get('wb-db32a')==APPRAISAL:
        evidence(1967,'Οι ανάγκες χρηματοδότησης της NIBID','Η αξιολόγηση DB-32a (§vii) προέβλεπε δεσμεύσεις περίπου 660 εκατ. δραχμών για το 1968–1969. Η NIBID προσδοκούσε δάνειο 7,5 εκατ. δολαρίων από την Ευρωπαϊκή Τράπεζα Επενδύσεων. Η απόφαση ακόμη εκκρεμούσε.','wb-db32a',7)
    data={}
    refs={}
    for key in ('ibrd_loans','worldbank_projects'):
        row=c.execute('SELECT object_sha FROM collections WHERE id=?',('master:'+key,)).fetchone()
        if not row:return
        data[key]=original(root,row[0])
        refs.update({r['source_id']:dict(r) for r in c.execute("""SELECT pk,year,source_id,label,detail,source
                    FROM records WHERE collection=?""",('master:'+key,))})
    loans=data['ibrd_loans']
    summary=[]
    for x,p,amounts,approval,signed,flags in reconcile(loans['records'],data['worldbank_projects']['records']):
        year=int(approval[:4])
        if year not in years:continue
        aid=x['loan_number']
        links=[refs['ibrd_loans:'+aid],refs['worldbank_projects:'+p['id']]]
        a,b,d=map(number,amounts)
        text=(f"Έγκριση συμβουλίου {approval}. Υπογραφή {signed}. Έναρξη ισχύος {iso(x['effective_date_most_recent'])}. "
              f"Αρχικό κεφάλαιο {a} δολάρια ΗΠΑ. Σωρευτικές εκταμιεύσεις {b} και ακυρώσεις {d} δολάρια σύμφωνα με το μητρώο της {loans['data_as_of']}.")
        card=dict(date=approval,title='IBRD · '+p['title'],refs=links)
        if aid in NIBID:
            summary.append((amounts,links))
            if audit:
                card.update(pdfDoc='wb-965',pages=[11])
                if approval[:7]!=NIBID[aid]:
                    flags.append('Η έκθεση 965 αναφέρει διαφορετικό μήνα έγκρισης ('+NIBID[aid]+').')
                if aid=='IBRD06650':
                    flags.append('Για τη λήξη η έκθεση αναφέρει Μάρτιο 1974, ενώ το μητρώο δίνει '+iso(x['closed_date_most_recent'])+'.')
        card['text']=' '.join([text]+flags)
        years[year].append(card)
    if len(summary)==5:
        a,b,d=[sum(col) for col in zip(*(v for v,_ in summary))]
        text=f'Για τα πέντε δάνεια η IBRD καταγράφει {number(a)} δολάρια αρχικού κεφαλαίου, {number(b)} εκταμιεύσεων και {number(d)} ακυρώσεων.'
        card=dict(title='NIBID · χρηματοδότηση της βιομηχανίας, 1968–1975',refs=[r for _,links in summary for r in links])
        if audit:
            card.update(pdfDoc='wb-965',pages=[11])
            text+=(' Το κεφάλαιο συμφωνεί με τα 97,5 εκατ. δολάρια της έκθεσης 965 (§1.03).' if a==97500000 else ' Απόκλιση από την έκθεση 965.')
        card['text']=text+' Τα δύο μητρώα και η έκθεση προέρχονται από την Παγκόσμια Τράπεζα.'
        overview.append(card)
