"""Fiscal history and trade, retaining source definitions and original cells."""
from collections import defaultdict
from decimal import Decimal

FISCAL='seemhn_fiscal_trade'
TRADE='federico_tena_trade'
BASES={'current':'Τρέχουσες τιμές','constant_1913':'Τιμές 1913'}
BORDERS={'current_boundaries':'Σύνορα κάθε έτους','1913_boundaries':'Σύνορα 1913'}
UNITS={'in national currency (thousands)':'χιλ. μονάδες εθνικού νομίσματος',
       'index':'δείκτης 1914 = 100','LMU drachmas':'δραχμές LMU',
       'in million inhabitants':'εκατ. κάτοικοι',
       '1929 paper drachmas (thousands)':'χιλ. χάρτινες δραχμές 1929',
       "% in note-issuing or central bank's total assets":'% ενεργητικού εκδοτικής ή κεντρικής τράπεζας'}
STATES={'reported_value':'Καταγεγραμμένη τιμή','numeric_zero':'Καταγεγραμμένο μηδέν',
        'missing_value':'Κενό πηγής','qualified_text':'Σύνθετη τιμή πηγής'}


def annual(c,root,key,lo,hi,original):
    row=c.execute('SELECT object_sha FROM collections WHERE id=?',('master:'+key,)).fetchone()
    if not row:return
    data=original(root,row[0])
    refs={r['source_id']:dict(r) for r in c.execute("""SELECT pk,year,source_id,label,detail,source
        FROM records WHERE collection=? AND year BETWEEN ? AND ?""",('master:'+key,lo,hi))}
    for series in data['series']:
        if series['frequency']!='annual':continue
        code=series['indicator']
        for o in series['observations']:
            year=o['year']
            if not lo<=year<=hi:continue
            ref=refs.pop(f'{key}:{code}:{year}')
            value=None
            if o['state'] in ('reported_value','numeric_zero','historical_reconstruction'):
                value=Decimal(str(o['value']))
            yield year,code,series,o,ref,value


def balance(values):
    rev,spend,interest=[values.get(k) for k in ('GR4A_A','GR4E_A','GR4F_A')]
    return (rev-spend if None not in (rev,spend) else None,
            interest*100/rev if rev and interest is not None else None)


