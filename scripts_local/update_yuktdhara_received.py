"""Fetch official received-work GP counts; never substitute Bhuvan planning counts."""
import csv, json, os, re, sys, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path.cwd()
OUTPUT = 'yuktdhara-received-data.js'

def norm(value):
    return re.sub(r'[^A-Z0-9\u0900-\u097F]', '', str(value).upper())

def jan(value):
    n = norm(value)
    return {'SATNA':'SOHAWAL','RAMPORBAGHELAN':'RAMPURBAGHELAN'}.get(n,n)

def read_js(path):
    return json.loads(path.read_text(encoding='utf-8-sig').split('=',1)[1].strip().rstrip(';'))

def number(value):
    s = str(value).strip().replace(',','')
    if not re.fullmatch(r'\d+',s): raise ValueError('Missing/invalid source count: '+s)
    return int(s)

# Flatten spans and retain links at their original column positions.
GRID = '''tables=>tables.map(t=>{const g=[];Array.from(t.rows).filter(r=>r.closest('table')===t).forEach((r,y)=>{g[y]??=[];let x=0;Array.from(r.cells).forEach(c=>{while(g[y][x]!==undefined)x++;const v={text:c.innerText.trim(),links:Array.from(c.querySelectorAll('a[href]')).map(a=>a.href)};for(let dy=0;dy<c.rowSpan;dy++){g[y+dy]??=[];for(let dx=0;dx<c.colSpan;dx++)g[y+dy][x+dx]=v}x+=c.colSpan})});return g})'''

def gp_counts(tables, expected_gp, expected_works, expected_created=None, total_gp=None, expected_yet=None):
    candidates=[]
    diagnostics=[]
    for table in tables:
        for hi, header in enumerate(table):
            names=[re.sub(r'\s+',' ',c['text']).lower() for c in header]
            gps=[i for i,s in enumerate(names) if re.fullmatch(r'(?:gram\s*)?panchayats?(?:\s*name)?|gp\s*name',s)]
            works=[i for i,s in enumerate(names) if re.search(r'(?:works?\s+received|received\s+(?:from\s+(?:yd|yuktdhara)|works?))',s) and not re.search(r'gp|panchayat',s)]
            if len(gps)!=1 or len(works)!=1:continue
            gi,wi=gps[0],works[0]; out={}; totals=[]
            created=[i for i,s in enumerate(names) if 'works created' in s and ('vb-g' in s or 'vb g' in s)]
            ci=created[0] if len(created)==1 else None
            pending=[i for i,s in enumerate(names) if "works yet to start" in s]
            yi=pending[0] if len(pending)==1 else None
            ongoing=[i for i,s in enumerate(names) if 'works ongoing' in s]
            oi=ongoing[0] if len(ongoing)==1 else None
            for row in table[hi+1:]:
                # Official tables have a second header row numbered 1,2,3,... .
                # It is column numbering, not a GP named "2" with three works.
                if all(c['text'].strip()==str(i+1) for i,c in enumerate(row)):continue
                if max(gi,wi)>=len(row):continue
                name=row[gi]['text'].strip()
                if re.search(r'\btotal\b',name,re.I):
                    totals.append(number(row[wi]['text']));continue
                if not name or norm(name) in {'PANCHAYAT','GRAM PANCHAYAT','PANCHAYATNAME'}:continue
                try:count=number(row[wi]['text'])
                except ValueError:continue
                key=norm(name)
                if key in out:raise RuntimeError('Duplicate GP in received-work source: '+name)
                out[key]={'gp':name,'worksReceived':count,'detailLinks':row[wi].get('links',[])}
                if ci is not None:
                    value=number(row[ci]['text'])
                    if value>count:raise RuntimeError('Created works exceed received GP works: '+name)
                    out[key]['worksCreated']=value
                    out[key]['createdDetailLinks']=row[ci].get('links',[])
                if yi is not None:out[key]['yetToStart']=number(row[yi]['text'])
                if oi is not None:
                    out[key]['ongoing']=number(row[oi]['text'])
                    out[key]['ongoingLinks']=row[oi].get('links',[])
            actual_works=sum(x['worksReceived'] for x in out.values())
            actual_gp=sum(x['worksReceived']>0 for x in out.values())
            actual_created=sum(x.get('worksCreated',0) for x in out.values())
            diagnostics.append('received GPs '+str(actual_gp)+'/'+str(expected_gp)+', received works '+str(actual_works)+'/'+str(expected_works)+', created works '+str(actual_created)+'/'+str(expected_created)+', created column '+str(ci is not None))
            if total_gp is None:
                if actual_works!=expected_works or actual_gp!=expected_gp:continue
            elif len(out)!=total_gp or not totals:continue
            if any(t!=actual_works for t in totals):continue
            if expected_created is not None and (ci is None or abs(sum(x.get('worksCreated',0) for x in out.values())-expected_created)>1):continue
            if expected_yet is not None and (yi is None or sum(x.get("yetToStart",0) for x in out.values())!=expected_yet):continue
            candidates.append(out)
    if not candidates:raise RuntimeError('GP detail does not reconcile: '+('; '.join(diagnostics) if diagnostics else 'received-work GP headers not found'))
    if any(c!=candidates[0] for c in candidates):raise RuntimeError('Ambiguous GP received-work tables')
    return list(candidates[0].values())

