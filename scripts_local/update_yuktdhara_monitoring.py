#!/usr/bin/env python3
import csv, html, io, json, re, shutil, sys, time, urllib.parse, urllib.request
import requests
from datetime import datetime, timezone
from vbgram_access import open_url
from pathlib import Path

def get_root():
    if "--repo" in sys.argv:
        pos = sys.argv.index("--repo")
        if pos + 1 >= len(sys.argv):
            raise RuntimeError("--repo requires a folder path")
        return Path(sys.argv[pos + 1]).resolve()
    return Path.cwd()

ROOT = get_root()
URL = "https://vbgramgrep.dord.gov.in/vbgramg/Yuktdhara_rpt.aspx?payload=-Bv6-xdAM9Wq1W9bBDfjCS8CjdWl41f32xFLaXx0uhM_OCKkJJprG6HMhWxRr1bFzZ9iCf09gQzI0ESr107Hv3sDHCKl6RHhWNJ6Q4YAw0O4IJDhLKfWdgQoVxRQC6nbTlm51hj9AI9FGk23HOYInQFo8C0Vw7715sRbHJlEyiJmVVGj3fFWI-irlwUTHViz-QTC-P6Ure_nvBXcSpNvMg9RLUjAuYIK9WK8W2MTQ0OVVGbBdYjB6MRazVbtO_SI"
BLOCKS = {"AMARPATAN","MAIHAR","MAJHGAWAN","NAGOD","RAMNAGAR","RAMPUR BAGHELAN","SATNA","UNCHAHARA"}
BHUVAN_BASE = "https://bhuvan-app2.nrsc.gov.in/planner_v3/yuktdhara_dashboard/public_dashboard/"
BHUVAN_INDEX = BHUVAN_BASE + "index.php?state=17&district=1712&go=1"
BHUVAN_LISTS = {
    "master": "view_panchayats_started1.php",
    "started": "view_panchayats_started.php",
    "submitted": "view_panchayats.php",
    "notStarted": "view_panchayats_notstarted.php",
    "gasApproved": "view_panchayats_gas_approved.php",
}

def clean(v): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", v or ""))).strip()
def num(v):
    try: return int(float(re.sub(r"[^0-9.-]", "", v.replace(",", "")) or 0))
    except Exception: return 0

BHUVAN_SESSION = requests.Session()
BHUVAN_SESSION.headers.update({'User-Agent':'Mozilla/5.0','Cache-Control':'no-cache'})

def get_text(url):
    if urllib.parse.urlparse(url).hostname != 'bhuvan-app2.nrsc.gov.in':
        raise RuntimeError('Unexpected Bhuvan report host; request stopped')
    # One persistent session carries normal portal cookies into CSV downloads.
    # Retry transient connection/read failures, never authentication denials.
    for attempt in range(1, 4):
        try:
            response=BHUVAN_SESSION.get(url,timeout=(15,90))
            if response.status_code in (502,503,504) and attempt<3:
                print('Bhuvan temporary HTTP '+str(response.status_code)+'; retry '+str(attempt),flush=True)
                time.sleep(attempt)
                continue
            response.raise_for_status()
            response.encoding='utf-8'
            return response.text
        except (requests.Timeout,requests.ConnectionError) as error:
            print('Bhuvan connection attempt '+str(attempt)+'/3 failed: '+type(error).__name__,flush=True)
            if attempt==3:
                raise RuntimeError('Bhuvan source did not respond after 3 attempts; GP data not published') from None
            time.sleep(attempt)
    raise RuntimeError('Bhuvan source unavailable')

