"""Curated FRUS chronology and lexical subject filters for the local passages."""
import re
from collections import Counter

EVENTS=[
('1945-02-12','Συμφωνία της Βάρκιζας · η σειρά των ψηφοφοριών',
 'Οι αντιπροσωπείες της κυβέρνησης και του ΕΑΜ συμφώνησαν να προηγηθεί δημοψήφισμα για το πολιτειακό και να ακολουθήσουν εκλογές για Συντακτική Συνέλευση. Προέβλεψαν επίσης αίτημα αποστολής συμμαχικών παρατηρητών. Η εκδοτική σημείωση διακρίνει τη διαπραγμάτευση στη Βάρκιζα από την υπογραφή στην Αθήνα.',
 [('1945v08',63,'Thereafter shall follow'),('1945v08',88,'Article 9')]),
('1946-01-19','Ορισμός της 31ης Μαρτίου ως ημέρας εκλογών',
 'Ο πρεσβευτής ΜακΒέι ανέφερε στις 22 Ιανουαρίου ότι ο αντιβασιλέας Δαμασκηνός είχε υπογράψει διάταγμα στις 19 Ιανουαρίου για εκλογή Αναθεωρητικής Βουλής. Είχε ήδη ανακοινωθεί η επιλογή του Χένρι Γκρέιντι ως επικεφαλής των Αμερικανών παρατηρητών.',
 [('1946v07',54,'signed decree January 19'),('1946v07',50,'Henry F. Grady')]),
('1946-03-31','Οι εκλογές και οι διαφορετικές αναγνώσεις τους',
 'Πριν από τις εκλογές ο Αμερικανός επιτετραμμένος Ράνκιν κατέγραφε συζητήσεις για αποχή και στον χώρο του Κέντρου. Μετά την ψηφοφορία η συμμαχική αποστολή την έκρινε σε γενικές γραμμές ελεύθερη και δίκαιη, όπως αναφέρει σημείωση των εκδοτών. Ο Γεώργιος Β΄, σε επιστολή του, ερμήνευσε το αποτέλεσμα ως επικράτηση των φιλοβασιλικών κομμάτων. Οι δύο κρίσεις αφορούν διαφορετικά ερωτήματα, τη διαδικασία και το πολιτικό νόημα του αποτελέσματος.',
 [('1946v07',62,'threat of abstention'),('1946v07',82,'Greek elections of March 31'),('1946v07',98,'Royalist parties')]),
('1947-02-26','Η βρετανική ειδοποίηση και η αμερικανική εισήγηση',
 'Σε υπόμνημα προς τον Τρούμαν ο Αμερικανός υπουργός Εξωτερικών αναφέρει ότι στις 24 Φεβρουαρίου παρέλαβε δύο βρετανικές διακοινώσεις. Το Λονδίνο δήλωνε αδυναμία να συνεχίσει να επωμίζεται ολόκληρο το βάρος της στήριξης Ελλάδας και Τουρκίας. Το υπόμνημα εισηγείται να ζητήσει επίσημα η ελληνική κυβέρνηση αμερικανική συνδρομή.',
 [('1947v05',36,'Two notes from the British Government')]),
('1947-05-31','Το σχέδιο συμφωνίας για τη βοήθεια',
 'Η Ουάσιγκτον διαβίβασε στην πρεσβεία στην Αθήνα σχέδιο συμφωνίας. Το προοίμιο επικαλείται ελληνικό αίτημα για οικονομική, υλική και τεχνική βοήθεια και τον αμερικανικό νόμο της 22ας Μαΐου. Σε αυτό το στάδιο το κείμενο είναι ακόμη σχέδιο.',
 [('1947v05',152,'Begin text draft agreement')]),
('1947-06-20','Υπογραφή της συμφωνίας βοήθειας στην Αθήνα',
 'Σύμφωνα με το εκδοτικό σημείωμα του FRUS, υπέγραψαν ο πρεσβευτής ΜακΒέι και ο αντιπρόεδρος της κυβέρνησης και υπουργός Εξωτερικών Τσαλδάρης. Η ημερομηνία προκύπτει από το σώμα του σημειώματος. Οι εκδότες παραπέμπουν στο TIAS 1625 για το τελικό κείμενο.',
 [('1947v05',163,'June 20, 1947')]),
('1963-11-03','Εκλογές και κυβέρνηση μειοψηφίας',
 'Το εκδοτικό σημείωμα αποδίδει 138 έδρες στην Ένωση Κέντρου, 132 στην ΕΡΕ και 28 στην ΕΔΑ. Περιγράφει τον σχηματισμό κυβέρνησης μειοψηφίας από τον Γεώργιο Παπανδρέου και τη μετέπειτα παραίτησή του. Η 3η Νοεμβρίου αφορά την ψηφοφορία. Το έτος συνάγεται από τη θέση του σημειώματος ανάμεσα στα έγγραφα 354 και 356 του 1963.',
 [('1961-63v16',355,'Greek national elections held November 3'),('1961-63v16',354,'1963'),('1961-63v16',356,'1963')])
]

