#!/usr/bin/env python3
"""TB039: verified DFIH catalogue links, not ownership or dated tenures."""
import hashlib,json,pathlib,subprocess,sys,collections
P=pathlib.Path
K="dfih_greek_financial_links"
D=P("docs/atlas-05")/(K+".json")
R=P("docs/atlas-02")
TERMS="https://dfih.fr/use"
RIGHTS="DFIH public catalogue facts reusable with citation; https://dfih.fr/cite"
ISSUERS={"2256":["CIE FRANÇAISE DES MINES DU LAURIUM","Γαλλική Εταιρεία Μεταλλείων Λαυρίου"],"2391":["BANQUE D'ATHENES","Τράπεζα Αθηνών"],"2397":["BANQUE DE SALONIQUE","Τράπεζα Θεσσαλονίκης"],"2616":["CHEMINS DE FER PIRÉE-ATHÈNES-PÉLOPONÈSE","Σιδηρόδρομοι ΣΠΑΠ"],"3034":["SOCIÉTÉ FRANCO-HELLENIQUE D'EXPLOITATION DU PORT DE SALONIQUE","Λιμένας Θεσσαλονίκης"],"10107":["SOCIETÉ ANONYME INDUSTRIELLE ET COMMERCIALE DE SALONIQUE","Βιομηχανική και Εμπορική Εταιρεία Θεσσαλονίκης"],"468":["EMPRUNTS HELLENIQUES","Ελληνικά κρατικά δάνεια"]}
ADAPTER=r''' case "dfih_catalogue":{
  if(d.schema!==1||!Array.isArray(d.rows)||d.rows.length!==c.count||d.terms!=="https://dfih.fr/use")throw Error("Invalid DFIH dataset");
  const seen=new Set();
  for(const x of d.rows){
   const person=x.kind==="person_catalogue_role",security=x.kind==="listed_security";
   if(!person&&!security||!Number.isSafeInteger(x.issuer)||!Number.isSafeInteger(x.target_id)||x.target_id<=0||x.issuer<=0||!Object.hasOwn(d.issuers,String(x.issuer)))throw Error("Invalid DFIH identity");
   const kind=person?"persons":"securities",id=x.issuer+":"+kind+":"+x.target_id;
   if(x.id!==id||seen.has(id)||x.source!=="https://dfih.fr/issuers/"+x.issuer+"/"+kind||x.url!=="https://dfih.fr/"+kind+"/"+x.target_id||typeof x.label!=="string"||!x.label.trim()||typeof x.role!=="string"||!x.role.trim())throw Error("Invalid DFIH link");
   seen.add(id);
   const names=d.issuers[String(x.issuer)];
   add(id,x.label+" — "+names[1],x.role+" · "+(person?"Καταλογογραφική διοικητική σχέση, άγνωστη θητεία, όχι ιδιοκτησία":"Καταλογογραφημένος τίτλος, όχι κάτοχος, τιμή ή εγγύηση"),x.source,{year:null,rights:c.rights,terms:d.terms,attribution:"Data for Financial History (DFIH), Paris School of Economics; "+x.url,status:x.kind,keywords:[...names,x.url,x.issuer,x.target_id,x.scope,"χρηματοπιστωτικό δίκτυο DFIH"]});
  }
 }break;
'''
def read(p):return json.loads(P(p).read_bytes())
def write(p,d):P(p).write_text(json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
def git(*a):return subprocess.check_output(["git",*a],text=True).strip()
def normalize(p):
    raw=P(p).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="f272431c40b4e6010b9b65345e888843a8b3a2f4e57fbf4dfc4ca3b9ec1a6481"
    a=json.loads(raw);assert a["rights"]==TERMS and not a["failures"] and not a["stopped_for_access"] and len(a["acquisition"])==14
    rows=[];seen=set();persons=set();securities=set();counts=collections.Counter()
    for x in a["rows"]:
        person="person_id" in x
        kind="persons" if person else "securities"
        n=x["person_id" if person else "security_id"];i=x["issuer"]
        assert type(i) is int and str(i) in ISSUERS and type(n) is int and n>0
        ident=f"{i}:{kind}:{n}"
        assert ident not in seen;seen.add(ident)
        assert x["source"]==f"https://dfih.fr/issuers/{i}/{kind}" and x["url"]==f"https://dfih.fr/{kind}/{n}"
        label=x["name" if person else "display_label"];role=x["role_label"] if person else "Listed security"
        assert label.strip() and role.strip()
        (persons if person else securities).add(n);counts[(i,kind)]+=1
        rows.append(dict(id=ident,issuer=i,target_id=n,kind="person_catalogue_role" if person else "listed_security",label=label,role=role,scope=x["scope"],source=x["source"],url=x["url"]))
    assert len(rows)==386 and len(persons)==231 and len(securities)==147 and sum(x["kind"]=="person_catalogue_role" for x in rows)==239
    for x in a["acquisition"]:assert counts[(x["issuer"],x["kind"])]==x["count"]
    assert not D.exists()
    write(D,dict(schema=1,terms=TERMS,rights=RIGHTS,issuers=ISSUERS,rows=rows,acquisition=dict(run=47914516650,artifact=16102812138,sha256=hashlib.sha256(raw).hexdigest(),pages=a["acquisition"])))
    p=R/"search-core.js";s=p.read_text();anchor=' case "external_economics":'
    assert s.count(anchor)==1 and 'case "dfih_catalogue"' not in s
    p.write_text(s.replace(anchor,ADAPTER+anchor),encoding="utf-8")
def register():
    ref=git("rev-parse","HEAD");d=read(D);c,s,i=[read(R/p) for p in ("collections.json","sources.json","research-intake.json")]
    assert len(c["collections"])==270 and sum(x["count"] for x in c["collections"])==525038 and len(s["entries"])==13690 and len(i["entries"])==181
    assert K not in {x["id"] for x in c["collections"]}
    blob=git("rev-parse",ref+":"+str(D));assert git("hash-object",str(D))==blob
    label="DFIH — ελληνικά χρηματοπιστωτικά δίκτυα"
    c["collections"].append(dict(id=K,label=label,path=str(D).removeprefix("docs/"),adapter="dfih_catalogue",domain="economy",commit=ref,blob=blob,rights=RIGHTS,count=386,unit="catalogue_links",origin_path=str(D)))
    s["entries"].extend(dict(id=K+":"+x["id"],collection=K,url=x["source"],rights=RIGHTS,terms=TERMS,kind="financial_catalogue_link") for x in d["rows"]);s["counts"][K]=386
    i["entries"].append(dict(id=K.replace("_","-"),title=label,url="https://dfih.fr/",domain="economy",coverage="Historical yearbooks; undated links",scope="239 person-issuer catalogue links and 147 listed securities; no ownership, dates, guarantees or actual prices inferred",status="integrated",rights=RIGHTS,collection=K,provenance={"type":"financial_catalogue_link","batch":"ATLAS-MASTER-TB-039"},retrieval="Pinned artifact, SHA-256, independently checked identities and counts",evidence={"artifact":16102812138,"data_commit":ref,"rows":386}))
    assert len({x["id"] for x in s["entries"]})==len(s["entries"])==14076
    for n,v in zip(("collections.json","sources.json","research-intake.json"),(c,s,i)):write(R/n,v)
if __name__=="__main__":
    if sys.argv[1]=="normalize":normalize(sys.argv[2])
    elif sys.argv[1]=="register":register()
    else:raise ValueError("invalid mode")