def integrate(c,root,years,overview,original,number):
    chapters(c,years)
    lo,hi=max(1833,min(years)),min(1944,max(years))
    if lo>hi:return
    fiscal=defaultdict(list)
    trade=defaultdict(dict)
    for y,k,s,o,r,v in annual(c,root,FISCAL,lo,hi,original):
        unit=UNITS[' '.join(s['unit'].split())]
        display=number(v) if v is not None else ('—' if o['state']=='missing_value' else str(o['raw']))
        fiscal[y].append((k,v,r,[s['title_el'],display,unit,STATES[o['state']],o['source_cell']]))
    for y,k,s,o,r,v in annual(c,root,TRADE,lo,hi,original):
        _,_,base,border,flow=k.split(':')
        trade[y][base,border,flow]=(v,r)
    comparisons=[]
    for y,items in fiscal.items():
        values={k:v for k,v,_,_ in items}
        refs={k:r for k,_,r,_ in items}
        diff,ratio=balance(values)
        text=[]
        if diff is not None:
            if diff>0:text.append(f'Τα δημόσια έσοδα υπερέβησαν τις δαπάνες κατά {number(diff)} χιλ. μονάδες εθνικού νομίσματος.')
            elif diff<0:text.append(f'Οι δαπάνες υπερέβησαν τα δημόσια έσοδα κατά {number(-diff)} χιλ. μονάδες εθνικού νομίσματος.')
            else:text.append('Τα καταγεγραμμένα έσοδα και οι δαπάνες ήταν ίσα.')
        elif 'GR4A_A' in values:text.append('Δεν υπάρχει τιμή εσόδων για υπολογισμό διαφοράς.')
        if ratio is not None:
            text.append(f'Οι τόκοι αντιστοιχούσαν στο {number(ratio)}% των εσόδων.')
            if ratio>100:
                text.append('Οι καταγεγραμμένοι τόκοι ξεπερνούν τα έσοδα. Χρειάζεται έλεγχος του λογιστικού ορισμού και της κάλυψης των δύο σειρών.')
            comparisons.append((y,ratio,[refs['GR4A_A'],refs['GR4F_A']]))
        text.append('Απλή σύγκριση των σειρών του SEEMHN 2014, ελληνικό κεφάλαιο της Σοφίας Λαζαρέτου. Οι τιμές σε παρένθεση διατηρούνται όπως δημοσιεύθηκαν.')
        years[y].append(dict(date=str(y),title='Δημόσια οικονομικά, παραγωγή και εμπόριο',text=' '.join(text),
            rows=[i[3] for i in items],headers=['Μέγεθος','Τιμή','Μονάδα','Κατάσταση','Κελί'],pages=[],refs=list(refs.values())))
    if len(comparisons)>1:
        comparisons.sort()
        first,last=comparisons[0],comparisons[-1]
        peak=max(comparisons,key=lambda x:x[1])
        refs={r['pk']:r for item in (first,last,peak) for r in item[2]}
        overview.append(dict(title='Τόκοι ως ποσοστό των δημόσιων εσόδων',
            text=f'Το {first[0]} η αναλογία ήταν {number(first[1])}% και το {last[0]} ήταν {number(last[1])}%. Η υψηλότερη παρατηρούμενη τιμή ήταν {number(peak[1])}% το {peak[0]}. Διαθέσιμα έτη με ζεύγος τιμών στην περίοδο {first[0]}–{last[0]} · {len(comparisons)}. Ο δείκτης δεν περιλαμβάνει χρεολύσια.',
            refs=list(refs.values())))
    for y,series in trade.items():
        refs=[]
        rows=[]
        signs=set()
        for base in BASES:
            for border in BORDERS:
                pair=[series.get((base,border,f)) for f in ('imports','exports')]
                if not any(pair):continue
                refs.extend(p[1] for p in pair if p)
                a,b=[p[0] if p else None for p in pair]
                diff=b-a if None not in (a,b) else None
                if diff:signs.add(diff>0)
                rows.append([BASES[base],BORDERS[border]]+[number(v) if v is not None else '—' for v in (a,b,diff)])
        note='Το πρόσημο της διαφοράς εξαρτάται από την επιλογή σειράς. ' if len(signs)>1 else ''
        years[y].append(dict(date=str(y),title='Εξωτερικό εμπόριο · Federico και Tena-Junguito',
            text=note+'Ιστορικές ανακατασκευές σε εκατ. δολάρια ΗΠΑ της αντίστοιχης βάσης τιμών. Κάθε γραμμή είναι εναλλακτική εκτίμηση. Η διαφορά υπολογίζεται πριν από τη στρογγυλοποίηση.',
            rows=rows,headers=['Τιμές','Εδαφική βάση','Εισαγωγές','Εξαγωγές','Εξαγωγές μείον εισαγωγές'],refs=refs,pages=[]))

