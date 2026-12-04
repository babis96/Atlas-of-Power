"""Aggregate document dating and industry categories, not people or ownership."""
import collections, hashlib, json, re, time, xml.etree.ElementTree as ET
from ekt_industrial_inventory import fetch,parse_page,SET,MAX_PAGES,NS

EDM="http://www.europeana.eu/schemas/edm/"
DC="http://purl.org/dc/elements/1.1/"
DCT="http://purl.org/dc/terms/"
PERIODS=((1821,1843),(1844,1913),(1914,1944),(1945,1973),(1974,1989),(1990,2009),(2010,2026))
SECTORS={
    "Ελαιοτριβείο":"olive_oil", "Αλευρόμυλος":"flour",
    "Σαπωνοποιείο":"soap", "Βυρσοδεψείο":"leather",
    "Νηματουργείο":"spinning","Υφαντουργείο":"textile",
    "Μηχανουργείο":"engineering","Ξυλοναυπηγική":"shipbuilding",
    "Ποτοποιία":"beverages","Αποστακτήριο":"distillery",
    "Παραγωγή ηλεκτρικής ενέργειας":"electricity",
    "Καπναποθήκη":"tobacco","Μεταλλεία σιδηρομεταλλεύματος":"mining",
    "Πυρηνελαιουργείο":"olive_residue"
}
def date_bounds(value):
    s=value.strip()
    m=re.fullmatch(r"(\d{4})(?:\s*[-–]\s*(\d{4}))?",s)
    if m: a,b=int(m[1]),int(m[2] or m[1])
    else:
        m=re.fullmatch(r"(\d{4})-\d{2}-\d{2}|\d{1,2}/\d{1,2}/(\d{4})",s)
        if not m:return None
        a=b=int(m[1] or m[2])
    if not 1821<=a<=b<=2026:return None
    return a,b

def classify_date(values):
    parsed={date_bounds(v) for v in values if v.strip()}
    if not parsed:return "missing"
    if None in parsed or len(parsed)!=1:return "ambiguous"
    a,b=next(iter(parsed))
    for lo,hi in PERIODS:
        if lo<=a<=b<=hi:return f"{lo}-{hi}"
    return "cross_period"

def analyze_page(raw):
    ids,deleted,token,total=parse_page(raw)
    root=ET.fromstring(raw); dates=collections.Counter();sectors=collections.Counter();cho_missing=0
    for rec in root.findall(".//o:ListRecords/o:record",NS):
        if rec.find("o:header",NS).get("status")=="deleted":continue
        chos=rec.findall(".//{"+EDM+"}ProvidedCHO")
        if len(chos)!=1:
            cho_missing+=1;dates["missing"]+=1;sectors["unclassified"]+=1;continue
        cho=chos[0]
        vals=[x.text or "" for x in cho if x.tag in ("{"+DC+"}date","{"+DCT+"}created")]
        dates[classify_date(vals)]+=1
        found={SECTORS[p.strip()] for x in cho.findall("{"+DC+"}subject") for p in (x.text or "",) if p.strip() in SECTORS}
        if not found:sectors["unclassified"]+=1
        else:sectors.update(found)
    if sum(dates.values())!=len(ids):raise ValueError("date accounting mismatch")
    return ids,deleted,token,total,dates,sectors,cho_missing

def collect_history(get=fetch,pause=lambda:time.sleep(1)):
    args={"verb":"ListRecords","metadataPrefix":"edm","set":SET}
    seen=set();tokens=set();hashes=[];dates=collections.Counter();sectors=collections.Counter();missing=deleted=0;expected=None
    for _ in range(MAX_PAGES):
        raw=get(args);ids,n,token,total,d,s,m=analyze_page(raw)
        if len(set(ids))!=len(ids) or seen.intersection(ids):raise ValueError("duplicate record")
        seen.update(ids);deleted+=n;dates.update(d);sectors.update(s);missing+=m;hashes.append(hashlib.sha256(raw).hexdigest())
        if total is not None:
            if expected is not None and total!=expected:raise ValueError("changed list size")
            expected=total
        if not token:
            if expected is not None and len(seen)+deleted!=expected:raise ValueError("incomplete")
            if len(seen)!=1644 or deleted!=0:raise ValueError("catalog changed; review first")
            if sum(dates.values())!=len(seen):raise ValueError("date count")
            return {"schema":1,"collection":SET,"source":"https://data-admin.ekt.gr/dataset/pandektis-industrial","license":"CC0 1.0","live_records":len(seen),"pages":len(hashes),"page_sha256":hashes,"dates":dict(dates),"subject_counts":dict(sectors),"missing_unique_cho":missing,"note":"Document dates only, not founding dates. Only explicit literal dc:date/dcterms:created and exact subject matches. Subject counts may overlap; no names, titles, digital objects or relationships retained."}
        if token in tokens:raise ValueError("repeat token")
        tokens.add(token);args={"verb":"ListRecords","resumptionToken":token};pause()
    raise ValueError("page budget exhausted")
if __name__=="__main__":print(json.dumps(collect_history(),indent=2))