def work_types(tables, expected):
    candidates=[]
    for table in tables:
        for hi, header in enumerate(table):
            names=[re.sub(r'\s+',' ',c['text']).lower() for c in header]
            cols=[i for i,s in enumerate(names) if re.fullmatch(r'(?:permissible work|type of work|work type|work category|category of work|कार्य का प्रकार|कार्य प्रकार)',s)]
            if len(cols)!=1:continue
            ti=cols[0]; counts=defaultdict(int)
            for row in table[hi+1:]:
                if all(c['text'].strip()==str(i+1) for i,c in enumerate(row)):continue
                if ti>=len(row) or any(re.fullmatch(r'(?:grand )?total',c['text'].strip(),re.I) for c in row):continue
                try:number(row[0]['text'])
                except ValueError:continue
                value=row[ti]['text'].strip()
                if value:counts[value]+=1
            if (expected is None and counts) or sum(counts.values())==expected:candidates.append(dict(counts))
    if not candidates or any(x!=candidates[0] for x in candidates):
        raise RuntimeError('Work types missing or do not reconcile with received works')
    return candidates[0]

def load_finance():
    path=ROOT/'data'/'Ongoing_Works_dynamic_work_details_latest.csv'
    if not path.is_file():return {}
    out={}
    with path.open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            code=str(row.get('Work Code') or '').strip().upper()
            if not code:continue
            def amount(name):
                try:return float(str(row.get(name) or 0).replace(',',''))
                except ValueError:return 0.0
            out[code]={'sanction':amount('Total Sanction (Rs)'),'booked':amount('Booked Since Inception Wages (Rs)')+amount('Booked Since Inception Material (Rs)'),'status':str(row.get('Work Status') or '').strip().upper()}
    return out

