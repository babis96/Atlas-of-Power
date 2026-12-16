"""Source-local rows from World Bank 965, Annexes 6 and 7."""
import json
from collections import defaultdict
from atlas_ibrd import AUDIT, APPRAISAL

# Subloan, printed business label, product, total NIBID financing in USD millions.
PROJECTS={
'665-GR':(37,'IBRD06650',[
('A-1','SOCIETE FINANCIERE DE GRECE','Μαγνησίτης',2.5),
('A-7','BALKANEXPORT','Κόντρα πλακέ',1.7),
('A-9','LAVREOTIKI','Μπανιέρες',0.8),
('A-10','IVI-PANAGOPOULOS','Χυμός πορτοκαλιού',1.7),
('A-11','HELIFRIGE','Ψυγεία',2.0),
('A-14','CHR. KOUNDOURIS','Έπιπλα',0.6),
('A-17','EVIOP-TEMPO','Ηλεκτρικά εξαρτήματα',0.4),
('A-5','AEGEON SPINNING AND WEAVING MILLS','Υφαντουργία',2.4),
('A-8','ATTICA SPINNING MILLS','Βαμβακερά νήματα',1.5),
('A-4','VOMVYX','Συνθετικά νήματα και υφάσματα',1.7),
('A-16','HELLENIC CEMENT CO.','Τσιμέντο',3.3),
('A-6','J.G. GABRIEL','Βαμβακερά νήματα και υφάσματα',0.5),
('A-2','A.G. PETZETAKIS','Πλαστικοί σωλήνες',1.0),
('A-15','A.G. PETZETAKIS','Πλαστικοί σωλήνες',1.7),
('A-3','GENERAL CEMENT CO.','Τσιμέντο',3.3),
('A-13','HELLENIC OWENS GLASS CO.','Γυαλί',2.5),
('A-20','SOYA MILLS','Σογιέλαιο',1.8)]),
'791-GR':(39,'IBRD07910',[
('A-2 & A-20','HELLENIC WINE AND SPIRITS','Pepsi-Cola',1.0),
('A-3','BALKANEXPORT','Κόντρα πλακέ',1.4),
('A-4 & A-11','SHELMAN','Κόντρα πλακέ',3.3),
('A-5','EPAS','Κόντρα πλακέ',1.0),
('A-6','PAPASTRATOS','Τσιγάρα',0.5),
('A-16','ATHENS PAPER MILLS','Χαρτί',3.0),
('A-18','THESSALY STEELWORKS','Χάλυβας',3.1),
('A-19','ALLATINI','Αλεύρι',0.5),
('A-22','KHM-DAMIGOS','Ηλεκτροκινητήρες',1.5),
('A-23','MANULI-HELLAS CABLES','Καλώδια',3.7),
('A-9','J. G. GABRIEL Co.','Βαμβακερά νήματα και υφάσματα',0.7),
('A-14','J. G. GABRIEL Co.','Βαμβακερά νήματα και υφάσματα',1.7),
('A-15','VOMVYX','Συνθετικά νήματα και υφάσματα',2.9),
('A-7','ETMA','Νήματα ρεγιόν',2.0),
('A-17','SELECTED TEXTILE IND. ASSOC.','Βαμβακερά νήματα',1.5),
('A-8','UNICOT HELLAS','Βαμβακερά νήματα',1.0),
('A-13','TSIROZIDIS BROS.','Πλεκτά',1.4),
('A-21','VICHEP-MERINOS','Ανδρικά υφάσματα',0.7),
('A-1','GENERAL CERAMIC INDUSTRIES','Πορσελάνη',2.7),
('A-12','CHAR. KRITIKOS','Βαμβακερά νήματα',0.7)])}
METRICS=('project_actual_sales','project_actual_gross_fixed_assets','project_actual_exports','project_capacity_utilization')


