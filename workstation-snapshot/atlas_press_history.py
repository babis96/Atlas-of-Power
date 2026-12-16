"""Readings of ONB scans. Issue and page numbers are stable, SQLite rowids are not."""
from atlas_newspapers import KEY

STORIES=[
 ('3000073486246','1821-04-17',(2,3,4),None,
  'Η πατριαρχική καταδίκη του κινήματος στη Μολδαβία',
  'Στις έντυπες σελίδες 158–160 η εφημερίδα αναδημοσιεύει κείμενο του πατριάρχη Γρηγορίου προς τον μητροπολίτη Μολδαβίας και άλλους αποδέκτες. Κατονομάζει τον ηγεμόνα Μιχαήλ και τον Αλέξανδρο Υψηλάντη, αποδοκιμάζει την εξέγερση και ζητά από τους κληρικούς να αποτρέψουν τη συμμετοχή. Η καταγγελία αποδίδεται στον συντάκτη της επιστολής. Η ημερομηνία αφορά το φύλλο.',
  []),
 ('3000073484946','1821-07-10',(1,),'1821-06-07',
  'Δραγατσάνι · πώς έφτασε η είδηση της ήττας στη Βιέννη',
  'Στο φύλλο 53 ο Ελληνικός Τηλέγραφος αντλεί από δημοσιεύματα του Αυστριακού Παρατηρητή της 6ης και 8ης Ιουλίου. Το πρώτο μεταφέρει πληροφορίες για φυγή του Υψηλάντη. Το δεύτερο περιγράφει την ήττα του Ιερού Λόχου. Η 7η Ιουνίου προέρχεται από τη μεταγενέστερη ιστορική σύνθεση του Παιδαγωγικού Ινστιτούτου. Δεν μετατρέπουμε τις ημερομηνίες μεταξύ ημερολογίων.',
  [('Παιδαγωγικό Ινστιτούτο · παραδουνάβιες ηγεμονίες','https://www.greek-language.gr/greekLang/modern_greek/tools/corpora/pi/content.html?t=3%2C3306')]),
 ('3000073475569','1822-09-13',(1,),None,
  'Κόρινθος και Ναύπλιο · αβεβαιότητα στην ανταπόκριση',
  'Στο φύλλο 40 ο Ελληνικός Τηλέγραφος αναδημοσιεύει από τον Αυστριακό Παρατηρητή ανταπόκριση με τόπο την Κωνσταντινούπολη και ημερομηνία 19 Αυγούστου. Ο συντάκτης μεταφέρει ειδήσεις για την κατάληψη της Κορίνθου και δηλώνει ότι αγνοεί την έκβαση της πολιορκίας του Ναυπλίου. Το δημοσίευμα τεκμηριώνει τι γνώριζε τότε ο ανταποκριτής.',
  []),
 ('3000073481276','1833-05-31',(1,2,3),'1833-02-08',
  'Από τον φοίνικα στη δραχμή',
  'Το φύλλο 38 αναδημοσιεύει διάταγμα της Αντιβασιλείας που φέρει τόπο το Ναύπλιο και διπλή ημερομηνία 8 (20) Φεβρουαρίου 1833. Τα άρθρα 4–5 εισάγουν τη δραχμή ως μονάδα και τη διαιρούν σε 100 λεπτά. Το άρθρο 17 ορίζει ότι το Εθνικό Ταμείο δέχεται τους παλαιούς φοίνικες για πληρωμές προς το Δημόσιο προς 93 λεπτά ανά φοίνικα. Η Τράπεζα της Ελλάδος επιβεβαιώνει τη μεταρρύθμιση και την πρώτη ημερομηνία.',
  [('Τράπεζα της Ελλάδος · Οικονομικό Δελτίο','https://www.bankofgreece.gr/Publications/oikodelt200401.pdf#page=37')])]


def readings(c,years=None,issue=None):
    for suffix,stamp,pages,event,title,text,links in STORIES:
        key='BibliographicResource_'+suffix
        if issue and issue!=key:continue
        if years is not None and int(stamp[:4]) not in years:continue
        rows=[dict(r) for r in c.execute('SELECT id,n,stamp FROM news.pages WHERE issue=? ORDER BY n',(key,))
              if r['n'] in pages and r['stamp']==stamp]
        if tuple(r['n'] for r in rows)!=pages:continue
        ref=c.execute("""SELECT pk,year,source_id,label,source,detail FROM records
                         WHERE collection=? AND source_id=?""",('master:'+KEY,KEY+':'+key)).fetchone()
        if not ref:continue
        yield dict(date=event or stamp,publication=stamp,eventDate=event,title=title,text=text,
                   refs=[dict(ref)],links=links,paperPages=rows)


def integrate(c,root,years):
    if not {1821,1822,1833}.intersection(years) or not (root/'newspapers.sqlite').exists():return
    c.execute('ATTACH DATABASE ? AS news',(str(root/'newspapers.sqlite'),))
    if not c.execute('SELECT 1 FROM news.snapshot JOIN collections ON sha=object_sha WHERE id=?',('master:'+KEY,)).fetchone():return
    for card in readings(c,years):years[int(card['date'][:4])].append(card)