def aggregate(blocks, details, mapping, finance):
    master={}
    for m in mapping:
        k=(jan(m['janpad']),norm(m['gp']))
        engineer=m.get('engineer','').strip()
        if not engineer or engineer.lower()=='unmapped':continue
        if k in master and master[k]!=engineer:raise RuntimeError('Conflicting GP engineer mapping: '+str(k))
        master[k]=engineer
    sums=defaultdict(lambda:{'gpReceived':0,'worksReceived':0,'workTypes':{},'typesComplete':True,'worksCreated':0,'createdWorkTypes':{},'createdTypesComplete':True,'yetToStart':0,'ongoing':0,'sanction':0.0,'booked':0.0,'financialComplete':True,'financialWorkCodes':0})
    for block in blocks:
        b=jan(block['block']); rows=details[b]
        if sum(r['worksReceived'] for r in rows)!=block['worksReceived'] or sum(r['worksReceived']>0 for r in rows)!=block['gpReceived']:
            raise RuntimeError('Block/GP totals mismatch: '+b)
        if sum(r.get('worksCreated',0) for r in rows)!=block['worksCreated']:
            raise RuntimeError('Created work GP/block totals mismatch: '+b)
        if all('yetToStart' in r for r in rows) and sum(r['yetToStart'] for r in rows)!=block['yetToStart']:
            raise RuntimeError('Yet-to-start GP/block totals mismatch: '+b)
        for r in rows:
            if not r['worksReceived']:continue
            k=(b,norm(r['gp']))
            if k not in master:raise RuntimeError('Received GP has no exact engineer mapping: '+str(k))
            a=sums[(b,master[k])];a['gpReceived']+=1;a['worksReceived']+=r['worksReceived'];a['worksCreated']+=r['worksCreated'];a['ongoing']+=r.get('ongoing',0)
            codes=sorted(set(str(code).strip().upper() for code in r.get('ongoingCodes',[]) if str(code).strip()))
            matched=[finance[code] for code in codes if code in finance and finance[code].get('status')=='ONGOING']
            if len(matched)!=len(codes) or (r.get('ongoing',0)>0 and not codes):a['financialComplete']=False
            else:
                a['sanction']+=sum(x['sanction'] for x in matched);a['booked']+=sum(x['booked'] for x in matched);a['financialWorkCodes']+=len(codes)
            if 'yetToStart' not in r or a['yetToStart'] is None:a['yetToStart']=None
            else:a['yetToStart']+=r['yetToStart']
            if r.get('worksCreated',0):
                if 'createdWorkTypes' not in r:a['createdTypesComplete']=False
                else:
                    for label,count in r['createdWorkTypes'].items():a['createdWorkTypes'][label]=a['createdWorkTypes'].get(label,0)+count
            if 'workTypes' not in r:a['typesComplete']=False
            else:
                for label,count in r['workTypes'].items():a['workTypes'][label]=a['workTypes'].get(label,0)+count
    # Explicit validated zeros for engineers with no receiving GP.
    for (b,g),e in master.items():sums[(b,e)]
    result=[]
    for (b,e),v in sorted(sums.items()):
        v['expPct']=round(v['booked']*100/v['sanction'],2) if v['financialComplete'] and v['sanction'] else (0.0 if v['financialComplete'] else None)
        v['remainingAmount']=max(0.0,v['sanction']-v['booked']) if v['financialComplete'] else None
        result.append({'janpad':b,'engineer':e,**v})
    return result


def block_counts(tables, previous):
    expected={jan(b['block']):b for b in previous}
    found={}
    fields=('gp','gpReceived','worksReceived','worksCreated','yetToStart','ongoing','completed')
    for table in tables:
        for row in table:
            if len(row)<9 or jan(row[1]['text']) not in expected:continue
            key=jan(row[1]['text'])
            try:values=[number(row[i]['text']) for i in range(2,9)]
            except ValueError:continue
            record={'block':expected[key]['block'],**dict(zip(fields,values))}
            if record['gp']!=expected[key]['gp']:raise RuntimeError('Official GP master changed: '+key)
            if key in found and found[key]!=record:raise RuntimeError('Conflicting official block rows: '+key)
            found[key]=record
    if set(found)!=set(expected):raise RuntimeError('Eight current official Yuktdhara parent rows required')
    return [found[jan(b['block'])] for b in previous]