TOPICS={
 'Κυβέρνηση και Βουλή':r'cabinet|parliament\w*|prime minister|government crisis|resign\w*',
 'Εκλογές και πολιτειακό':r'election\w*|ballot\w*|plebiscite\w*|referendum|monarch\w*|abstention',
 'Οικονομία και βοήθεια':r'economic\w*|financ\w*|loans?|aid|assistance|currency|drachma\w*|inflation',
 'Εργασία και διαβίωση':r'wages?|prices?|food|famine|strike\w*|labor|labour|unemployment|housing',
 'Προσφυγιά και μετακινήσεις':r'refugee\w*|displaced|repatriat\w*|emigra\w*',
 'Κύπρος':r'cypr\w*|enosis|makarios',
 'Εμφύλιος και πολιτικές διώξεις':r'civil war|guerrilla\w*|political prisoners?|amnesty|detention',
 'Διεθνείς οργανισμοί':r'United Nations|NATO|UNRRA|Security Council|OEEC|EEC',
}
RULES={k:re.compile(r'\b(?:'+v+r')\b',re.I) for k,v in TOPICS.items()}


def integrate(c,years):
    for date,title,text,items in EVENTS:
        year=int(date[:4])
        if year not in years:continue
        refs=[]
        for volume,num,anchor in items:
            v='frus'+volume
            r=c.execute("""SELECT pk,year,source_id,label,source,detail FROM records
                WHERE collection=? AND source_id=?""",('frus:'+v,v+'/d'+str(num))).fetchone()
            if not r or anchor not in r['detail']:break
            ref=dict(r)
            pos=r['detail'].index(anchor)
            ref['detail']=r['detail'][max(0,pos-120):pos+230]
            refs.append(ref)
        else:
            years[year].append(dict(date=date,title='FRUS · '+title,text=text,refs=refs))


def subjects(c,root,p):
    from atlas_history import attach
    attach(c,root)
    year=int(p.get('year') or 0)
    topic=p.get('topic','')
    q=p.get('q','').strip().casefold()
    if topic and topic not in RULES:raise ValueError('Άγνωστο θέμα')
    offset=max(0,int(p.get('offset',0)))
    counts=Counter()
    matches=[]
    for pk,pos,excerpt in c.execute("""SELECT pk,pos,excerpt FROM hist.entries
            WHERE category='frus' AND yr IS ? ORDER BY pk,pos""",(year or None,)):
        if q and q not in excerpt.casefold():continue
        tags=[k for k,rule in RULES.items() if rule.search(excerpt)]
        counts.update(tags)
        if not topic or topic in tags:matches.append((pk,pos,excerpt,tags))
    rows=[]
    for pk,pos,excerpt,tags in matches[offset:offset+25]:
        row=dict(c.execute('SELECT pk,label,collection,year,source,source_id FROM records WHERE pk=?',(pk,)).fetchone())
        rows.append(dict(row,excerpt=excerpt,tags=tags,pos=pos))
    return dict(rows=rows,counts=counts,total=len(matches),documents=len({m[0] for m in matches}))