def parse_bhuvan_gp_rows(source):
    out=[]
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>",source,re.I|re.S):
        cells=[clean(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>",tr,re.I|re.S)]
        if len(cells)>=5 and cells[-2].upper() in BLOCKS and cells[-1]:
            out.append({"janpad":cells[-2].upper(),"gp":cells[-1].upper()})
    seen=set(); unique=[]
    for row in out:
        k=(row["janpad"],row["gp"])
        if k not in seen: seen.add(k); unique.append(row)
    return unique

def fetch_bhuvan_list(page, query):
    page_url=BHUVAN_BASE+page+"?"+query
    source=get_text(page_url)
    m=re.search(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>\s*(?:<[^>]+>\s*)*Download\s+Summary\s+Report',source,re.I|re.S)
    if not m:
        raise RuntimeError(f"Bhuvan CSV link not found: {page}")
    csv_url=urllib.parse.urljoin(page_url,html.unescape(m.group(1)))
    content=get_text(csv_url)
    rows=[]
    for cells in csv.reader(io.StringIO(content)):
        if len(cells)>=5 and cells[-2].strip().upper() in BLOCKS and cells[-1].strip():
            rows.append({"janpad":cells[-2].strip().upper(),"gp":cells[-1].strip().upper()})
    seen=set(); unique=[]
    for row in rows:
        k=(row["janpad"],row["gp"])
        if k not in seen: seen.add(k); unique.append(row)
    return unique

def read_existing_mapping():
    path=ROOT/"yuktdhara-data.js"
    if not path.exists(): return []
    raw=path.read_text(encoding="utf-8",errors="ignore")
    m=re.search(r"window\.YUKTDHARA_DATA\s*=\s*(\{.*\})\s*;?\s*$",raw,re.S)
    if not m: return []
    try: return json.loads(m.group(1)).get("mapping",[])
    except Exception: return []

def norm_key(v):
    return re.sub(r"[^A-Z0-9\u0900-\u097F]+","",str(v or "").strip().upper())

def norm_janpad(v):
    value=norm_key(v)
    return "RAMPURBAGHELAN" if value in {"RAMPORBAGHELAN","RAMPURBAGHELAN"} else value

def read_auto_mapping():
    path=ROOT/"auto-data.js"
    if not path.exists(): return {}
    raw=path.read_text(encoding="utf-8",errors="ignore")
    m=re.search(r"window\.AUTO_REPORT\s*=\s*(\{.*\})\s*;?\s*$",raw,re.S)
    if not m: return {}
    try: rows=json.loads(m.group(1)).get("rows",[])
    except Exception: return {}
    out={}
    for row in rows:
        gp=row.get("panchayat") or row.get("gp")
        if not gp: continue
        out[(norm_janpad(row.get("janpad")),norm_key(gp))]={
            "engineer":str(row.get("engineer") or "Unmapped").strip(),
            "cluster":str(row.get("cluster") or "Unmapped").strip(),
        }
    return out

def fetch_bhuvan_detail():
    query=urllib.parse.urlencode({"level":"district","state":"17","district":"1712","back":"/planner_v3/yuktdhara_dashboard/public_dashboard/index.php?state=17&district=1712&go=1"})
    print('Connecting to Bhuvan district dashboard...',flush=True)
    home=get_text(BHUVAN_INDEX)
    lists={}
    for name,page in BHUVAN_LISTS.items():
        print('Fetching Bhuvan GP list: '+name,flush=True)
        lists[name]=fetch_bhuvan_list(page,query)
        print('Bhuvan '+name+': '+str(len(lists[name]))+' rows received',flush=True)
    if len(lists["master"]) < 690:
        raise RuntimeError(f"Bhuvan master GP list incomplete: {len(lists['master'])}")
    dm=re.search(r"Data\s+last\s+updated\s*:\s*([^<]+)",home,re.I)
    as_of=clean(dm.group(1)) if dm else datetime.now().strftime("%d-%m-%Y")
    old={(norm_janpad(x.get("janpad")),norm_key(x.get("gp"))):x for x in read_existing_mapping()}
    auto=read_auto_mapping()
    mapping=[]
    for gp in lists["master"]:
        k=(norm_janpad(gp["janpad"]),norm_key(gp["gp"]))
        found=auto.get(k) or old.get(k) or {}
        mapping.append({"janpad":gp["janpad"],"gp":gp["gp"],"engineer":found.get("engineer") or "Unmapped","cluster":found.get("cluster") or "Unmapped"})
    mapped=sum(1 for x in mapping if str(x.get("engineer","")).strip().lower() not in {"","unmapped"})
    payload={
        "asOf":as_of,"officialUrl":BHUVAN_INDEX,
        "counts":{k:len(v) for k,v in lists.items()},
        "lists":lists,"mapping":mapping,
        "validation":{"masterMapped":mapped,"masterUnmapped":len(mapping)-mapped,"unmappedKeys":[]},
    }
    (ROOT/"yuktdhara-data.js").write_text("window.YUKTDHARA_DATA="+json.dumps(payload,ensure_ascii=False,separators=(",",":"))+";\n",encoding="utf-8")
    print("Bhuvan Yuktdhara live GP detail updated: "+", ".join(f"{k}={len(v)}" for k,v in lists.items()))

def fetch():
    req=urllib.request.Request(URL,headers={"User-Agent":"Mozilla/5.0","Cache-Control":"no-cache"})
    source=open_url(req,timeout=90).read().decode("utf-8","ignore")
    rows=[]; block_urls={}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>",source,re.I|re.S):
        cells=[clean(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>",tr,re.I|re.S)]
        if len(cells)>=9 and cells[1].upper() in BLOCKS:
            block=cells[1].upper()
            rows.append({"block":block,"gp":num(cells[2]),"gpReceived":num(cells[3]),"worksReceived":num(cells[4]),"worksCreated":num(cells[5]),"yetToStart":num(cells[6]),"ongoing":num(cells[7]),"completed":num(cells[8])})
            href=re.search(r'href=["\']([^"\']+)["\'][^>]*>\s*'+re.escape(cells[1]),tr,re.I|re.S)
            if href:block_urls[block]=urllib.parse.urljoin(URL,html.unescape(href.group(1)))
    if len(rows)!=8: raise RuntimeError(f"Expected 8 Yuktdhara blocks, got {len(rows)}")
    if set(block_urls)!=BLOCKS: raise RuntimeError(f"Expected 8 Yuktdhara GP drill-down links, got {len(block_urls)}")
    gp_rows=[]
    for block in sorted(BLOCKS):
        print(f"Fetching Yuktdhara GP columns 5, 6 and 8: {block}",flush=True)
        req=urllib.request.Request(block_urls[block],headers={"User-Agent":"Mozilla/5.0","Cache-Control":"no-cache"})
        detail=open_url(req,timeout=90).read().decode("utf-8","ignore")
        local=[]
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>",detail,re.I|re.S):
            cells=[clean(x) for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>",tr,re.I|re.S)]
            if len(cells)==7 and re.fullmatch(r"\d+",cells[0]) and cells[1] and not re.fullmatch(r"\d+",cells[1]) and cells[1].upper()!="TOTAL":
                local.append({"block":block,"gp":cells[1].upper(),"worksReceived":num(cells[2]),"worksCreated":num(cells[3]),"ongoing":num(cells[5])})
        expected=next(r for r in rows if r["block"]==block)
        if len(local)!=expected["gp"]: raise RuntimeError(f"{block}: expected {expected['gp']} GP rows, got {len(local)}")
        for field in ("worksReceived","worksCreated","ongoing"):
            if sum(r[field] for r in local)!=expected[field]: raise RuntimeError(f"{block}: GP {field} total does not match official Janpad total")
        gp_rows.extend(local)
    if len(gp_rows)!=695: raise RuntimeError(f"Expected 695 Yuktdhara GP rows, got {len(gp_rows)}")
    m=re.search(r'id="ContentPlaceHolder1_Shedule_updated_date"[^>]*>([^<]+)',source,re.I)
    payload={"title":"R33.1 Yuktdhara Monitoring Report","financialYear":"2026-2027","district":"SATNA","officialDate":clean(m.group(1)) if m else "","updatedAt":datetime.now(timezone.utc).isoformat(),"source":URL,"columns":{"5":"No. of works Received from Yuktdhara","6":"No. of Works Created in VB-G RAM G (out of Col 5)","8":"No. of Works Ongoing"},"rows":rows,"gpRows":gp_rows}
    # Keep the detailed Bhuvan Sub Engineer dataset in yuktdhara-data.js intact.
    # The live VB-G RAM G block summary is a different schema and must use its
    # own file; otherwise the detailed Yuktdhara dashboard becomes blank.
    (ROOT/"yuktdhara-official-data.js").write_text("window.YUKTDHARA_REPORT="+json.dumps(payload,ensure_ascii=False,separators=(",",":"))+";\n",encoding="utf-8")
    print("Yuktdhara official data updated: 8 blocks")
    if '--official-only' not in sys.argv:
        fetch_bhuvan_detail()

STYLE='''<!-- SRDM_YUKTDHARA_STYLE_START --><style>
#yuktdharaLauncher{--app-accent:#6f42c1!important;--app-soft:#f3edff!important;--app-shadow:#6f42c155!important;border-color:#6f42c1!important;background:linear-gradient(135deg,#f2ebff,#fff 75%)!important}
#yuktdharaLauncher .srdm-app-icon{background:#6f42c1!important;color:#fff!important}
.yuktdhara-section{margin:18px 0;background:#fff;border:2px solid #6f42c1;border-radius:20px;padding:18px;box-shadow:0 10px 28px #6f42c122}
.yuktdhara-head{display:flex;justify-content:space-between;gap:12px;align-items:center;margin-bottom:13px}.yuktdhara-head h2{margin:0;color:#54299b}.yuktdhara-pill{background:#efe6ff;color:#54299b;border-radius:999px;padding:7px 12px;font-weight:900;font-size:12px}
.yuktdhara-table-wrap{overflow:auto}.yuktdhara-table{width:100%;border-collapse:collapse;min-width:1050px}.yuktdhara-table th{background:#54299b;color:#fff;padding:10px 8px;border:1px solid #7652b7;font-size:12px}.yuktdhara-table td{padding:9px 8px;border:1px solid #ded3ee;text-align:right;font-weight:700}.yuktdhara-table td:nth-child(2){text-align:left}.yuktdhara-table tbody tr:nth-child(even){background:#faf7ff}.yuktdhara-table .total-row{background:#efe6ff!important;color:#3f1b79;font-weight:950}.yuktdhara-source{text-align:right;margin-top:10px;font-size:12px;color:#667085}
</style><!-- SRDM_YUKTDHARA_STYLE_END -->'''

CARD='''<!-- SRDM_YUKTDHARA_CARD_START --><button type="button" class="srdm-app-card" id="yuktdharaLauncher"><span class="srdm-app-icon">⌖</span><span class="srdm-app-copy"><strong>Yuktdhara Monitoring Report</strong><span>FY 2026-27 • Satna block-wise monitoring</span></span><span class="srdm-app-new">New</span></button><script>(function(){var y=document.getElementById('yuktdharaLauncher');if(!y)return;var cards=document.querySelectorAll('button,a,.srdm-app-card');for(var i=0;i<cards.length;i++){var x=(cards[i].innerText||'').replace(/\\s+/g,' ').trim().toLowerCase();if(x.indexOf('vb-gram g statistics')>=0||x.indexOf('vb-g ram g statistics')>=0){if(cards[i].parentNode)cards[i].insertAdjacentElement('afterend',y);break}}})();</script><!-- SRDM_YUKTDHARA_CARD_END -->'''

SECTION='''<!-- SRDM_YUKTDHARA_SECTION_START --><section class="yuktdhara-section no-print" id="yuktdharaMonitoring"><div class="yuktdhara-head"><div><h2>Yuktdhara Monitoring Report</h2><small>R33.1 • SATNA District • Official block-wise status</small></div><span class="yuktdhara-pill">FY 2026-2027</span></div><div class="yuktdhara-table-wrap"><table class="yuktdhara-table"><thead><tr><th>SN</th><th>Block</th><th>Gram Panchayat</th><th>GPs Received Works</th><th>Works Received</th><th>Works Created in VB-G RAM G</th><th>Yet to Start</th><th>Ongoing</th><th>Completed</th></tr></thead><tbody id="yuktdharaBody"><tr><td colspan="9">Official Yuktdhara data loading…</td></tr></tbody></table></div><div class="yuktdhara-source"><span id="yuktdharaDate">FY 2026-27</span> • <a href="https://vbgramgrep.dord.gov.in/vbgramg/Yuktdhara_rpt.aspx?payload=rCItcjm0CAVylohlZQkZjREFUa1xC6visCYEM0yVs67VaqioyxBCF688LA6322WU3bsunwYrI7BVFuRIR3HXqJNQs-qn1odYSxziqGDRC7BS3v_-Is3IxQ63YS7DPMBWl9i8fMAEd-pmNJZ20jlsU96bVjBZPAyyn0edeHjldrqYnKWc8JexV1kz0st7PjblPoRnRaxatyr0lgarVnCeZlXp733ThiyKU47IOkx9woZKpr5sQhAu1tZdsmlVw-RE" target="_blank" rel="noopener noreferrer">Official Source</a></div></section><script src="yuktdhara-data.js"></script><script>(function(){const d=window.YUKTDHARA_REPORT,b=document.getElementById('yuktdharaBody');if(!b||!d||!Array.isArray(d.rows)){if(b)b.innerHTML='<tr><td colspan="9">Official data unavailable</td></tr>';return}const n=new Intl.NumberFormat('en-IN'),k=['gp','gpReceived','worksReceived','worksCreated','yetToStart','ongoing','completed'],t=Object.fromEntries(k.map(x=>[x,0]));b.innerHTML=d.rows.map((r,i)=>{k.forEach(x=>t[x]+=Number(r[x]||0));return `<tr><td>${i+1}</td><td><b>${r.block}</b></td>${k.map(x=>`<td>${n.format(r[x]||0)}</td>`).join('')}</tr>`}).join('')+`<tr class="total-row"><td></td><td>TOTAL</td>${k.map(x=>`<td>${n.format(t[x])}</td>`).join('')}</tr>`;const dt=document.getElementById('yuktdharaDate');if(dt)dt.textContent=`FY ${d.financialYear} • Last updated ${d.officialDate||'official portal'}`;document.getElementById('yuktdharaLauncher')?.addEventListener('click',()=>document.getElementById('yuktdharaMonitoring')?.scrollIntoView({behavior:'smooth',block:'start'}));})();</script><!-- SRDM_YUKTDHARA_SECTION_END -->'''

def install():
    index=ROOT/"index.html"
    if not index.exists(): raise RuntimeError("Run from dashboard project folder; index.html not found")
    s=index.read_text(encoding="utf-8")
    s=re.sub(r"(?s)<!-- SRDM_YUKTDHARA_STYLE_START -->.*?<!-- SRDM_YUKTDHARA_STYLE_END -->","",s)
    s=re.sub(r"(?s)<!-- SRDM_YUKTDHARA_CARD_START -->.*?<!-- SRDM_YUKTDHARA_CARD_END -->","",s)
    s=re.sub(r"(?s)<!-- SRDM_YUKTDHARA_SECTION_START -->.*?<!-- SRDM_YUKTDHARA_SECTION_END -->","",s)
    s=s.replace("</head>",STYLE+"</head>")
    card_anchor=re.search(r'(?s)(<button[^>]+id="vbgStatisticsLauncher".*?</button>)',s)
    if card_anchor:
        s=s[:card_anchor.end()]+CARD+s[card_anchor.end():]
    else:
        # Newer dashboards use generated cards without the old fixed ID.
        # Add safely before body end; CARD's small script moves it beside the
        # visible VB-G RAM G Statistics card when the page loads.
        if "</body>" not in s.lower(): raise RuntimeError("Dashboard body closing tag not found")
        pos=s.lower().rfind("</body>")
        s=s[:pos]+CARD+s[pos:]
    section_anchor=s.find('<section class="vbg-stat-section')
    if section_anchor>=0:
        s=s[:section_anchor]+SECTION+s[section_anchor:]
    else:
        pos=s.lower().rfind("</body>")
        s=s[:pos]+SECTION+s[pos:]
    index.write_text(s,encoding="utf-8")
    target=ROOT/"scripts_local"/"update_yuktdhara_monitoring.py";target.parent.mkdir(exist_ok=True)
    shutil.copy2(Path(__file__),target)
    bat=ROOT/"ONE_CLICK_DASHBOARD_DATA_UPDATE.bat"
    if bat.exists():
        b=bat.read_text(encoding="utf-8",errors="ignore")
        marker='REM YUKTDHARA_AUTO_UPDATE_V1'
        if marker not in b:
            anchor='REM 3. Rebuild dashboard data if merge/build scripts exist'
            block='REM YUKTDHARA_AUTO_UPDATE_V1\r\n%PYTHON_CMD% "scripts_local\\update_yuktdhara_monitoring.py" --update-only\r\nif errorlevel 1 (echo ERROR: Yuktdhara update failed.& pause& exit /b 1)\r\n\r\n'
            b=b.replace(anchor,block+anchor)
            bat.write_text(b,encoding="utf-8")
    print("Yuktdhara dashboard module installed")

if __name__=="__main__":
    if "--bhuvan-only" in sys.argv:
        fetch_bhuvan_detail()
    else:
        fetch()
        if not {"--update-only", "--official-only"}.intersection(sys.argv):
            install()