def collect():
    from playwright.sync_api import sync_playwright
    summary=read_js(ROOT/'yuktdhara-official-data.js')
    blocks=summary['rows']
    if len(blocks)!=8 or len({jan(b['block']) for b in blocks})!=8:raise RuntimeError('Eight unique official blocks required')
    mapping=read_js(ROOT/'yuktdhara-data.js')['mapping']
    with sync_playwright() as p:
        try:browser=p.chromium.launch(channel='chrome',headless=True)
        except Exception:browser=p.chromium.launch(headless=True)
        try:
            context=browser.new_context(extra_http_headers={'Cache-Control':'no-cache','Pragma':'no-cache'})
            from vbgram_access import session_cookies
            cookies=session_cookies()
            if cookies:context.add_cookies(cookies)
            page=context.new_page()
            def fetch(url, timeout=60000):
                if urlparse(url).hostname!='vbgramgrep.dord.gov.in':raise RuntimeError('Unexpected official link host')
                response=page.goto(url,wait_until='domcontentloaded',timeout=timeout)
                if response and response.status>=400:raise RuntimeError('Official HTTP '+str(response.status))
                return page.locator('table').evaluate_all(GRID)
            top=fetch(summary['source']);links={}
            blocks=block_counts(top,blocks)
            date_node=page.locator('#ContentPlaceHolder1_Shedule_updated_date')
            if date_node.count():summary['officialDate']=date_node.inner_text().strip()
            summary['rows']=[dict(b) for b in blocks]
            summary['updatedAt']=datetime.now(timezone.utc).isoformat()
            print('Using current browser-session Yuktdhara parent totals for all 8 blocks',flush=True)
            debug=ROOT/'data'/'yuktdhara-received-debug';debug.mkdir(parents=True,exist_ok=True)
            (debug/'block-tables.json').write_text(json.dumps(top,ensure_ascii=False),encoding='utf-8')
            for table in top:
                for row in table:
                    if len(row)<5:continue
                    b=jan(row[1]['text'])
                    if b in {jan(x['block']) for x in blocks}:
                        # The portal can link the block name rather than the GP count.
                        urls=list(dict.fromkeys(u for i in (1,3,4) for u in row[i]['links']))
                        if urls:links[b]=urls
            details={}
            for block in blocks:
                b=jan(block['block'])
                if block['gpReceived']==0 and block['worksReceived']==0:details[b]=[];continue
                if b not in links:raise RuntimeError('GP drill-down link missing: '+b)
                errors=[]
                for attempt in range(1,4):
                    for link_index,url in enumerate(links[b]):
                        try:
                            tables=fetch(url)
                            (debug/(b+'-attempt-'+str(attempt)+'-link-'+str(link_index)+'.json')).write_text(json.dumps(tables,ensure_ascii=False),encoding='utf-8')
                            (debug/(b+'-tables.json')).write_text(json.dumps(tables,ensure_ascii=False),encoding='utf-8')
                            details[b]=gp_counts(tables,block['gpReceived'],block['worksReceived'],block['worksCreated'],block['gp'])
                            break
                        except Exception as e:
                            message=b+' attempt '+str(attempt)+': '+str(e)
                            errors.append(message)
                            print(message,flush=True)
                    if b in details:break
                    if attempt<3:time.sleep(2*attempt)
                if b not in details:raise RuntimeError(b+': '+'; '.join(errors))
            for block in blocks:
                rr=details[jan(block['block'])]
                block['summaryGpReceived']=block['gpReceived'];block['summaryWorksReceived']=block['worksReceived']
                if not all('yetToStart' in r for r in rr):raise RuntimeError('GP yet-to-start column missing: '+block['block'])
                if not all('ongoing' in r for r in rr) or sum(r['ongoing'] for r in rr)!=block['ongoing']:raise RuntimeError('Ongoing GP/block totals mismatch: '+block['block'])
                block['summaryYetToStart']=block['yetToStart']
                block['summaryWorksCreated']=block['worksCreated']
                block['detailWorksCreated']=sum(r.get('worksCreated',0) for r in rr)
                block['createdReconciled']=block['summaryWorksCreated']==block['detailWorksCreated']
                block['createdReconciliationNote']='MATCH' if block['createdReconciled'] else 'Official parent and GP drill-down differ by '+str(block['detailWorksCreated']-block['summaryWorksCreated'])
                block['worksCreated']=block['detailWorksCreated']
                block['yetToStart']=sum(r['yetToStart'] for r in rr)
                block['gpReceived']=sum(r['worksReceived']>0 for r in rr)
                block['worksReceived']=sum(r['worksReceived'] for r in rr)
            for rr in details.values():
                for gp in rr:
                    if not gp['ongoing']:continue
                    gp['ongoingCodes']=[]
                    for url in gp['ongoingLinks']:
                        try:
                            tables=fetch(url, timeout=25000)
                            gp['ongoingCodes']=sorted(set(re.findall(r'\b\d{10}/[A-Z0-9/]+/\d+\b', ' '.join(c['text'] for table in tables for row in table for c in row).upper())))
                            if gp['ongoingCodes']:break
                        except Exception as exc:
                            print('Ongoing detail unavailable: '+gp['gp']+' '+str(exc),flush=True)
            work_debug=[]
            pending=sum(gp['worksReceived']>0 for gp_rows in details.values() for gp in gp_rows)
            done=0
            print('Fetching received-work types for '+str(pending)+' receiving GPs...',flush=True)
            for block_name,gp_rows in details.items():
                for gp in gp_rows:
                    if not gp['worksReceived']:continue
                    done+=1
                    print('Work details ['+str(done)+'/'+str(pending)+'] '+block_name+' / '+gp['gp'],flush=True)
                    for field,link_field,expected in (
                        ('workTypes','detailLinks',gp['worksReceived']),
                        ('createdWorkTypes','createdDetailLinks',None),
                    ):
                        if field=='createdWorkTypes' and not gp.get('worksCreated',0):continue
                        for url in gp.get(link_field,[]):
                            if not url.startswith('https://vbgramgrep.dord.gov.in/'):continue
                            for attempt in range(1,4):
                                try:
                                    tables=fetch(url, timeout=30000)
                                    gp[field]=work_types(tables,expected)
                                    work_debug.append({'block':block_name,'gp':gp['gp'],'kind':field,'expected':expected,'tables':tables})
                                    print('  Verified '+field+': '+str(sum(gp[field].values())),flush=True)
                                    break
                                except Exception as e:
                                    gp['typeMessage']=str(e)
                                    print('  '+field+' attempt '+str(attempt)+': '+str(e)[:160],flush=True)
                            if field in gp:break
                    (debug/'work-details.json').write_text(json.dumps(work_debug,ensure_ascii=False),encoding='utf-8')
            rows=aggregate(blocks,details,mapping,load_finance())
        finally:browser.close()
    (ROOT/'yuktdhara-official-data.js').write_text('window.YUKTDHARA_REPORT='+json.dumps(summary,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
    return {'success':True,'updatedAt':datetime.now(timezone.utc).isoformat(),'officialDate':summary.get('officialDate'),'blocks':blocks,'rows':rows,'gpProgress':{b:[{k:r.get(k,[]) for k in ('gp','worksReceived','worksCreated','ongoing','ongoingCodes')} for r in rr] for b,rr in details.items()},'source':summary['source']}

def main():
    output=ROOT/OUTPUT
    previous=read_js(output) if output.exists() else {}
    try:
        payload=collect()
        if payload.get('rows') and all(r.get('typesComplete') is True for r in payload['rows']):
            payload['completeCategorySnapshot']={'officialDate':payload.get('officialDate'),'rows':payload['rows'],'total':sum(r['worksReceived'] for r in payload['rows'])}
        elif previous.get('completeCategorySnapshot'):
            payload['completeCategorySnapshot']=previous['completeCategorySnapshot']
        elif previous.get('rows') and all(r.get('typesComplete') is True for r in previous['rows']):
            payload['completeCategorySnapshot']={'officialDate':previous.get('officialDate'),'rows':previous['rows'],'total':sum(r['worksReceived'] for r in previous['rows'])}
        print('Yuktdhara received GP/engineer counts reconciled for 8 blocks; work categories complete: '+str(all(r.get('typesComplete') is True for r in payload['rows'])),flush=True)
    except Exception as e:
        payload=read_js(output) if output.exists() else {'rows':[],'blocks':[]}
        payload.update(success=False,message=str(e))
        print('YUKTDHARA RECEIVED NOT REFRESHED: '+str(e)+'; previous detail retained with its original date.',flush=True)
    payload['checkedAt']=datetime.now(timezone.utc).isoformat()
    temp=output.with_suffix('.tmp');temp.write_text('window.YUKTDHARA_RECEIVED='+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8');temp.replace(output)

if __name__=='__main__':main()
