#!/usr/bin/env python3
"""Fetch SATNA MIS 6.12 work rows for four statuses without browser automation."""
import csv, html, json, re, subprocess, sys, tempfile
import urllib.parse, urllib.request
from datetime import datetime, timezone
from vbgram_access import session_opener
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT_CSV=ROOT/'data'/'Ongoing_Works_dynamic_work_details_latest.csv'
URL='https://vbgramgrep.dord.gov.in/VBGRAMG/dynamic_work_details.aspx?payload=YL7LCe001h9FHBoOuTtmr8ihF3GutuJlR4euhIYZiFTTmu6PMGDs2ujZ66S61WQDfKtYFzd8a7KKjiMPSn5GiFkZG3OckIaAvbsxdeh9P6CVed-X0QRKY8-APjlqWillfYqVUCkFRgnKQMEk7QjR7EV9FteCTnyMlAjrob7mf4Gf6B9S3Ld_-yhPIz9Rcd_r'
STATUSES=[('03','Ongoing'),('05','Completed'),('06','Physically Completed')]
FIELDS=['District Name','Janpad / Block Name','Panchayat Name','Work Start Fin Year','Work Status','Work Code','Work Name','Work Type','Original Work Category','Wage Sanction (Rs)','Material Sanction (Rs)','Total Sanction (Rs)','Booked Since Inception Wages (Rs)','Booked Since Inception Material (Rs)','Total Mandays','Mandays Generated Current FY','Is Secure','Convergence','AS Sanction Date','TS Sanction Date']

def clean(v): return re.sub(r'\s+',' ',html.unescape(str(v or ''))).strip()

class ResultRows(HTMLParser):
    def __init__(self,status):
        super().__init__(convert_charrefs=True);self.status=status;self.in_cell=False;self.cell=[];self.row=None;self.rows=[];self.row_has_header=False;self.secure_index=None;self.as_date_index=None;self.ts_date_index=None;self.cell_span=1;self.row_span=0
    def handle_starttag(self,tag,attrs):
        tag=tag.lower()
        if tag=='tr':self.row=[];self.row_has_header=False;self.row_span=0
        elif tag in ('td','th') and self.row is not None:
            self.in_cell=True;self.cell=[];span=dict(attrs).get('colspan','1');self.cell_span=int(span) if span.isdigit() else 1
            if tag=='th':self.row_has_header=True
        elif tag=='br' and self.in_cell:self.cell.append(' ')
    def handle_data(self,data):
        if self.in_cell:self.cell.append(data)
    def handle_endtag(self,tag):
        tag=tag.lower()
        if tag in ('td','th') and self.in_cell:
            value=clean(''.join(self.cell));self.row.append(value);self.in_cell=False
            field = re.sub(r'[^a-z]','',value.lower())
            if field=='issecure':self.secure_index=self.row_span
            if field in ('assanctiondate','administrativesanctiondate','asapprovaldate'):self.as_date_index=self.row_span
            if field in ('tssanctiondate','technicalsanctiondate','tsapprovaldate'):self.ts_date_index=self.row_span
            self.row_span+=self.cell_span
        elif tag=='tr' and self.row is not None:
            c=self.row;self.row=None
            if len(c)>=32 and c[0].isdigit() and c[1].upper()=='SATNA' and c[6] and '/' in c[6]:
                # The report's grouped header has fewer cells than each work row; in the
                # current R-6.12 layout Is Secure is data-cell 28 (0-based), before convergence/date/JCN.
                secure_index=28 if len(c)>=32 and c[28].upper() in ('YES','NO') else (self.secure_index if self.secure_index is not None else -1)
                if secure_index<0 or secure_index>=len(c):raise RuntimeError('R-6.12 Is Secure column index could not be resolved')
                self.rows.append({'District Name':c[1],'Janpad / Block Name':c[2],'Panchayat Name':c[3],'Work Start Fin Year':c[4],'Work Status':c[5] or self.status,'Work Code':c[6],'Work Name':c[7],'Original Work Category':c[9],'Work Type':c[11] or c[10],'Wage Sanction (Rs)':c[13],'Material Sanction (Rs)':c[14],'Total Sanction (Rs)':c[15],'Booked Since Inception Wages (Rs)':c[20],'Booked Since Inception Material (Rs)':c[21],'Total Mandays':c[24],'Mandays Generated Current FY':c[25],'Is Secure':c[secure_index],'Convergence':c[29],'AS Sanction Date':c[self.as_date_index] if self.as_date_index is not None and self.as_date_index<len(c) else '','TS Sanction Date':c[self.ts_date_index] if self.ts_date_index is not None and self.ts_date_index<len(c) else ''})

