
from pathlib import Path
from datetime import datetime
from contextlib import closing
from collections import Counter,defaultdict
import os,sys,re,json,base64,hashlib
import socket,struct,tempfile,time
import urllib.request,urllib.parse
import sqlite3,subprocess,shutil,types

ROOT=Path.home()/"Documents"/"Codex"/"Atlas-Workstation"

BASE="http://127.0.0.1:8765"

http=urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)

sys.path.insert(0,str(ROOT))

NIBID=(
    "src:18c309cb39f8d52776aa061b7fea6cd2f"
    "610d63b93b784b0a25e7903a928022d"
)

PEER=(
    "src:1c82da1f308bd69c8ff8ab8277a2e792d"
    "599327db22af5712bfddc9f116b6b04"
)

EXPECTED={
    "atlas_knowledge.py":"8b99c0d0eadea32b0b8df15c52bad5af42c16f29a77ae6a852fc4ff545a14c9e",
    "atlas.py":"5949cda01a65f4b71b01bae305e33f026e4065b33c0297cbf2b5b7b4a2cb1b62",
    "web/app.js":"459423f45b298ccb268965184e8611b2cbfb418740bcfbaa8284cc1e555a9e6c",
    "web/index.html":"4f9074ae1f526783b4ebe7a4aa70c839066ba6d288cdf46329d872db77409642",
    "web/style.css":"8588c6233d8553787788916abd84d5ef2f008cf7717a2c5b1044844daa5df8ba"
}


def fetch(url):

    if url.startswith("/"):
        url=BASE+url

    req=urllib.request.Request(
        url,
        headers={
            "Cache-Control":"no-cache",
            "Accept-Encoding":"identity"
        }
    )

    with http.open(req,timeout=90) as f:
        return f.read()


def api(name,params=None):

    return json.loads(fetch(
        "/api/"+name+"?"+
        urllib.parse.urlencode(params or {})
    ))


def get(params):
    return api("knowledge",params)


def server_identity():

    cmd=(
        "$p=@(Get-NetTCPConnection "
        "-LocalPort 8765 -State Listen "
        "-ErrorAction Stop | "
        "Select-Object -ExpandProperty OwningProcess "
        "-Unique); "
        "if($p.Count -ne 1){throw 'Ambiguous server'}; "
        "Get-CimInstance Win32_Process "
        "-Filter ('ProcessId='+$p[0]) | "
        "Select-Object ProcessId,Name,CommandLine,"
        "ExecutablePath | ConvertTo-Json -Compress"
    )

    raw=subprocess.check_output(
        [
            "powershell.exe","-NoProfile",
            "-Command",cmd
        ],
        timeout=30
    )

    result=json.loads(raw.decode("utf-8-sig"))

    assert result["Name"].lower()=="python.exe"

    assert re.search(
        r"\s-B\s+atlas\.py\s+serve\s*$",
        result["CommandLine"]
    )

    return result


def atomic_write(path,blob):

    fd,tmp=tempfile.mkstemp(
        prefix=".atlas40-",
        dir=path.parent
    )

    try:
        with os.fdopen(fd,"wb") as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())

        os.replace(tmp,path)

    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