CHAPTERS=[
(1827,'Τα δύο δάνεια της Επανάστασης',
 'Το 1824 και το 1825 εκδόθηκαν δάνεια ονομαστικής αξίας 800.000 και 2.000.000 λιρών στερλινών αντίστοιχα, με επιτόκιο 5%. Η σειρά καταγράφει αθέτηση εξυπηρέτησης και των δύο το 1827. Τα ονομαστικά ποσά από μόνα τους δεν δείχνουν πόσα χρήματα έφθασαν στην Ελλάδα.',
 'loan-1824 loan-1825 default-1827'),
(1833,'Η εγγύηση των τριών δυνάμεων',
 'Η σύμβαση του 1832 προέβλεπε δάνειο με την εγγύηση της Βρετανίας, της Γαλλίας και της Ρωσίας. Η καταχώριση καλύπτει την έκδοση του 1833–1836, ονομαστικής αξίας 60 εκατ. χρυσών φράγκων με επιτόκιο 5%. Ο ετήσιος πίνακας δημοσίων οικονομικών συγκεντρώνει τόκους από διαφορετικές υποχρεώσεις χωρίς κατανομή ανά δάνειο.',
 'guaranteed-1833'),
(1879,'Ο διακανονισμός και η νέα χρηματοδότηση',
 'Τη συμφωνία του 1878 με τους ομολογιούχους των δανείων της ανεξαρτησίας ακολούθησε το 1879 έκδοση ομολογιών μετατροπής 1,2 εκατ. λιρών με επιτόκιο 5%. Χωριστά καταγράφεται στο Παρίσι δάνειο 60 εκατ. φράγκων με επιτόκιο 6% για βραχυπρόθεσμες οφειλές.',
 'settlement-1878 conversion-1879 loan-1879-paris'),
(1890,'Διαφορετικοί όροι δανεισμού',
 'Το δάνειο του 1887 είχε ως εξασφάλιση έσοδα μονοπωλίων. Το 1889 ακολούθησε διαρκές δάνειο 4%. Για τη σιδηροδρομική σύνδεση Πειραιά–Λάρισας η σειρά αναφέρει το 1890 έκδοση 2,4 εκατ. λιρών με επιτόκιο 5%. Η εγγραφή αφορά τη χρηματοδότηση του έργου και δεν χρονολογεί την ολοκλήρωσή του.',
 'loan-1887 loan-1889 loan-1890'),
(1893,'Αναχρηματοδότηση και αναστολή χρεολυσίων',
 'Η συλλογή καταγράφει έκδοση 400.000 λιρών για αναχρηματοδότηση και, για τα χρυσά δάνεια, αναστολή χρεολυσίων και μείωση τόκων. Οι ετήσιες πληρωμές τόκων του SEEMHN αφορούν το σύνολο του έτους. Δεν επιτρέπουν από μόνες τους υπολογισμό της επίδρασης της αναστολής.',
 'loan-1893 default-1893'),
(1898,'Η Διεθνής Οικονομική Επιτροπή',
 'Η πηγή συνδέει τη Διεθνή Οικονομική Επιτροπή με νόμο της 26ης Φεβρουαρίου 1898. Διατηρείται η χρονολογία του τεκμηρίου επειδή δεν διευκρινίζεται το ημερολόγιο. Το 1923 η Επιτροπή εμφανίζεται ξανά στα κείμενα για την εξυπηρέτηση του προσφυγικού δανείου.',
 'ifc-1898 refugee-loan-control-1923 refugee-declaration-1923'),
(1918,'Η διαφορά ανάμεσα σε πιστωτικό όριο και προκαταβολές',
 'Η αναδρομική δήλωση Mellon του 1927 περιγράφει κοινό πλαίσιο 750 εκατ. φράγκων από ΗΠΑ, Βρετανία και Γαλλία σε ίσα μέρη το 1918. Για το 1919–1920 αναφέρει αμερικανικές προκαταβολές 15 εκατ. δολαρίων. Τα μεγέθη έχουν διαφορετικό νόμισμα, διαφορετική κάλυψη και διαφορετική λογιστική σημασία.',
 'allied-credit-1918 us-war-advance-1919-1920'),
(1923,'Η χρηματοδότηση της προσφυγικής αποκατάστασης',
 'Στις 29 Σεπτεμβρίου το πρωτόκολλο 503 προέβλεψε αυτόνομη Επιτροπή Αποκαταστάσεως Προσφύγων και δάνειο 3 έως 6 εκατ. λιρών. Για την εξυπηρέτησή του προβλέφθηκαν δεσμευμένα δημόσια έσοδα με συμμετοχή της Διεθνούς Οικονομικής Επιτροπής. Η Ελλάδα επικύρωσε το πρωτόκολλο στις 2 Νοεμβρίου. Το εύρος του δανείου περιγράφει τον σχεδιασμό.',
 'refugee-protocol-1923 refugee-commission-1923 refugee-loan-ceiling-1923 refugee-loan-control-1923 refugee-ratification-1923'),
(1927,'Νομισματική σταθεροποίηση και εκδοτική τράπεζα',
 'Το πρωτόκολλο 1622 της 15ης Σεπτεμβρίου συνέδεσε τη σταθεροποίηση του νομίσματος με τις δημοσιονομικές εκκρεμότητες και την προσφυγική αποκατάσταση. Προέβλεπε καθαρό προϊόν δανείου έως 9 εκατ. λίρες, από τις οποίες 3 εκατ. προορίζονταν για σταθεροποίηση μέσω εξόφλησης κρατικών οφειλών. Η Ελλάδα δεσμεύτηκε να συστήσει ανεξάρτητη εκδοτική τράπεζα. Το πρωτόκολλο τέθηκε σε ισχύ στις 12 Ιανουαρίου 1928.',
 'stabilization-protocol-1927 stabilization-loan-1927 stabilization-allocation-1927 bog-commitment-1927 stabilization-force-1928')]


def chapters(c,years):
    row=c.execute("SELECT object_sha FROM collections WHERE id='master:geopolitics'").fetchone()
    if not row or row[0]!='8351bcd91c1b3e291f1d73e539d05d77e02c24fadf450cf8e6c9be33d05dc5b3':return
    for y,title,text,ids in CHAPTERS:
        if y not in years:continue
        refs=[]
        for key in ids.split():
            r=c.execute("""SELECT pk,year,source_id,label,detail,source FROM records
                WHERE collection='master:geopolitics' AND source_id=?""",('geopolitics:'+key,)).fetchone()
            if not r:break
            refs.append(dict(r))
        else:
            years[y].insert(0,dict(date=str(y),title=title,text=text,refs=refs))