def hidden_fields(src):
    d={}
    for tag in re.findall(r'<input[^>]+type=["\']hidden["\'][^>]*>',src,re.I):
        n=re.search(r'name=["\']([^"\']+)',tag,re.I);v=re.search(r'value=["\']([^"\']*)',tag,re.I)
        if n:d[html.unescape(n.group(1))]=html.unescape(v.group(1) if v else '')
    return d

def form_action(src,base):
    m=re.search(r'<form[^>]+action=["\']([^"\']+)',src,re.I)
    if not m:raise RuntimeError('MIS 6.12 form action not found')
    return urllib.parse.urljoin(base,html.unescape(m.group(1)))

def open_text(opener,url,data=None,timeout=120):
    req=urllib.request.Request(url,data=data,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36','Content-Type':'application/x-www-form-urlencoded','Cache-Control':'no-cache'})
    with opener.open(req,timeout=timeout) as r:return r.read().decode('utf-8','ignore'),r.geturl()

def selected_values(src,d):
    for sm in re.finditer(r'<select[^>]+name=["\']([^"\']+)["\'][^>]*>(.*?)</select>',src,re.I|re.S):
        name=html.unescape(sm.group(1));body=sm.group(2)
        o=re.search(r'<option[^>]*selected=["\']selected["\'][^>]*value=["\']([^"\']*)',body,re.I) or re.search(r'<option[^>]*value=["\']([^"\']*)',body,re.I)
        if o:d[name]=html.unescape(o.group(1))

def block_options(src):
    sm=re.search(r'<select\b[^>]*name=["\']([^"\']*ddl_blk[^"\']*)["\'][^>]*>(.*?)</select>',src,re.I|re.S)
    if not sm:raise RuntimeError('MIS 6.12 Janpad selector not found')
    expected={'AMARPATAN','MAIHAR','RAMNAGAR','MAJHGAWAN','NAGOD','RAMPURBAGHELAN','SOHAWAL','UNCHAHARA'}
    aliases={'SATNA':'SOHAWAL'}
    found={}
    for om in re.finditer(r'<option\b([^>]*)>(.*?)</option>',sm.group(2),re.I|re.S):
        vm=re.search(r"""value=["']([^"']*)["']""",om.group(1),re.I)
        if not vm:continue
        label=clean(re.sub(r'<[^>]+>',' ',om.group(2)))
        key=re.sub(r'[^A-Z0-9]','',label.upper())
        key=aliases.get(key,key)
        if key in expected and vm.group(1).strip():found[key]=vm.group(1).strip()
    missing=sorted(expected-set(found))
    if missing:raise RuntimeError('MIS 6.12 Janpad options incomplete: '+', '.join(missing))
    return [(name,found[name]) for name in ('AMARPATAN','MAIHAR','RAMNAGAR','MAJHGAWAN','NAGOD','RAMPURBAGHELAN','SOHAWAL','UNCHAHARA')]

def approved_status_option(src):
    selector = re.search(r'<select\b[^>]*name=["\'][^"\']*Ddlwork_status["\'][^>]*>(.*?)</select>', src, re.I | re.S)
    if not selector:
        raise RuntimeError('MIS 6.12 work status selector not found')
    for attrs, label in re.findall(r'<option\b([^>]*)>(.*?)</option>', selector.group(1), re.I | re.S):
        if clean(re.sub(r'<[^>]+>', ' ', label)).casefold() != 'approved':
            continue
        value = re.search(r"""\bvalue=["']([^"']+)["']""", attrs, re.I)
        if value:
            return html.unescape(value.group(1))
    raise RuntimeError('MIS 6.12 Approved option not found')

def fetch():
    opener=session_opener()
    home,home_url=open_text(opener,URL)
    d=hidden_fields(home);d.update({'__EVENTTARGET':'ctl00$ContentPlaceHolder1$ddl_dist','ctl00$ContentPlaceHolder1$ddl_state':'17','ctl00$ContentPlaceHolder1$ddl_dist':'1712'})
    district,district_url=open_text(opener,form_action(home,home_url),urllib.parse.urlencode(d).encode())
    janpads=block_options(district)
    base=hidden_fields(district);selected_values(district,base)
    base.update({'__EVENTTARGET':'','ctl00$ContentPlaceHolder1$ddl_state':'17','ctl00$ContentPlaceHolder1$ddl_dist':'1712','ctl00$ContentPlaceHolder1$ddl_pan':'ALL','ctl00$ContentPlaceHolder1$Ddlworkcategory':'ALL','ctl00$ContentPlaceHolder1$ddlprostatus':'ALL','ctl00$ContentPlaceHolder1$ddlexp':'ALL','ctl00$ContentPlaceHolder1$ddlexpnest':'ALL','ctl00$ContentPlaceHolder1$ddlFin_year':'ALL','ctl00$ContentPlaceHolder1$filter':'ALL','ctl00$ContentPlaceHolder1$Button1':'Submit'})
    statuses=[(approved_status_option(district),'Approved'),*STATUSES]
    action=form_action(district,district_url);all_rows=[];counts={name:0 for _,name in statuses}
    for janpad,block_code in janpads:
        for code,name in statuses:
            payload=dict(base);payload['ctl00$ContentPlaceHolder1$ddl_blk']=block_code;payload['ctl00$ContentPlaceHolder1$Ddlwork_status']=code
            req=urllib.request.Request(action,data=urllib.parse.urlencode(payload).encode(),headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36','Content-Type':'application/x-www-form-urlencoded','Cache-Control':'no-cache'})
            parser=ResultRows(name)
            with opener.open(req,timeout=300) as response:
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk:break
                    parser.feed(chunk.decode('utf-8','ignore'))
            parser.close();counts[name]+=len(parser.rows)
            if name=='Approved' and any(clean(row['Work Status']).casefold()!='approved' for row in parser.rows):
                raise RuntimeError(f'MIS 6.12 returned a different work status for {janpad}: {name}')
            if not parser.rows:raise RuntimeError(f'MIS 6.12 returned zero {name} rows for {janpad}')
            all_rows.extend(parser.rows);print(f'MIS 6.12 {janpad} {name}: {len(parser.rows)} rows')
    unique={(r['Work Code'],r['Work Status'].upper()):r for r in all_rows}
    if len(unique)<1000:raise RuntimeError(f'MIS 6.12 Janpad-wise combined rows are incomplete: {len(unique)}')
    return list(unique.values()),counts

def ongoing_yd_secure_flags(rows):
    flags = {}; convergence_flags = {}
    for row in rows:
        code = row["Work Code"].strip().upper()
        secure = row["Is Secure"].strip().upper()
        if "/YD/" not in code or row["Work Status"].strip().upper() != "ONGOING" or secure not in ("YES", "NO"):
            continue
        flags[code] = secure if flags.get(code, secure) == secure else None
        convergence = row.get("Convergence", "").strip().upper()
        if convergence in ("YES", "NO"):
            convergence_flags[code] = convergence if convergence_flags.get(code, convergence) == convergence else None
    return ({code: flag for code, flag in sorted(flags.items()) if flag},
            {code: flag for code, flag in sorted(convergence_flags.items()) if flag})


def write_ongoing_yd_secure_flags(rows, updated_at, root=ROOT):
    flags, convergence_flags = ongoing_yd_secure_flags(rows)
    if not flags:
        raise ValueError("R6.12 has no verified ongoing /YD/ Is Secure values")
    path = root / "r612-yd-convergence.js"
    temporary = path.with_suffix(".tmp")
    payload = {"updatedAt": updated_at, "flags": flags, "convergenceFlags": convergence_flags}
    temporary.write_text("window.R612_YD_CONVERGENCE=" + json.dumps(payload, separators=(",", ":")) + ";\n", encoding="utf-8")
    temporary.replace(path)


def apply_verified_sanction_dates(rows, root=ROOT):
    """Overlay explicit official AS/TS dates from the detail crawler; never infer."""
    path = root/'data'/'yuktdhara-sanction-dates.json'
    if not path.is_file():
        return 0
    source = json.loads(path.read_text(encoding='utf-8'))
    verified = {clean(x.get('workCode')).upper(): x for x in source.get('rows', [])
                if clean(x.get('workCode'))}
    applied = 0
    for row in rows:
        item = verified.get(clean(row.get('Work Code')).upper())
        if not item:
            continue
        row['AS Sanction Date'] = clean(item.get('asSanctionDate'))
        row['TS Sanction Date'] = clean(item.get('tsSanctionDate'))
        applied += 1
    return applied


def main():
    rows,counts=fetch();OUT_CSV.parent.mkdir(exist_ok=True)
    sanction_dates_applied=apply_verified_sanction_dates(rows)
    with tempfile.NamedTemporaryFile('w',encoding='utf-8-sig',newline='',delete=False,dir=OUT_CSV.parent,suffix='.tmp') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows);temp=Path(f.name)
    temp.replace(OUT_CSV)
    subprocess.run([sys.executable,str(ROOT/'scripts'/'update_ongoing_csv.py')],cwd=ROOT,check=True)
    meta={'source':'Official MIS Report 6.12','officialUrl':URL,'updatedAt':datetime.now(timezone.utc).isoformat(),'rows':len(rows),'statusCounts':counts,'verifiedSanctionDatesApplied':sanction_dates_applied}
    write_ongoing_yd_secure_flags(rows, meta['updatedAt'])
    (ROOT/'data'/'mis-6.12-status.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'SUCCESS: MIS 6.12 live work list updated: {len(rows)} rows')

if __name__=='__main__':
    try:main()
    except Exception as exc:
        print('ERROR: MIS 6.12 live update failed; existing dashboard data preserved.',exc);sys.exit(1)