class CDP:

    def __init__(self,url):

        u=urllib.parse.urlsplit(url)

        assert u.scheme=="ws"

        assert u.hostname in (
            "127.0.0.1","localhost"
        )

        self.sock=socket.create_connection(
            (u.hostname,u.port),timeout=100
        )

        self.stream=self.sock.makefile("rb")

        self.seq=0
        self.errors=[]
        self.responses=[]

        key=base64.b64encode(
            os.urandom(16)
        ).decode("ascii")

        path=u.path

        if u.query:
            path+="?"+u.query

        request=(
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {u.hostname}:{u.port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )

        self.sock.sendall(request.encode("ascii"))

        status=self.stream.readline()

        assert b" 101 " in status,status

        headers={}

        while True:

            line=self.stream.readline()

            if line in (b"\r\n",b""):
                break

            name,value=line.decode("latin1").split(":",1)

            headers[name.lower()]=value.strip()

        expected=base64.b64encode(
            hashlib.sha1(
                (
                    key+
                    "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
                ).encode("ascii")
            ).digest()
        ).decode("ascii")

        assert headers.get(
            "sec-websocket-accept"
        )==expected

    def exact(self,n):

        data=self.stream.read(n)

        if len(data)!=n:
            raise EOFError("Chrome connection closed")

        return data

    def send(self,data,opcode=1):

        if isinstance(data,str):
            data=data.encode("utf-8")

        length=len(data)

        header=bytes([0x80|opcode])

        if length<126:

            header+=bytes([0x80|length])

        elif length<=65535:

            header+=bytes([0x80|126])
            header+=struct.pack(">H",length)

        else:

            header+=bytes([0x80|127])
            header+=struct.pack(">Q",length)

        mask=os.urandom(4)

        payload=bytes(
            x^mask[i%4]
            for i,x in enumerate(data)
        )

        self.sock.sendall(
            header+mask+payload
        )

    def recv(self):

        pieces=[]

        while True:

            h=self.exact(2)

            final=bool(h[0]&128)
            opcode=h[0]&15
            masked=bool(h[1]&128)

            length=h[1]&127

            if length==126:
                length=struct.unpack(
                    ">H",self.exact(2)
                )[0]

            elif length==127:
                length=struct.unpack(
                    ">Q",self.exact(8)
                )[0]

            assert length<=64*1024*1024

            mask=self.exact(4) if masked else None

            data=self.exact(length)

            if mask:

                data=bytes(
                    x^mask[i%4]
                    for i,x in enumerate(data)
                )

            if opcode==8:
                raise EOFError("WebSocket closed")

            if opcode==9:
                self.send(data,10)
                continue

            if opcode==10:
                continue

            pieces.append(data)

            if final:
                return json.loads(
                    b"".join(pieces)
                )

    def call(self,method,params=None):

        self.seq+=1
        id=self.seq

        self.send(json.dumps({
            "id":id,
            "method":method,
            "params":params or {}
        }))

        while True:

            msg=self.recv()

            if msg.get("id")==id:

                if "error" in msg:

                    raise RuntimeError(
                        str(msg["error"])
                    )

                return msg.get("result",{})

            event=msg.get("method")
            p=msg.get("params",{})

            if event=="Runtime.exceptionThrown":

                self.errors.append(
                    p.get("exceptionDetails",p)
                )

            if event=="Network.responseReceived":

                r=p["response"]

                if "/api/" in r["url"]:

                    self.responses.append({
                        "url":r["url"],
                        "status":r["status"]
                    })

    def ev(self,expression):

        result=self.call(
            "Runtime.evaluate",
            {
                "expression":expression,
                "awaitPromise":True,
                "returnByValue":True
            }
        )

        if "exceptionDetails" in result:

            raise RuntimeError(
                str(result["exceptionDetails"])
            )

        return result.get(
            "result",{}
        ).get("value")

    def close(self):

        self.stream.close()
        self.sock.close()


def wait(c,expression,label,timeout=60):

    end=time.monotonic()+timeout
    last=None

    while time.monotonic()<end:

        try:

            if c.ev(expression):

                print(label+": PASS")
                return

        except RuntimeError as e:

            last=str(e)

        time.sleep(.15)

    raise AssertionError(
        label+" TIMEOUT: "+str(last)
    )


def click(c,selector):

    result=c.ev(
        "(async()=>{const e=document.querySelector("
        +json.dumps(selector)+
        ");if(!e||e.disabled)return false;"
        "e.scrollIntoView({block:'center'});"
        "e.click();await new Promise(r=>setTimeout(r,150));"
        "return true})()"
    )

    assert result,(
        "Cannot click "+selector
    )


def previous_scenarios(c):

    # Replacement smoke tests.
    # Not a reconstruction of the lost original suites.

    wait(
        c,
        "document.querySelector('#atlas-start')"
        "?.dataset.ready==='true'",
        "ENTITY-FIRST HOME"
    )

    c.ev(
        "(async()=>{await AG30.open("+
        json.dumps(NIBID)+");return true})()"
    )

    wait(
        c,
        "document.querySelector('.aw31-profile-trail')"
        "?.dataset.entityId==="+json.dumps(NIBID),
        "EXACT LEGACY PROFILE"
    )

    required=[
        "overview","network","graph",
        "ownership","finance","identity",
        "documents","claims","audit",
        "quantitative","capital","financial-cube",
        "temporal","network-math","historical-system"
    ]

    for tab in required:

        selector=(
            'button[data-atlas-tab="'+tab+'"]'
        )

        assert c.ev(
            "!!document.querySelector("
            +json.dumps(selector)+")"
        ),tab

    print("ALL 15 LEGACY PROFILE ROUTES PRESENT: PASS")

    ready={
        "capital":
            ".ac34-continuations[data-ready=true]",

        "financial-cube":
            ".ac35[data-ready=true]",

        "temporal":
            ".at36[data-ready=true]",

        "network-math":
            ".an37[data-ready=true]",

        "historical-system":
            ".as38[data-ready=true]"
    }

    for tab in required:

        click(
            c,
            'button[data-atlas-tab="'+tab+'"]'
        )

        if tab in ready:

            wait(
                c,
                "!!document.querySelector("+
                json.dumps(ready[tab])+")",
                "LEGACY ENGINE "+tab,
                timeout=90
            )

        else:

            time.sleep(.25)

    assert not c.errors,c.errors

    assert not [
        x for x in c.responses
        if x["status"]>=400
    ],c.responses

    print("INDEPENDENT LEGACY BROWSER SMOKE: PASS")


def browser_qa():

    paths=[
        Path(os.environ.get(
            "ProgramFiles","C:/Program Files"
        ))/"Google/Chrome/Application/chrome.exe",

        Path(os.environ.get(
            "ProgramFiles(x86)","C:/Program Files (x86)"
        ))/"Google/Chrome/Application/chrome.exe",

        Path(os.environ.get(
            "LOCALAPPDATA",""
        ))/"Google/Chrome/Application/chrome.exe"
    ]

    chrome=next(
        (str(p) for p in paths if p.is_file()),
        shutil.which("chrome")
    )

    assert chrome,"Chrome unavailable"

    temp=tempfile.mkdtemp(
        prefix="atlas40-browser-"
    )

    profile=Path(temp)

    process=None
    c=None

    try:

        process=subprocess.Popen(
            [
                chrome,
                "--headless=new",
                "--remote-debugging-port=0",
                "--user-data-dir="+temp,
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-background-networking",
                "--disable-extensions",
                "--disable-sync",
                "--no-proxy-server",
                "about:blank"
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        portfile=profile/"DevToolsActivePort"

        end=time.monotonic()+45

        while not portfile.exists():

            assert process.poll() is None

            assert time.monotonic()<end,(
                "Chrome DevTools startup timeout"
            )

            time.sleep(.2)

        port=int(
            portfile.read_text().splitlines()[0]
        )

        pages=json.loads(fetch(
            f"http://127.0.0.1:{port}/json/list"
        ))

        page=next(
            p for p in pages
            if p["type"]=="page"
        )

        c=CDP(page["webSocketDebuggerUrl"])

        for domain in (
            "Page","Runtime","Network"
        ):

            c.call(domain+".enable")

        c.call(
            "Page.navigate",
            {"url":BASE+"?qa40=1"}
        )

        wait(
            c,
            "typeof AG40!=='undefined'",
            "WORKSPACE JAVASCRIPT INITIALIZATION"
        )

        qa_namespace["run_browser"](c)

        assert not c.errors,c.errors

        assert not [
            r for r in c.responses
            if r["status"]>=400
        ],c.responses

        print("BROWSER API RESPONSES:",len(c.responses))
        print("BROWSER JAVASCRIPT ERRORS:",c.errors)

        screenshot=c.call(
            "Page.captureScreenshot",
            {"format":"png"}
        )

        logdir=ROOT/"runtime-logs"

        logdir.mkdir(exist_ok=True)

        path=logdir/(
            "atlas41_ontology_"+
            datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )+".png"
        )

        path.write_bytes(
            base64.b64decode(screenshot["data"])
        )

        print("QA SCREENSHOT:",path)

    finally:

        if c is not None:

            try:
                c.call("Browser.close")
            except Exception:
                pass

            c.close()

        if process is not None:

            if process.poll() is None:

                process.terminate()

                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

        shutil.rmtree(
            profile,ignore_errors=True
        )


BROWSER40='\n\n_previous_run_browser_40=run_browser\n\ndef run_browser(c):\n\n    c.call(\n        "Page.addScriptToEvaluateOnNewDocument",\n        {\n            "source":\n                "window.__atlas40Classic=true;"\n        }\n    )\n\n    c.ev(\n        "window.__atlas40Classic=true;"\n        "if(typeof AG40!==\'undefined\')AG40.refresh();"\n        "true"\n    )\n\n    _previous_run_browser_40(c)\n\n    print("REPLACEMENT LEGACY SMOKE SCENARIOS: PASS")\n\n    print("=== ATLAS 4.0 GUIDED WORKSPACE QA ===")\n\n    peer40=(\n        "src:1c82da1f308bd69c8ff8ab8277a2e792d"\n        "599327db22af5712bfddc9f116b6b04"\n    )\n\n    c.ev(\n        "window.__atlas40Classic=false;"\n        "AG40.refresh();true"\n    )\n\n    def open40(eid):\n\n        c.ev(\n            "(async()=>{await AG30.open("+\n            json.dumps(eid)+");return true})()"\n        )\n\n        wait(\n            c,\n            "document.querySelector("\n            "\'.a40-profile-navigation\')"\n            "?.dataset.entityId==="+json.dumps(eid),\n            "GUIDED PROFILE "+eid[:16]\n        )\n\n    open40(NIBID)\n\n    assert c.ev(\n        "document.querySelectorAll("\n        "\'.a40-task-nav button\').length"\n    )==5\n\n    assert c.ev(\n        "document.querySelectorAll("\n        "\'button.a40-hidden-tab\').length"\n    )>0\n\n    print("FIVE TASK-ORIENTED RESEARCH AREAS: PASS")\n\n    click(\n        c,\n        \'.a40-task-nav [data-a40-group="economy"]\'\n    )\n\n    assert c.ev(\n        "!document.querySelector("\n        "\'button[data-atlas-tab=ownership]\')"\n        ".classList.contains(\'a40-hidden-tab\')"\n    )\n\n    assert c.ev(\n        "document.querySelector("\n        "\'button[data-atlas-tab=network]\')"\n        ".classList.contains(\'a40-hidden-tab\')"\n    )\n\n    print("CONTEXTUAL TOOL NAVIGATION: PASS")\n\n    click(c,\'.a40-classic\')\n\n    assert c.ev(\n        "document.querySelectorAll("\n        "\'button.a40-hidden-tab\').length"\n    )==0\n\n    click(c,\'.a40-classic\')\n\n    print("ALL EXISTING TOOLS REMAIN ACCESSIBLE: PASS")\n\n    click(c,\'.a40-pin\')\n\n    open40(peer40)\n\n    click(c,\'.a40-pin\')\n\n    assert c.ev(\n        "JSON.parse(localStorage.getItem("\n        "\'atlas.research.case.v40\')).members.length"\n    )==2\n\n    print("CROSS-PROFILE RESEARCH MEMBERSHIP: PASS")\n\n    c.ev("view(\'atlas-start\');true")\n\n    wait(\n        c,\n        "!!document.querySelector(\'.a40-home\')",\n        "RESEARCH WORKSPACE HOME"\n    )\n\n    assert c.ev(\n        "document.querySelectorAll("\n        "\'.a40-home .a40-member\').length"\n    )==2\n\n    c.ev("""\n        (()=>{\n            for(const [k,v] of Object.entries({\n                question:\'NIBID ownership comparison\',\n                a:\'1964\',\n                b:\'1974\'\n            })){\n                const field=document.querySelector(\n                    \'.a40-home [data-a40-field="\'+k+\'"]\'\n                );\n                field.value=v;\n                field.dispatchEvent(\n                    new Event(\'input\',{bubbles:true})\n                );\n            }\n            return true;\n        })()\n    """)\n\n    assert c.ev(\n        "JSON.parse(localStorage.getItem("\n        "\'atlas.research.case.v40\')).question"\n    )=="NIBID ownership comparison"\n\n    print("PERSISTENT RESEARCH QUESTION: PASS")\n\n    click(c,\'.a40-home .a40-run\')\n\n    d=api("knowledge",{\n        "mode":"research_bundle",\n        "id":NIBID,\n        "members":NIBID+"|"+peer40,\n        "a":"1964",\n        "b":"1974",\n        "radius":"1"\n    })\n\n    wait(\n        c,\n        "document.querySelector(\'.ar39\')"\n        "?.dataset.fingerprint==="\n        +json.dumps(d["fingerprint"])+\n        "&&document.querySelector(\'.ar39\')"\n        ".dataset.ready===\'true\'",\n        "END-TO-END RESEARCH WORKFLOW",\n        timeout=90\n    )\n\n    assert d["consistent"]\n\n    assert c.ev(\n        "document.querySelector(\'.as38\')"\n        ".dataset.members"\n    )=="2"\n\n    print("WORKSPACE TO HISTORICAL SYSTEM BRIDGE: PASS")\n    print("WORKSPACE TO INTEGRATED ENGINE BRIDGE: PASS")\n    print("REAL ANALYSIS MANIFEST MATCH: PASS")\n\n    c.call("Page.navigate",{\n        "url":BASE+"?workspace40=1"\n    })\n\n    wait(\n        c,\n        "document.querySelector(\'.a40-home\')"\n        "?.querySelectorAll(\'.a40-member\').length===2",\n        "RESEARCH CASE AFTER RELOAD"\n    )\n\n    assert c.ev(\n        "document.querySelector("\n        "\'.a40-home [data-a40-field=question]\').value"\n    )=="NIBID ownership comparison"\n\n    assert c.ev(\n        "document.querySelector("\n        "\'.a40-home [data-a40-field=a]\').value"\n    )=="1964"\n\n    print("RESEARCH QUESTION AND MEMBERS RESTORED: PASS")\n\n    assert not c.errors\n\n    assert not [\n        r for r in c.responses\n        if r["status"]>=400\n    ]\n\n    print("ATLAS 4.0 GUIDED WORKSPACE BROWSER QA: PASS")\n'



EXTENSION=r"""

# ATLAS 4.1 CANONICAL ONTOLOGY PROJECTION

from contextlib import closing
from collections import Counter,defaultdict
from pathlib import Path
import sqlite3,json,re,hashlib

_read40_ontology=read

O41_VERSION='4.1.0'

O41_TABLES=(
    'relation','event','interest','money','observation'
)

O41_SCHEMA='''
CREATE TABLE ontology_projection_41(
    claim_id TEXT PRIMARY KEY REFERENCES claim(id),
    relation_id TEXT REFERENCES relation(id),
    interest_id TEXT REFERENCES interest(id),
    observation_id TEXT REFERENCES observation(id),
    stage TEXT NOT NULL,
    period_json TEXT NOT NULL,
    reasons_json TEXT NOT NULL,
    raw_sha256 TEXT NOT NULL,
    CHECK(length(raw_sha256)=64)
)
'''

def o41_observation(r,raw):

    if (
        r['record_kind']!='financial_observation'
        or r['object'] is not None
    ):
        return None

    if (
        raw.get('period_kind')!='annual'
        or raw.get('unit')!='minor_currency_units'
    ):
        return None

    y=raw.get('year')

    if type(y) is not int or not 1<=y<=9999:
        return None

    if any(
        raw.get(k) is not None
        for k in (
            'date','start','end','end_year',
            'period_start','period_end',
            'line_id','accounting_side',
            'price_basis','scenario','denominator',
            'aggregation_scope','basis'
        )
    ):
        return None

    vals=[
        raw.get(k)
        for k in (
            'metric','currency',
            'perimeter','accounting_basis'
        )
    ]

    if not all(
        isinstance(v,str) and v.strip()
        for v in vals
    ):
        return None

    if not re.fullmatch('[A-Z]{3}',vals[1]):
        return None

    status=raw.get('observation_status')
    value=raw.get('value_minor')

    if status=='observed':

        if (
            type(value) is not int
            or not -(2**63)<=value<2**63
        ):
            return None

    elif status in ('missing','suppressed'):

        if value is not None:
            return None

    else:

        return None

    if (
        raw.get('value') is not None
        or raw.get('amount') is not None
    ):
        return None

    return (
        (
            r['subject'],
            vals[0],y,vals[1],vals[2],vals[3]
        ),
        value,
        status
    )


def o41_interest(r,raw,ownership):

    if (
        r['predicate']!='reported_shareholding'
        or raw.get('evidence_status')!='observed_shareholding'
    ):
        return None

    if ownership.classify(r,raw)!=('equity',1):
        return None

    cls=raw.get('share_class')

    if not isinstance(cls,str) or not cls.strip():
        return None

    pct=econ_number(raw.get('share_percent'))

    if (
        pct is None
        or not 0<=pct<=100
        or (pct*100).denominator!=1
    ):
        return None

    basis=json.dumps({
        'reported_share_class':cls,
        'reported_basis':raw.get('basis'),
        'reported_denominator':raw.get('denominator')
    },sort_keys=True,ensure_ascii=False)

    return basis,int(pct*100)


def o41_year_bounds(period):

    if period['kind']!='tenure':
        return (None,None,None,None)

    years=tuple(
        T36Date.fromordinal(v).year
        for v in period['start']+period['end']
    )

    a,b,c,d=years

    # The original TB-064 schema requires these
    # strict year-bound inequalities.

    if a<=b and c<=d and a<d and b<c:
        return years

    return (None,None,None,None)


def o41_counts(c):

    return {
        t:c.execute(
            'SELECT count(*) FROM '+t
        ).fetchone()[0]
        for t in O41_TABLES
    }


def o41_build(c):

    import atlas_ownership as ownership

    c.row_factory=sqlite3.Row

    assert not any(o41_counts(c).values()),(
        'Canonical tables already populated'
    )

    c.execute(O41_SCHEMA)

    c.execute('''
        CREATE INDEX ontology41_stage
        ON ontology_projection_41(stage)
    ''')

    sql=DOSSIER_SQL.replace(
        'WHERE c.subject=? OR c.object=?',
        'WHERE 1=1'
    )

    assert sql!=DOSSIER_SQL

    reasons=Counter()
    observations=defaultdict(list)

    for r in c.execute(sql):

        raw=json.loads(r['raw'])
        cid=r['id']

        rel=None
        intr=None
        obs=None

        notes=[]

        stage=econ_stage(r)

        period=t36_period(
            raw,t36_role(r,raw)
        )

        eligible=(
            r['polarity']==1
            and raw.get('graph_eligible') is not False
        )

        if not eligible:

            notes.append(
                'negative_or_graph_excluded'
            )

        if (
            eligible
            and r['record_kind']=='relation'
            and r['object']
            and r['subject']!=r['object']
        ):

            rel='rel:'+cid

            bounds=o41_year_bounds(period)

            c.execute(
                'INSERT INTO relation VALUES(?,?,?,?,?,?)',
                (rel,cid,*bounds)
            )

            if period['kind']=='tenure' and bounds[0] is None:

                notes.append(
                    'interval_not_representable_in_year_schema'
                )

            if period['kind']=='point':

                notes.append(
                    'point_date_preserved_in_projection'
                )

            if (
                r['subject_kind']=='unresolved_name'
                or r['object_kind']=='unresolved_name'
            ):

                notes.append(
                    'unresolved_identity_preserved'
                )

            result=o41_interest(
                r,raw,ownership
            )

            if result is not None:

                basis,bps=result

                c.execute(
                    'INSERT INTO interest VALUES(?,?,?,?)',
                    (rel,'equity',basis,bps)
                )

                intr=rel

            elif r['predicate']=='reported_shareholding':

                notes.append(
                    'interest_requires_explicit_exact_basis'
                )

        elif r['record_kind']=='relation':

            notes.append(
                'relation_not_projected'
            )

        if (
            eligible
            and r['record_kind']=='financial_observation'
        ):

            candidate=o41_observation(r,raw)

            if candidate:

                key,value,status=candidate

                observations[key].append(
                    (cid,value,status)
                )

                notes.append(
                    'observation_pending_uniqueness_check'
                )

            else:

                notes.append(
                    'observation_scope_or_unit_incomplete'
                )

        if stage in (
            'request','proposal','approved',
            'signed','authorized','disbursed',
            'conditional','unspecified_operation'
        ):

            notes.append(
                'event_candidate_requires_explicit_event_identity'
            )

            if raw.get('amount') is not None:

                notes.append(
                    'money_candidate_original_amount_retained'
                )

        if not notes:

            notes.append('claim_retained')

        c.execute('''
            INSERT INTO ontology_projection_41
            VALUES(?,?,?,?,?,?,?,?)
        ''',(
            cid,rel,intr,obs,stage,

            json.dumps(
                period,sort_keys=True
            ),

            json.dumps(
                notes,ensure_ascii=False
            ),

            hashlib.sha256(
                r['raw'].encode('utf-8')
            ).hexdigest()
        ))

    for key,items in observations.items():

        for cid,value,status in items:

            row=c.execute('''
                SELECT reasons_json
                FROM ontology_projection_41
                WHERE claim_id=?
            ''',(cid,)).fetchone()

            notes=json.loads(row[0])

            notes.remove(
                'observation_pending_uniqueness_check'
            )

            if len(items)!=1:

                notes.append(
                    'observation_duplicate_or_conflicting_key'
                )

                oid=None

            else:

                oid='obs:'+cid

                entity,metric,y,currency,perimeter,basis=key

                c.execute('''
                    INSERT INTO observation
                    VALUES(?,?,?,?,?,?,?,?,?,?)
                ''',(
                    oid,entity,metric,y,value,
                    currency,perimeter,basis,status,cid
                ))

                notes.append(
                    'observation_projected'
                )

            c.execute('''
                UPDATE ontology_projection_41
                SET observation_id=?,reasons_json=?
                WHERE claim_id=?
            ''',(
                oid,json.dumps(notes),cid
            ))

    for row in c.execute(
        'SELECT reasons_json FROM ontology_projection_41'
    ):

        reasons.update(
            json.loads(row[0])
        )

    return dict(
        counts=o41_counts(c),
        reasons=dict(reasons),
        total=c.execute('''
            SELECT count(*)
            FROM ontology_projection_41
        ''').fetchone()[0]
    )


def o41_verify(c):

    assert c.execute(
        'PRAGMA integrity_check'
    ).fetchone()[0]=='ok'

    assert not list(
        c.execute('PRAGMA foreign_key_check')
    )

    total=c.execute(
        'SELECT count(*) FROM claim'
    ).fetchone()[0]

    assert c.execute('''
        SELECT count(*)
        FROM ontology_projection_41
    ''').fetchone()[0]==total

    assert c.execute('''
        SELECT count(*)
        FROM ontology_projection_41 p
        LEFT JOIN import_record i
        ON i.claim_id=p.claim_id
        WHERE i.claim_id IS NULL
    ''').fetchone()[0]==0

    assert c.execute('''
        SELECT count(*)
        FROM ontology_projection_41 p
        JOIN relation r ON r.id=p.relation_id
        WHERE r.claim_id<>p.claim_id
    ''').fetchone()[0]==0

    assert c.execute('''
        SELECT count(*)
        FROM relation r
        LEFT JOIN ontology_projection_41 p
        ON p.relation_id=r.id
        WHERE p.claim_id IS NULL
    ''').fetchone()[0]==0

    assert c.execute('''
        SELECT count(*)
        FROM interest
        WHERE kind<>'equity'
           OR bps IS NULL
           OR bps<0 OR bps>10000
    ''').fetchone()[0]==0

    for raw,digest in c.execute('''
        SELECT i.raw,p.raw_sha256
        FROM ontology_projection_41 p
        JOIN import_record i
        ON i.claim_id=p.claim_id
    '''):

        assert hashlib.sha256(
            raw.encode('utf-8')
        ).hexdigest()==digest

    counts=o41_counts(c)

    assert counts['relation']>0
    assert counts['interest']>0
    assert counts['interest']<=counts['relation']

    return counts


def o41_query(c,decisions,p):

    c.row_factory=sqlite3.Row

    eid=p.get('id','')
    node=info(c,eid)

    if not node:

        raise ValueError('Unknown entity')

    offset=max(0,int(p.get('offset',0)))

    sql='''
        FROM ontology_projection_41 p
        JOIN claim c ON c.id=p.claim_id
        JOIN import_record i ON i.claim_id=c.id
        JOIN entity a ON a.id=c.subject
        LEFT JOIN entity b ON b.id=c.object
        LEFT JOIN interest t ON t.id=p.interest_id
        WHERE c.subject=? OR c.object=?
    '''

    args=(eid,eid)

    counts=c.execute('''
        SELECT count(*) AS total,
            count(p.relation_id) AS relations,
            count(p.interest_id) AS interests,
            count(p.observation_id) AS observations
    '''+sql,args).fetchone()

    result=[]

    for r in c.execute('''
        SELECT p.*,c.predicate,c.polarity,
            a.label AS subject_label,
            b.label AS object_label,
            i.pk,i.url,i.locator,
            i.collection,i.dataset,
            t.bps,t.basis
    '''+sql+'''
        ORDER BY p.claim_id
        LIMIT 25 OFFSET ?
    ''',args+(offset,)):

        item=dict(r)

        item['decision']=decisions.get(
            r['claim_id'],'unreviewed'
        )

        item['reasons']=json.loads(
            item.pop('reasons_json')
        )

        item['period']=json.loads(
            item.pop('period_json')
        )

        result.append(item)

    return dict(
        method=O41_VERSION,
        node=node,
        counts=dict(counts),
        total=counts['total'],
        rows=result,
        canonical_counts=o41_counts(c),
        projection_only=True,
        historical_verification=False,
        identity_merges=False
    )


def read(data,p):

    if p.get('mode')!='ontology_projection':

        return _read40_ontology(data,p)

    import atlas_ownership as ownership

    with closing(
        ownership.readonly(Path(data)/DBNAME)
    ) as c:

        with closing(
            ownership.readonly(
                Path(data)/'atlas_review_304.sqlite'
            )
        ) as rc:

            return o41_query(
                c,ownership.latest(rc),p
            )
"""

JS=r'''

/* ATLAS 4.1 ONTOLOGY PROJECTION */

const AG41=(()=>{

 const E=(tag,text=null,cls='')=>{

    const e=document.createElement(tag);

    if(text!==null)e.textContent=String(text);

    if(cls)e.className=cls;

    return e;
 };

 function B(text,fn){

    const b=E('button',text);

    b.type='button';

    b.onclick=()=>Promise.resolve()
        .then(fn).catch(err);

    return b;
 }

 function mount(host,n){

    const box=E('details',null,'a41');

    box.dataset.entityId=n.id;

    box.append(
        E('summary','Δομή ιστορικής γνώσης')
    );

    const output=E('div',null,'a41-output');

    box.append(output);

    host.append(box);

    let offset=0,ticket=0,loaded=false;

    async function load(){

        const t=++ticket;

        box.dataset.ready='false';

        output.replaceChildren(
            E('p','Ανάκτηση…')
        );

        try{

            const d=await api(
                'knowledge?'+new URLSearchParams({
                    mode:'ontology_projection',
                    id:n.id,
                    offset
                })
            );

            if(t!==ticket||!box.isConnected)return;

            output.replaceChildren(

                E('p',
                    'Κανονικοποιημένες υποψήφιες εγγραφές. '+
                    'Δεν αποτελούν πιστοποιημένα ιστορικά γεγονότα.',
                    'a40-muted'),

                E('p',
                    d.counts.total+' ισχυρισμοί · '+
                    d.counts.relations+' σχέσεις · '+
                    d.counts.interests+' μετοχικές εγγραφές · '+
                    d.counts.observations+' παρατηρήσεις')
            );

            for(const r of d.rows){

                const card=E(
                    'details',null,'a41-record'
                );

                card.append(

                    E('summary',
                        r.subject_label+' / '+
                        (r.object_label||r.predicate)),

                    E('p',
                        r.predicate+' · '+r.decision),

                    E('p',
                        r.relation_id
                        ?'Κανονικοποιημένη σχέση υποψηφίου'
                        :'Διατηρείται ως αρχικός ισχυρισμός'),

                    E('small',
                        'Στάδιο: '+r.stage)
                );

                if(r.bps!==null){

                    card.append(
                        E('p',
                            'Αναφερόμενο ποσοστό: '+
                            (r.bps/100)+'%'),

                        E('pre',r.basis)
                    );
                }

                card.append(
                    E('p',
                        'Χρονικό μοντέλο: '+r.period.kind),

                    E('small',
                        r.locator||'Χωρίς εντοπιστή'),

                    E('pre',
                        r.reasons.join('\n'))
                );

                if(r.pk!=null){

                    card.append(B(
                        'Αρχική καταχώριση',
                        ()=>detail(r.pk)
                    ));
                }

                if(
                    typeof r.url==='string'
                    && /^https?:\/\//i.test(r.url)
                ){

                    card.append(urlLink(r.url));
                }

                card.append(
                    E('small',
                        'SHA-256 αρχικής καταχώρισης: '+
                        r.raw_sha256)
                );

                output.append(card);
            }

            const prev=B('←',()=>{

                offset=Math.max(0,offset-25);

                return load();
            });

            const next=B('→',()=>{

                offset+=25;

                return load();
            });

            prev.disabled=offset===0;

            next.disabled=offset+25>=d.total;

            output.append(
                prev,
                E('span',
                    ' '+d.total+' ισχυρισμοί '),
                next
            );

            box.dataset.total=String(d.total);

            box.dataset.relations=String(
                d.counts.relations
            );

            box.dataset.interests=String(
                d.counts.interests
            );

            box.dataset.ready='true';

            loaded=true;

        }catch(e){

            output.replaceChildren(
                E('p','Αδυναμία ανάκτησης: '+e.message)
            );
        }
    }

    box.addEventListener('toggle',()=>{

        if(box.open&&!loaded)
            load();
    });
 }

 return {mount};

})();
'''

CSS=r'''

/* ATLAS 4.1 ONTOLOGY */

.a41{
    border:1px solid #dce5eb;
    border-radius:9px;
    background:#f8fafb;
    margin:14px 0;
}

.a41>summary{
    padding:13px;
    cursor:pointer;
    color:#294e64;
    font-weight:600;
}

.a41-output{
    padding:15px;
    overflow-wrap:anywhere;
}

.a41-record{
    background:white;
    border:1px solid #dce5eb;
    border-radius:7px;
    padding:12px;
    margin:8px 0;
}

.a41-record summary{
    cursor:pointer;
    font-weight:600;
}

.a41-record pre{
    white-space:pre-wrap;
    overflow-wrap:anywhere;
    font-size:12px;
}
'''

def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def file_sha(path):

    h=hashlib.sha256()

    with path.open('rb') as f:

        for block in iter(
            lambda:f.read(1024*1024),b''
        ):

            h.update(block)

    return h.hexdigest()


def once(s,old,new):

    assert s.count(old)==1,(
        'Unexpected source anchor: '+old
    )

    return s.replace(old,new,1)


def readonly(path):

    return sqlite3.connect(
        path.resolve().as_uri()+'?mode=ro',
        uri=True,timeout=30
    )


def quiet(path):

    for suffix in (
        '-wal','-shm','-journal'
    ):

        assert not Path(
            str(path)+suffix
        ).exists(),(
            'Active SQLite companion file: '+suffix
        )


def copy_verified(src,dst):

    expected=file_sha(src)

    shutil.copy2(src,dst)

    assert file_sha(dst)==expected

    return expected


def immutable_tables(c):

    exclude={
        'relation','interest','event',
        'money','observation',
        'ontology_projection_41'
    }

    tables=c.execute('''
        SELECT name,sql FROM sqlite_master
        WHERE type='table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    ''').fetchall()

    result={}

    for name,schema in tables:

        if name in exclude:
            continue

        ident='"'+name.replace('"','""')+'"'

        cols=c.execute(
            'PRAGMA table_info('+ident+')'
        ).fetchall()

        order=','.join(
            str(i+1) for i in range(len(cols))
        )

        h=hashlib.sha256(
            schema.encode('utf-8')
        )

        count=0

        for row in c.execute(
            'SELECT * FROM '+ident+' ORDER BY '+order
        ):

            blob=json.dumps(
                list(row),ensure_ascii=False,
                separators=(',',':'),
                default=repr
            ).encode('utf-8')

            h.update(
                len(blob).to_bytes(8,'big')
            )

            h.update(blob)

            count+=1

        result[name]={
            'count':count,
            'sha256':h.hexdigest()
        }

    return result


def stop_server(server):

    assert server_identity()==server

    subprocess.run(
        [
            'powershell.exe','-NoProfile',
            '-Command',
            'Stop-Process -Id '+
            str(server['ProcessId'])+
            ' -ErrorAction Stop'
        ],
        check=True,timeout=30
    )

    wait_port_free()


def wait_port_free():

    end=time.monotonic()+45

    while time.monotonic()<end:

        try:

            with socket.create_connection(
                ('127.0.0.1',8765),
                timeout=.5
            ):
                pass

        except OSError:

            return

        time.sleep(.2)

    raise RuntimeError(
        'Atlas port remains occupied'
    )


def start_server(exe):

    logdir=ROOT/'runtime-logs'

    logdir.mkdir(exist_ok=True)

    log=logdir/(
        'atlas41_'+
        datetime.now().strftime(
            '%Y%m%d_%H%M%S_%f'
        )+'.log'
    )

    with log.open('wb') as f:

        process=subprocess.Popen(
            [exe,'-B','atlas.py','serve'],
            cwd=ROOT,
            stdout=f,
            stderr=subprocess.STDOUT,
            creationflags=getattr(
                subprocess,'CREATE_NO_WINDOW',0
            )
        )

    print('SERVER LOG:',log)

    return process


def ready(process):

    end=time.monotonic()+60

    while time.monotonic()<end:

        assert process.poll() is None,(
            'Atlas server exited'
        )

        try:

            d=get({'mode':'stats'})

            server=server_identity()

            assert (
                server['ProcessId']==process.pid
            )

            assert d['entities']==8402

            print('SERVER READY:',process.pid)

            return

        except Exception:

            time.sleep(.4)

    raise RuntimeError(
        'Atlas readiness timeout'
    )


def synthetic_qa(k):

    r={
        'record_kind':'financial_observation',
        'object':None,
        'subject':'synthetic'
    }

    v=dict(
        period_kind='annual',
        unit='minor_currency_units',
        year=1964,
        metric='cash',
        currency='GRD',
        perimeter='solo',
        accounting_basis='reported',
        observation_status='observed',
        value_minor=0
    )

    f=k.o41_observation

    assert f(r,v)[1]==0

    assert f(
        r,{**v,'value_minor':False}
    ) is None

    assert f(
        r,{
            **v,
            'observation_status':'missing',
            'value_minor':None
        }
    )[1] is None

    assert f(
        r,{
            **v,
            'observation_status':'missing',
            'value_minor':0
        }
    ) is None

    assert f(
        r,{**v,'date':'1964-12-31'}
    ) is None

    assert f(
        r,{**v,'perimeter':None}
    ) is None

    assert f(
        r,{**v,'unit':'GRD million'}
    ) is None

    class Ownership:

        def classify(self,r,raw):

            return ('equity',1)

    x={
        'predicate':'reported_shareholding'
    }

    a={
        'evidence_status':'observed_shareholding',
        'share_class':'paid_in_share_capital',
        'share_percent':'55',
        'amount':99,
        'unit':'GRD million'
    }

    f=k.o41_interest

    assert f(x,a,Ownership())[1]==5500

    assert f(
        x,{**a,'share_percent':'55.001'},
        Ownership()
    ) is None

    assert f(
        x,{**a,'share_class':None},
        Ownership()
    ) is None

    assert f(
        x,{**a,'share_percent':'101'},
        Ownership()
    ) is None

    print('CANONICAL CORE: 11/11 PASS')


def prepare_browser_qa():

    global qa_namespace

    qa_namespace={
        'run_browser':previous_scenarios,
        'json':json,
        'NIBID':NIBID,
        'BASE':BASE,
        'api':api,
        'wait':wait,
        'click':click
    }

    exec(
        compile(
            BROWSER40,
            'atlas40_workspace_qa.py',
            'exec'
        ),
        qa_namespace
    )

    run40=qa_namespace['run_browser']

    def run41(c):

        run40(c)

        print(
            '=== ATLAS 4.1 ONTOLOGY BROWSER QA ==='
        )

        c.ev(
            "(async()=>{await AG30.open("+
            json.dumps(NIBID)+");return true})()"
        )

        wait(
            c,
            "document.querySelector('.a41')"
            "?.dataset.entityId==="+json.dumps(NIBID),
            'ONTOLOGY EXACT PROFILE'
        )

        click(c,'.a41 > summary')

        wait(
            c,
            "!!document.querySelector("
            "'.a41[data-ready=true]')",
            'ONTOLOGY PROJECTION RENDER'
        )

        d=get({
            'mode':'ontology_projection',
            'id':NIBID
        })

        assert c.ev(
            "Number(document.querySelector("
            "'.a41').dataset.total)"
        )==d['total']==197

        assert c.ev(
            "Number(document.querySelector("
            "'.a41').dataset.relations)"
        )==d['counts']['relations']

        assert c.ev(
            "Number(document.querySelector("
            "'.a41').dataset.interests)"
        )==d['counts']['interests']>0

        assert c.ev(
            "document.querySelectorAll("
            "'.a41-record').length"
        )==len(d['rows'])

        assert not c.errors

        print('ONTOLOGY BROWSER QA: PASS')

    qa_namespace['run_browser']=run41


TESTS={
    'stats':{'mode':'stats'},
    'directory':{'mode':'directory_summary'},
    'dossier':{'mode':'dossier','id':NIBID},
    'quantitative':{
        'mode':'economic_base','id':NIBID
    },
    'capital':{
        'mode':'capital_paths','id':NIBID,
        'date':'1964-12-31'
    },
    'continuations':{
        'mode':'capital_continuations','id':NIBID
    },
    'cube':{
        'mode':'financial_cube','id':NIBID
    },
    'temporal':{
        'mode':'temporal_layers','id':NIBID
    },
    'network':{
        'mode':'network_math','id':NIBID
    },
    'network_deep':{
        'mode':'network_math','id':NIBID,
        'radius':'2'
    },
    'system':{
        'mode':'historical_system',
        'id':NIBID,
        'members':NIBID+'|'+PEER,
        'a':'1964','b':'1974'
    },
    'audit':{
        'mode':'research_audit','id':NIBID
    },
    'taxonomy':{
        'mode':'taxonomy','q':'NIBID'
    },
    'integrated':{
        'mode':'research_bundle',
        'id':NIBID,
        'members':NIBID+'|'+PEER,
        'a':'1964','b':'1974',
        'radius':'1'
    }
}


def compare_engines(before,counts):

    for name,params in TESTS.items():

        after=get(params)

        old=before[name]

        if name=='stats':

            assert after['canonical']==counts

            assert {
                k:v for k,v in after.items()
                if k!='canonical'
            }=={
                k:v for k,v in old.items()
                if k!='canonical'
            }

        elif name=='integrated':

            assert after['consistent']

            a=json.loads(
                json.dumps(after['manifest'])
            )

            b=json.loads(
                json.dumps(old['manifest'])
            )

            assert a['inventory'][
                'canonical_tables'
            ]==counts

            a['inventory'].pop('canonical_tables')
            b['inventory'].pop('canonical_tables')

            b['warnings']=[
                w for w in b['warnings']
                if w!='canonical_ontology_projection_empty'
            ]

            assert a==b,(
                'Unexpected integrated engine change'
            )

        else:

            assert after==old,name

        print('ENGINE REGRESSION PASS:',name)


def verify_only():

    import atlas_knowledge as k

    db=ROOT/'data'/k.DBNAME

    with closing(readonly(db)) as c:

        counts=k.o41_verify(c)

    assert get({
        'mode':'stats'
    })['canonical']==counts

    synthetic_qa(k)

    prepare_browser_qa()

    browser_qa()

    print('STANDALONE ATLAS 4.1 QA: PASS')


def main():

    print(
        '=== ATLAS UNIVERSAL HISTORICAL ONTOLOGY 4.1 ==='
    )

    import atlas_knowledge as oldk
    import atlas_ownership as ownership

    server=server_identity()

    originals={}

    for name,digest in EXPECTED.items():

        blob=(ROOT/name).read_bytes()

        assert sha(blob)==digest,(
            'Certified baseline changed: '+name
        )

        originals[name]=blob

        print('BASELINE PASS:',name)

    routes={
        'web/app.js':'/app.js',
        'web/index.html':'/',
        'web/style.css':'/style.css'
    }

    for name,route in routes.items():

        assert fetch(route)==originals[name]

    before={
        name:get(p) for name,p in TESTS.items()
    }

    assert before['stats']['entities']==8402

    assert sum(
        before['stats']['claims'].values()
    )==16287

    assert not any(
        before['stats']['canonical'].values()
    )

    assert before['integrated']['consistent']

    assert before['integrated']['fingerprint']==(
        '5856a7ec54d25affdf80ff8e74fae360b'
        'fbbe813a748a772555ef74412edb8a9'
    )

    print('CERTIFIED 4.0 ENGINE BASELINE: PASS')

    data=ROOT/'data'

    db=data/oldk.DBNAME

    assert db.is_file()

    assert db.name.startswith(
        'atlas_knowledge_'
    )

    assert db.name!='atlas.sqlite'

    quiet(db)

    original_db_hash=file_sha(db)

    backup=ROOT/'graph-v2-backups'/datetime.now().strftime(
        '%Y%m%d-%H%M%S-%f'
    )

    backup.mkdir(parents=True,exist_ok=False)

    for name,blob in originals.items():

        path=backup/name

        path.parent.mkdir(
            parents=True,exist_ok=True
        )

        path.write_bytes(blob)

        assert path.read_bytes()==blob

    db_backup=backup/db.name

    assert copy_verified(
        db,db_backup
    )==original_db_hash

    print('VERIFIED KNOWLEDGE DATABASE BACKUP:',db_backup)

    candidate=data/(
        'atlas41_candidate_'+
        datetime.now().strftime(
            '%Y%m%d_%H%M%S_%f'
        )+'.sqlite'
    )

    copy_verified(db_backup,candidate)

    knowledge=originals[
        'atlas_knowledge.py'
    ].decode('utf-8-sig')+EXTENSION

    k=types.ModuleType(
        'atlas_knowledge_candidate'
    )

    k.__file__=str(
        ROOT/'atlas_knowledge.py'
    )

    exec(
        compile(
            knowledge,
            'atlas_knowledge_candidate.py',
            'exec'
        ),
        k.__dict__
    )

    synthetic_qa(k)

    swapped=False
    stopped=False
    process=None
    written=[]

    try:

        with closing(readonly(db_backup)) as c:

            immutable_before=immutable_tables(c)

        with closing(
            sqlite3.connect(candidate)
        ) as c:

            c.execute('PRAGMA foreign_keys=ON')

            c.execute('BEGIN IMMEDIATE')

            report=k.o41_build(c)

            counts=k.o41_verify(c)

            assert report['total']==16287

            assert report['counts']==counts

            assert immutable_tables(c)==immutable_before

            c.commit()

        quiet(candidate)

        candidate_hash=file_sha(candidate)

        print(
            'REAL CANONICAL PROJECTION:',
            json.dumps(report,ensure_ascii=False)
        )

        print('ORIGINAL KNOWLEDGE TABLES: BYTE-LOGICAL MATCH')

        with closing(readonly(candidate)) as c:

            assert k.o41_verify(c)==counts

            with closing(readonly(
                data/'atlas_review_304.sqlite'
            )) as rc:

                decisions=ownership.latest(rc)

                d=k.o41_query(
                    c,decisions,{
                        'id':NIBID
                    }
                )

            assert d['total']==197

            assert d['counts']['interests']>0

            assert c.execute('''
                SELECT count(*)
                FROM ontology_projection_41 p
                JOIN import_record i
                    ON i.claim_id=p.claim_id
                JOIN interest t
                    ON t.id=p.interest_id
                WHERE i.pk=2011
                AND t.bps=5500
            ''').fetchone()[0]>=1

        print(
            'REAL NIBID ONTOLOGY:',
            json.dumps(d['counts'])
        )

        print('REAL 55% SHAREHOLDING: PASS')

        print('CLAIM AND PROVENANCE COVERAGE: PASS')

        js=originals['web/app.js'].decode(
            'utf-8-sig'
        )

        js=once(
            js,
            'const AG40=(()=>{',
            JS+'\nconst AG40=(()=>{'
        )

        js=once(
            js,
            '    const container=tabs[0].parentElement;',
            '    AG41.mount(panel,n);\n\n'
            '    const container=tabs[0].parentElement;'
        )

        js=once(
            js,
            'Κανονικοποιημένες οντολογικές εγγραφές',
            'Κανονικοποιημένες υποψήφιες εγγραφές'
        )

        html=once(
            originals['web/index.html'].decode(
                'utf-8-sig'
            ),
            'Research workstation / Historical Research Laboratory 4.0',
            'Research workstation / Historical Ontology 4.1'
        )

        css=originals[
            'web/style.css'
        ].decode('utf-8-sig')+CSS

        new={
            'atlas_knowledge.py':knowledge.encode('utf-8'),
            'web/app.js':js.encode('utf-8'),
            'web/index.html':html.encode('utf-8'),
            'web/style.css':css.encode('utf-8')
        }

        check=backup/'candidate41.js'

        check.write_bytes(new['web/app.js'])

        node=shutil.which('node')

        assert node

        subprocess.run(
            [node,'--check',str(check)],
            check=True
        )

        check.unlink()

        print('FULL JAVASCRIPT SYNTAX: PASS')

        assert file_sha(db)==original_db_hash

        for name,blob in originals.items():

            assert (ROOT/name).read_bytes()==blob

        assert server_identity()==server

        quiet(db)

        stop_server(server)

        stopped=True

        quiet(db)

        assert file_sha(db)==original_db_hash

        os.replace(candidate,db)

        swapped=True

        assert file_sha(db)==candidate_hash

        print('ATOMIC KNOWLEDGE SNAPSHOT INSTALL: PASS')

        for name,blob in new.items():

            atomic_write(ROOT/name,blob)

            written.append(name)

            assert (ROOT/name).read_bytes()==blob

            print(
                'WRITE PASS:',
                name,len(blob),sha(blob)
            )

        process=start_server(
            server['ExecutablePath']
        )

        ready(process)

        for name,route in routes.items():

            assert fetch(route)==new[name]

        live=get({
            'mode':'ontology_projection',
            'id':NIBID
        })

        assert live==d

        print('LIVE/OFFLINE ONTOLOGY MATCH: PASS')

        compare_engines(before,counts)

        prepare_browser_qa()

        browser_qa()

        compare_engines(before,counts)

        with closing(readonly(db)) as c:

            assert k.o41_verify(c)==counts

            assert immutable_tables(c)==immutable_before

        assert file_sha(db)==candidate_hash

        for name,blob in new.items():

            assert (ROOT/name).read_bytes()==blob

        assert (
            ROOT/'atlas.py'
        ).read_bytes()==originals['atlas.py']

        qa_dir=ROOT/'qa'

        qa_dir.mkdir(exist_ok=True)

        qa_path=qa_dir/'atlas41_standalone.py'

        atomic_write(
            qa_path,
            Path(__file__).read_bytes()
        )

        manifest={
            'version':'4.1.0',
            'canonical_counts':counts,
            'projection_report':report,
            'database':db.name,
            'database_sha256':candidate_hash,
            'original_database_sha256':original_db_hash,
            'immutable_tables':immutable_before,
            'source_hashes':{
                name:sha((ROOT/name).read_bytes())
                for name in EXPECTED
            },
            'historical_verification':False,
            'qa_scope':
                'independent legacy smoke, API regression, '
                '4.0 workflow and 4.1 projection',
            'lost_original_qa_suites_recovered':False
        }

        atomic_write(
            qa_dir/'atlas41_manifest.json',
            json.dumps(
                manifest,
                ensure_ascii=False,
                indent=2
            ).encode('utf-8')
        )

        print('PERMANENT QA SCRIPT:',qa_path)

        print('PERMANENT CERTIFICATION MANIFEST: PASS')

    except BaseException:

        if swapped:

            if file_sha(db)!=candidate_hash:

                print(
                    'ROLLBACK REFUSED: CONCURRENT DATABASE CHANGE'
                )

                raise

        if any(
            (ROOT/name).read_bytes()!=new[name]
            for name in written
        ):

            print(
                'ROLLBACK REFUSED: CONCURRENT SOURCE CHANGE'
            )

            raise

        if (
            process is not None
            and process.poll() is None
        ):

            process.terminate()

            process.wait(timeout=20)

        for name in reversed(written):

            atomic_write(
                ROOT/name,originals[name]
            )

        if swapped:

            quiet(db)

            restore=data/(
                'atlas41_restore_'+
                datetime.now().strftime(
                    '%Y%m%d_%H%M%S_%f'
                )+'.sqlite'
            )

            assert copy_verified(
                db_backup,restore
            )==original_db_hash

            os.replace(restore,db)

            assert file_sha(db)==original_db_hash

            print('ORIGINAL KNOWLEDGE DATABASE RESTORED: PASS')

        if stopped:

            wait_port_free()

            restored=start_server(
                server['ExecutablePath']
            )

            ready(restored)

            assert get(
                TESTS['integrated']
            )==before['integrated']

            print('CERTIFIED ATLAS 4.0 RESTORED: PASS')

        raise

    finally:

        if candidate.exists():

            candidate.unlink()

    print('ATLAS 4.1: CERTIFIED')

    print('CANONICAL PROJECTION:',json.dumps(counts))

    print('ALL ORIGINAL CLAIMS: PRESERVED')

    print('ALL ORIGINAL ENTITY IDS: PRESERVED')

    print('ALL ORIGINAL SOURCE RECORDS: PRESERVED')

    print('PROJECTION LEDGER: ENABLED')

    print('EXACT SHAREHOLDING BASIS POINTS: ENABLED')

    print('EVENT AND MONEY CANDIDATES: RETAINED')

    print('AUTOMATIC EVENT MERGING: DISABLED')

    print('AUTOMATIC HISTORICAL VERIFICATION: DISABLED')

    print('AUTOMATIC IDENTITY MERGES: DISABLED')

    print('ORIGINAL ATLAS.SQLITE: NOT WRITTEN')

    print('PERMANENT INDEPENDENT QA: ENABLED')

    print('ORIGINAL LOST QA SUITES: NOT RECOVERED')

    print('EXTERNAL LIBRARIES INSTALLED: 0')

    print('DOWNLOADS: 0')


if __name__=='__main__':

    if '--verify-only' in sys.argv:

        verify_only()

    else:

        main()

