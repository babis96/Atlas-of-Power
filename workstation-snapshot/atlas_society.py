"""Constitutional chronology and source-local Clio Infra observations."""
from collections import defaultdict
from decimal import Decimal

BASE='https://www.hellenicparliament.gr/'
HISTORY=BASE+'Vouli-ton-Ellinon/To-Politevma/Syntagmatiki-Istoria'
CATALOG=BASE+'Vouli-ton-Ellinon/I-Bibliothiki/Koinovouleftiki-Syllogiold/Syntagmata/'
PDF=BASE+'UserFiles/f3c70a23-7696-49db-9148-f24dce6a27c8/syn'
# The dates follow the parliamentary history, without calendar conversion.
EVENTS=[
('1821-05','Σάμος · τοπική διοίκηση','Στη Σάμο επικυρώθηκε το Τοπικό Σύστημα οργάνωσης του νησιού.',None),
('1822-01','Επίδαυρος · Α΄ Εθνοσυνέλευση','Το Προσωρινό Πολίτευμα μοίρασε τη διοίκηση ανάμεσα στο Βουλευτικό και το Εκτελεστικό.',6),
('1823-04','Άστρος · Β΄ Εθνοσυνέλευση','Η αναθεώρηση ενίσχυσε τα ατομικά δικαιώματα και άλλαξε τη συμμετοχή του Εκτελεστικού στη νομοθέτηση.',7),
('1827-05','Τροιζήνα · Γ΄ Εθνοσυνέλευση','Το νέο Σύνταγμα θεμελίωσε τις κρατικές εξουσίες στη λαϊκή κυριαρχία.',9),
('1828-01','Αναστολή του Συντάγματος','Με εισήγηση του Καποδίστρια η Βουλή ανέστειλε τη λειτουργία της και την εφαρμογή του Συντάγματος.',None),
('1843-09-03','Η εξέγερση της 3ης Σεπτεμβρίου','Η διεκδίκηση Συντάγματος οδήγησε στη σύγκληση Εθνικής Συνέλευσης.',None),
('1844','Συνταγματική μοναρχία','Ο βασιλιάς μοιραζόταν τη νομοθετική εξουσία με αιρετή Βουλή και διορισμένη Γερουσία.',12),
('1862-10','Η έξωση του Όθωνα','Η εξέγερση στην Αθήνα έθεσε τέλος στη βασιλεία του Όθωνα.',None),
('1863-10','Αλλαγή δυναστείας','Ο Γεώργιος Α΄ ορκίστηκε βασιλιάς των Ελλήνων.',None),
('1864','Μία Βουλή','Το Σύνταγμα επανέφερε τη λαϊκή κυριαρχία και καθιέρωσε μία Βουλή τετραετούς θητείας.',13),
('1875-08-11','Η αρχή της δεδηλωμένης','Ο λόγος του Θρόνου συνέδεσε τον σχηματισμό κυβέρνησης με την υποστήριξη της κοινοβουλευτικής πλειοψηφίας.',None),
('1911','Συνταγματική αναθεώρηση','Το κατώτατο όριο ηλικίας των υποψήφιων βουλευτών μειώθηκε από 30 σε 25 έτη.',14),
('1924-03-25','Κατάργηση της μοναρχίας','Η Συντακτική Συνέλευση ανακήρυξε την αβασίλευτη δημοκρατία.',None),
('1927','Εκλογή Προέδρου','Βουλή και Γερουσία εξέλεγαν Πρόεδρο της Δημοκρατίας για πέντε χρόνια.',15),
('1952','Κοινοβουλευτισμός','Το Σύνταγμα κατοχύρωσε ρητά τον κοινοβουλευτισμό στη βασιλευόμενη δημοκρατία.',16),
('1963-02','Πρόταση αναθεώρησης','Η κυβέρνηση Καραμανλή κατέθεσε πρόταση αναθεώρησης που δεν ολοκληρώθηκε.',None),
('1974-12-08','Δημοψήφισμα','Οι ψηφοφόροι επέλεξαν την αβασίλευτη δημοκρατία.',None)]
INDICATORS={
 'CLIO:VQDCQU':('Ακραία φτώχεια · κόστος βασικών αναγκών','Moatsos'),
 'CLIO:BFYMIJ':('Ακραία φτώχεια · όριο 1,90 δολαρίων την ημέρα','Moatsos'),
 'CLIO:LZ0Y36':('Αστικός πληθυσμός','Fink-Jensen'),
 'CLIO:UEALPE':('Περιορισμοί της εκτελεστικής εξουσίας','Polity IV'),
 'CLIO:HOPFWK':('Δείκτης Polity2','Polity IV')}


def display(value,unit,number):
    if unit=='share of population (0–1)':
        if not 0<=value<=1:raise ValueError('Τιμή εκτός ορίων')
        return number(Decimal(str(value))*100)+'%'
    return number(value)


def integrate(c,root,years,overview,original,number):
    for date,title,text,scan in EVENTS:
        y=int(date[:4])
        if y not in years:continue
        links=[['Βουλή των Ελλήνων · Συνταγματική Ιστορία',HISTORY]]
        if scan:
            links.append(['Κατάλογος Βιβλιοθήκης της Βουλής',CATALOG])
            links.append(['Ψηφιοποιημένο κείμενο · '+str(y),PDF+f'{scan:02d}.pdf'])
        years[y].append(dict(date=date,title=title,text=text,refs=[],links=links))
    if min(years)>1959:return
    cards=defaultdict(list)
    for key in ('clio_social_tb015','clio_social_tb016','clio_political_tb015'):
        row=c.execute('SELECT object_sha FROM collections WHERE id=?',('master:'+key,)).fetchone()
        if not row:continue
        refs={r['source_id']:dict(r) for r in c.execute("""SELECT pk,year,source_id,label,detail,source
                FROM records WHERE collection=? AND year BETWEEN ? AND ?""",('master:'+key,min(years),max(years)))}
        for s in original(root,row[0])['series']:
            code=s['indicator']
            if code not in INDICATORS:continue
            label,author=INDICATORS[code]
            for o in s['observations']:
                y=o['year']
                if y not in years:continue
                r=refs.pop(f'{key}:{code}:{y}')
                unit=s['unit']
                value=display(o['value'],unit,number)
                scale='Μερίδιο πληθυσμού' if unit.startswith('share') else unit
                cards[y].append(([label,value,scale,author,o['source_cell']],r))
    for y,items in cards.items():
        years[y].append(dict(date=str(y),title='Κοινωνία και θεσμοί · Clio Infra',
            text='Αναδρομικές εκτιμήσεις με γεωγραφική αναφορά στα σύνορα του 2012. Η κάλυψη των θεσμών διαφέρει ανά εποχή. Οι δύο ορισμοί της φτώχειας αφορούν τον ίδιο πληθυσμό και δεν αθροίζονται. Η αστικοποίηση εμφανίζεται μόνο στα διαθέσιμα έτη αναφοράς.',
            headers=['Δείκτης','Τιμή','Κλίμακα','Σειρά','Κελί'],rows=[line for line,r in items],
            refs=[r for line,r in items],pages=[]))
