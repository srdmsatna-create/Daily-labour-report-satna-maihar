#!/usr/bin/env python3
"""Fetch official JGSA 3.0 ranking tables; never substitutes JGSA 2.0 data."""
import json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'jgsa3-live-data.js'
URLS={
 'district':'https://jgsa.nregsmp.org/rankings.php?level=district',
 'block':'https://jgsa.nregsmp.org/rankings.php?level=block&district=1712',
 'gp':'https://jgsa.nregsmp.org/rankings.php?level=gp&district=1712'
}
PARAMETERS=(r'budget|बजट',r'new\s*work|नवीन',r'mwc',r'svs',r'pre.?abhiyan|पूर्व')
def clean(x):return re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',x or '')).strip()
def parse(source):
 tables=[]
 for table in re.findall(r'<table[^>]*>(.*?)</table>',source,re.I|re.S):
  rows=[]
  for tr in re.findall(r'<tr[^>]*>(.*?)</tr>',table,re.I|re.S):
   cells=[clean(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>',tr,re.I|re.S)]
   if cells:rows.append(cells)
  if len(rows)>1:tables.append(rows)
 if not tables:raise RuntimeError('No official ranking table found')
 rows=max(tables,key=len)
 return {'headers':rows[0],'rows':rows[1:]}
def validate_table(level,table):
 headers=[str(x).strip() for x in table['headers']]
 joined=' | '.join(headers)
 missing=[pattern for pattern in PARAMETERS if not re.search(pattern,joined,re.I)]
 if missing:raise RuntimeError(f'Official {level} table is missing JGSA 3.0 parameter columns: {missing}')
 if not re.search(r'composite|total\s*score|\bscore\b|कुल अंक|समग्र',joined,re.I):
  raise RuntimeError(f'Official {level} table is missing Composite Score')
def rendered_table(page):
 """Read every official DataTable page, not only the first 100 visible GPs."""
 # Prefer the portal's "All" page-size option when it exists.
 for select in page.locator('select').all():
  try:
   options=select.locator('option').evaluate_all("os=>os.map(o=>({v:o.value,t:(o.innerText||'').trim()}))")
   choice=next((o['v'] for o in options if o['v']=='-1' or re.search(r'\ball\b|सभी',o['t'],re.I)),None)
   if choice is not None:
    select.select_option(choice);page.wait_for_timeout(500)
  except Exception:pass
 dom_tables=page.locator('table').evaluate_all("""tables=>tables.map(t=>[...t.querySelectorAll('tr')].map(tr=>[...tr.querySelectorAll('th,td')].map(c=>(c.innerText||'').replace(/\\s+/g,' ').trim())).filter(r=>r.length))""")
 dom_tables=[t for t in dom_tables if len(t)>1]
 if not dom_tables:raise RuntimeError('No rendered official ranking table found')
 rows=max(dom_tables,key=len);headers=rows[0];collected=rows[1:];seen={tuple(r) for r in collected}
 # DataTables variants keep only the current page in the DOM. Walk Next until disabled.
 next_selectors=('button.dt-paging-button.next','a.paginate_button.next','button[aria-label*="Next"]','a[aria-label*="Next"]')
 for _ in range(100):
  nxt=next((page.locator(s).last for s in next_selectors if page.locator(s).count()),None)
  if nxt is None:break
  try:
   disabled=nxt.is_disabled() or 'disabled' in (nxt.get_attribute('class') or '').lower() or nxt.get_attribute('aria-disabled')=='true'
   if disabled:break
   before=tuple(collected[-1]) if collected else ()
   nxt.click();page.wait_for_timeout(350)
   current=page.locator('table').evaluate_all("""tables=>tables.map(t=>[...t.querySelectorAll('tr')].map(tr=>[...tr.querySelectorAll('th,td')].map(c=>(c.innerText||'').replace(/\\s+/g,' ').trim())).filter(r=>r.length))""")
   current=max((t for t in current if len(t)>1),key=len)
   added=0
   for row in current[1:]:
    key=tuple(row)
    if key not in seen:seen.add(key);collected.append(row);added+=1
   if not added or (collected and tuple(collected[-1])==before):break
  except Exception:break
 return {'headers':headers,'rows':collected}
def main():
 from playwright.sync_api import sync_playwright
 result={}
 with sync_playwright() as pw:
  browser=None
  launch_errors=[]
  for channel in ('chrome','msedge',None):
   try:
    browser=pw.chromium.launch(headless=True,args=['--disable-http2'],**({'channel':channel} if channel else {}));break
   except Exception as exc:launch_errors.append(str(exc))
  if browser is None:raise RuntimeError('Chrome/Edge launch failed: '+' | '.join(launch_errors))
  page=browser.new_page(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128 Safari/537.36')
  for level,url in URLS.items():
   last_error=None
   for attempt in range(1,4):
    try:
     page.goto(url,wait_until='domcontentloaded',timeout=90000)
     page.wait_for_selector('table tr',timeout=60000)
     page.wait_for_timeout(1500)
     result[level]=rendered_table(page)
     validate_table(level,result[level])
     break
    except Exception as exc:
     last_error=exc
     if attempt==3:raise RuntimeError(f'Official {level} ranking unavailable after 3 page retries: {exc}')
     page.wait_for_timeout(2000*attempt)
  browser.close()
 if len(result['district']['rows'])!=52:raise RuntimeError(f"Official JGSA 3.0 district ranking incomplete: expected 52, got {len(result['district']['rows'])}; previous verified data retained")
 if len(result['block']['rows'])!=8:raise RuntimeError('Official JGSA 3.0 requires exactly 8 Satna-Maihar block rows; previous verified data retained')
 if len(result['gp']['rows'])!=695:raise RuntimeError(f"Official JGSA 3.0 GP ranking incomplete: expected 695, got {len(result['gp']['rows'])}; previous verified data retained")
 payload={'officialDate':datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime('%d-%m-%Y'),'source':URLS['block'],'verified':True,**result}
 OUT.write_text('window.JGSA3_LIVE='+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
 print('JGSA 3.0 official ranking updated:',len(result['district']['rows']),'district,',len(result['block']['rows']),'block and',len(result['gp']['rows']),'GP rows')
if __name__=='__main__':main()