def integrate(c,years,number):
    if min(years)>1973 or max(years)<1964:return
    docs={r[0]:r[1] for r in c.execute('SELECT sha256,source FROM library_documents')}
    metrics=defaultdict(dict)
    groups={}
    for row in c.execute("""SELECT pk,year,source_id,label,detail,source,payload FROM records
            WHERE collection='pilot' AND year BETWEEN 1964 AND 1973 ORDER BY pk"""):
        if row['year'] not in years:continue
        ref=dict(row)
        base,_,page=ref['source'].partition('#page=')
        x=json.loads(ref.pop('payload'))
        pred=x.get('predicate')
        if base==docs.get(AUDIT) and pred in METRICS and x.get('loan_id') in PROJECTS:
            key=x['project_key']
            if page!=str(PROJECTS[x['loan_id']][0]) or pred in metrics[key] or x['unit']!=('percent' if pred==METRICS[-1] else 'GRD million'):
                raise ValueError('Έλεγχος δείκτη έργου '+key)
            metrics[key][pred]=(number(x['amount']),ref)
        if base!=docs.get(APPRAISAL) or page not in ('19','31','32','33'):continue
        title={'19':'Μετοχική συμμετοχή της NIBID','31':'Μέτοχοι της NIBID','32':'Μέτοχοι της NIBID','33':'Διοίκηση και δηλωμένες συνδέσεις της NIBID'}[page]
        card=groups.setdefault((x['date'],title),dict(title=title,date=x['date'],refs=[],rows=[],pages=[],pdfDoc='wb-db32a',
            headers=['Πρόσωπο ή φορέας','Σχέση','Φορέας','Καταγραφή του Pilot'],
            text='Στιγμιότυπο της έκθεσης DB-32a. Η καταγραφή ρόλου ή μετοχικής συμμετοχής δεν τεκμηριώνει έλεγχο, διάρκεια θητείας ή συμμετοχή σε απόφαση χορήγησης δανείου.'))
        if int(page) not in card['pages']:card['pages'].append(int(page))
        card['refs'].append(ref)
        card['rows'].append([x['subject'],pred,x['object'],x.get('summary','')])
    for card in groups.values():years[int(card['date'][:4])].append(card)
    if 1973 not in years or AUDIT not in docs:return
    for loan,(page,code,projects) in PROJECTS.items():
        ref=c.execute("""SELECT pk,year,source_id,label,detail,source FROM records
             WHERE collection='master:ibrd_loans' AND source_id=?""",('ibrd_loans:'+code,)).fetchone()
        refs=[dict(ref)] if ref else []
        rows=[]
        for sub,name,product,amount in projects:
            values=metrics.pop(loan+'/'+sub,{})
            refs.extend(v[1] for v in values.values())
            display=[values[k][0] if k in values else '—' for k in METRICS]
            if (loan,sub)==('665-GR','A-7') and display[1]!='224':
                display[1]='224 (PDF σ. 37) · '+display[1]+' (Pilot)'
            rows.append([sub,name,product,number(amount)]+display)
        years[1973].append(dict(date='1973',title='Επενδύσεις NIBID · '+loan,refs=refs,pdfDoc='wb-965',pages=[page],
            headers=['Υποδάνειο','Επωνυμία πίνακα','Προϊόν','NIBID · εκατ. USD','Πωλήσεις','Ακαθ. πάγια','Εξαγωγές','Χρήση δυναμικότητας %'],
            rows=rows,text='Έκθεση 965 · έργα πάνω από το όριο ελεύθερης έγκρισης. Η χρηματοδότηση περιλαμβάνει όλες τις πηγές της NIBID. Το 1973 είναι έτος αναφοράς του πίνακα. Οι πωλήσεις, τα πάγια και οι εξαγωγές δίνονται σε εκατ. δραχμές. Η παύλα δηλώνει απουσία δείκτη στο Pilot. Οι γραμμές μπορεί να επικαλύπτονται και δεν αθροίζονται ανά εταιρεία.'))
    if metrics:raise ValueError('Ασύνδετη εγγραφή υποδανείου')
