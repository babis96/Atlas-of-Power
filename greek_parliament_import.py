"""Pinned Greek parliamentary records; no name-only identity merges."""
import argparse,csv,hashlib,io,json,sqlite3,urllib.request,base64,os
from datetime import datetime
from atlas import SCHEMA
UPSTREAM="Dritsa-Konstantina/Greek_Parliament_Proceedings_Dataset"
FILES={
"governments_1989onwards.csv":("359b881b5cc3fd4a666aa2ca65cc37c09099441a",("gov_name","date_from","date_to","gov_url")),
"formatted_roles_gov_members_data.csv":("8429847f9c9eaf07f7e1592703b666b522e58708",("member_name","role","role_start_date","role_end_date","gender")),
"parl_members_activity_1989onwards_with_gender.csv":("4b9913ba28f68d1a429ad8e0d5b37fc719dac05a",("member_name","member_start_date","member_end_date","political_party","administrative_region","gender")),
"extra_roles_manually_collected.csv":("e8c56988c6603be554c383072a95ed514875d702",("member_name","role","role_start_date","role_end_date","gender"))}
# Exact four blobs verified against CC BY 4.0 Zenodo DOI 10.5281/zenodo.7005201 in run 47373202539.
APPROVED_BLOBS=frozenset(sha for sha,_ in FILES.values())
def blob_sha(data):
    return hashlib.sha1(("blob "+str(len(data))+"\\0").encode().replace(b"\\0",bytes([0]))+data).hexdigest()
def download(sha):
    req=urllib.request.Request("https://api.github.com/repos/"+UPSTREAM+"/git/blobs/"+sha,headers={"User-Agent":"Atlas-of-Power/1.0","Accept":"application/vnd.github+json"})
    token=os.environ.get("GITHUB_TOKEN")
    if token: req.add_header("Authorization","Bearer "+token)
    with urllib.request.urlopen(req,timeout=60) as response:
        payload=json.load(response)
    data=base64.b64decode(payload["content"])
    if blob_sha(data)!=sha: raise ValueError("blob integrity mismatch")
    return data
def parse(data,fields):
    reader=csv.DictReader(io.StringIO(data.decode("utf-8-sig"),newline=""))
    if tuple(reader.fieldnames or ())!=fields: raise ValueError("unexpected CSV schema")
    for line,row in enumerate(reader,2):
        if None in row or any(v is None for v in row.values()): raise ValueError("malformed CSV row")
        if any(v.strip() for v in row.values()): yield line,row
def setup(db):
    db.executescript(SCHEMA)
    db.execute("""CREATE TABLE IF NOT EXISTS greek_history_records(
        blob_sha TEXT NOT NULL, filename TEXT NOT NULL, row_number INTEGER NOT NULL,
        payload TEXT NOT NULL, source_url TEXT NOT NULL,
        PRIMARY KEY(blob_sha,row_number))""")
    db.execute("""CREATE TABLE IF NOT EXISTS greek_history_identity_links(
        blob_sha TEXT NOT NULL,row_number INTEGER NOT NULL,person_id TEXT NOT NULL REFERENCES people(id),
        evidence_url TEXT NOT NULL, PRIMARY KEY(blob_sha,row_number),
        FOREIGN KEY(blob_sha,row_number) REFERENCES greek_history_records(blob_sha,row_number))""")
def date_iso(value):
    value=value.strip()
    if not value: return None
    for fmt in ("%Y-%m-%d","%d/%m/%Y"):
        try: return datetime.strptime(value,fmt).date().isoformat()
        except ValueError: pass
    raise ValueError("invalid historical date")

def normalize(filename,row):
    if filename=="governments_1989onwards.csv":
        kind,name,role,start,end="government",row["gov_name"],None,row["date_from"],row["date_to"]
    elif filename=="parl_members_activity_1989onwards_with_gender.csv":
        kind,name,role,start,end="parliamentary_activity",row["member_name"],None,row["member_start_date"],row["member_end_date"]
    else:
        kind,name,role,start,end="government_role" if filename=="formatted_roles_gov_members_data.csv" else "additional_role",row["member_name"],row["role"],row["role_start_date"],row["role_end_date"]
    start,end=date_iso(start),date_iso(end)
    if not name.strip() or (start and end and start>end): raise ValueError("invalid historical interval or name")
    return kind,name.strip(),role,start,end

def normalize_staged(db):
    db.execute("""CREATE TABLE IF NOT EXISTS greek_history_normalized(
        blob_sha TEXT NOT NULL,row_number INTEGER NOT NULL,kind TEXT NOT NULL,
        name TEXT NOT NULL,role TEXT,starts TEXT,ends TEXT,
        PRIMARY KEY(blob_sha,row_number),
        FOREIGN KEY(blob_sha,row_number) REFERENCES greek_history_records(blob_sha,row_number))""")
    db.execute("""CREATE TABLE IF NOT EXISTS greek_history_rejected(
        blob_sha TEXT NOT NULL,row_number INTEGER NOT NULL,reason TEXT NOT NULL,
        PRIMARY KEY(blob_sha,row_number),
        FOREIGN KEY(blob_sha,row_number) REFERENCES greek_history_records(blob_sha,row_number))""")
    with db:
        for sha,filename,n,payload in db.execute("SELECT blob_sha,filename,row_number,payload FROM greek_history_records").fetchall():
            if filename not in FILES or sha not in APPROVED_BLOBS: continue
            try:
                fields=normalize(filename,json.loads(payload))
            except ValueError as exc:
                db.execute("INSERT OR REPLACE INTO greek_history_rejected VALUES (?,?,?)",(sha,n,str(exc)))
                continue
            db.execute("INSERT OR IGNORE INTO greek_history_normalized VALUES (?,?,?,?,?,?,?)",(sha,n,*fields))

def ingest(db,filename,data):
    sha,fields=FILES[filename]
    if blob_sha(data)!=sha: raise ValueError("blob integrity mismatch")
    if sha not in APPROVED_BLOBS: raise PermissionError("exact blob license not approved")
    rows=list(parse(data,fields))
    setup(db)
    url="https://api.github.com/repos/"+UPSTREAM+"/git/blobs/"+sha
    with db:
        db.executemany("INSERT OR IGNORE INTO greek_history_records VALUES (?,?,?,?,?)",
            [(sha,filename,n,json.dumps(row,ensure_ascii=False,sort_keys=True),url) for n,row in rows])
    return len(rows)
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",default="data/atlas.sqlite")
    p.add_argument("--inspect",action="store_true")
    a=p.parse_args()
    if not a.inspect and any(sha not in APPROVED_BLOBS for sha,_ in FILES.values()):
        raise SystemExit("Import blocked: exact blob licensing not approved")
    for name,(sha,fields) in FILES.items():
        data=download(sha)
        if a.inspect:
            print(name,len(list(parse(data,fields))))
        else:
            with sqlite3.connect(a.db) as db: print(name,ingest(db,name,data))
    if not a.inspect:
        with sqlite3.connect(a.db) as db: normalize_staged(db)
if __name__=="__main__": main()
