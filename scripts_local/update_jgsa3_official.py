#!/usr/bin/env python3
"""Fetch official JGSA 3.0 ranking tables; never substitutes JGSA 2.0 data."""
import csv, json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'jgsa3-live-data.js'
BASE='https://jgsa.nregsmp.org/'
URLS={'block':BASE+'rankings.php?level=block&district=1712','gp':BASE+'rankings.php?level=gp&district=1712'}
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
def parse_rendered_tables(page):
 tables=page.locator('table').evaluate_all("""tables=>tables.map(table=>Array.from(table.rows).map(row=>Array.from(row.cells).map(cell=>(cell.innerText||'').replace(/\\s+/g,' ').trim())).filter(row=>row.length)).filter(rows=>rows.length>1)""")
 if not tables:raise RuntimeError('No rendered official ranking table found')
 rows=max(tables,key=len)
 return {'headers':rows[0],'rows':rows[1:]}
def number(text):
 return float(str(text).replace(',','').replace('₹','').strip())
def metric(text,label,pattern):
 m=re.search(pattern,text,re.I|re.S)
 return number(m.group(1)) if m else None
def dashboard(page):
 text=re.sub(r'\s+',' ',page.locator('body').inner_text()).strip()
 data={
  'totalWorks':metric(text,'total works',r'([\d,]+)\s+TOTAL WORKS'),
  'completedWorks':metric(text,'completed works',r'([\d,]+)\s+COMPLETED WORKS'),
  'completed':metric(text,'completed',r'Completed:\s*([\d,]+)'),
  'physicallyCompleted':metric(text,'physically completed',r'Physically completed:\s*([\d,]+)'),
  'totalExpenditureCr':metric(text,'total expenditure',r'₹\s*([\d,]+(?:\.\d+)?)\s*Cr\s+TOTAL EXPENDITURE'),
  'abhiyanExpenditureCr':metric(text,'abhiyan expenditure',r'Expenditure during Abhiyan\s+₹\s*([\d,]+(?:\.\d+)?)\s*Cr'),
  'gpsFiveWorks':metric(text,'five works',r'GPs with 5\+ new water works\s+([\d,]+)'),
  'budgetGpsPercent':metric(text,'budget target',r'GPs meeting 50% budget target\s+([\d,]+(?:\.\d+)?)%'),
  'mwcRecharge':metric(text,'MWC recharge',r'Recharge works in MWC blocks\s+([\d,]+)'),
  'svsRecharge':metric(text,'SVS recharge',r'Recharge works in SVS GPs\s+([\d,]+)'),
  'preCompletedPercent':metric(text,'pre completed',r'Pre-Abhiyan works completed\s+([\d,]+(?:\.\d+)?)%'),
 }
 if data['totalWorks'] is None or data['abhiyanExpenditureCr'] is None:raise RuntimeError('Official dashboard summary incomplete')
 return data
def norm(value):return re.sub(r'[^A-Z0-9\u0900-\u097f]+','',str(value or '').upper())
def engineer_mapping():
 path=ROOT/'gp-sector-engineer-master-01-11-2026.csv'
 rows=[];seen=set()
 with path.open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):
   janpad=str(r.get('Janpad') or r.get('Block') or r.get('block') or '').strip().upper()
   gp=str(r.get('Gram_Panchayat') or r.get('GP') or r.get('gp') or '').strip()
   cluster=str(r.get('Sector') or r.get('Cluster') or r.get('cluster') or '').strip()
   engineer=str(r.get('Sub_Engineer') or r.get('Engineer') or r.get('engineer') or '').strip()
   key=(norm(janpad),norm(gp))
   if not key[0] or not key[1] or key in seen:continue
   seen.add(key);rows.append({'janpad':janpad,'gp':gp,'cluster':cluster,'engineer':engineer})
 # User-verified Majhgawan cluster ownership.
 for r in rows:
  if norm(r['janpad'])=='MAJHGAWAN' and norm(r['cluster'])=='PRATAPPUR':r['engineer']='अखिलेश सोनी'
  if norm(r['janpad'])=='MAJHGAWAN' and norm(r['cluster'])=='BADKHERA':r['engineer']='सत्य नारायण मिश्रा'
  if norm(r['janpad'])=='RAMPUR BAGHELAN' and norm(r['cluster'])=='SAJJANPUR':r['engineer']='मोतीलाल लढ़िया अति0'
  if norm(r['janpad'])=='MAIHAR' and norm(r['cluster'])=='AMDARA':r['engineer']='धनंजय त्रिपाठी अति0'
  if norm(r['janpad'])=='AMARPATAN' and norm(r['cluster'])=='TALA':r['engineer']='ब्रजेश सिंह'
 return rows
def main():
 from playwright.sync_api import sync_playwright
 ist=timezone(timedelta(hours=5,minutes=30));today=datetime.now(ist);iso=today.strftime('%Y-%m-%d');display=today.strftime('%d-%m-%Y')
 result={}
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True);page=browser.new_page(user_agent='Mozilla/5.0 Chrome/128 Safari/537.36')
  page.goto(BASE+'?date='+iso,wait_until='domcontentloaded',timeout=120000)
  page.wait_for_function("document.body.innerText.includes('TOTAL WORKS')",timeout=90000);summary=dashboard(page)
  for level,url in URLS.items():
   page.goto(url+'&date='+iso,wait_until='domcontentloaded',timeout=120000)
   page.locator('table').first.wait_for(state='visible',timeout=60000)
   result[level]=parse_rendered_tables(page)
  works_url=BASE+'works.php?date='+iso+'&district=1712'
  page.goto(works_url,wait_until='domcontentloaded',timeout=120000)
  page.locator('table').first.wait_for(state='visible',timeout=60000)
  works=parse_rendered_tables(page)
  works_text=re.sub(r'\s+',' ',page.locator('body').inner_text())
  works_match=re.search(r'([\d,]+)\s+works',works_text,re.I)
  if not works_match or len(works['rows'])<100:raise RuntimeError('Official JGSA works table incomplete')
  summary['districtWorks']=number(works_match.group(1))
  browser.close()
 if len(result['block']['rows'])!=8:raise RuntimeError('Official JGSA 3.0 block ranking must contain exactly 8 Satna/Maihar blocks; previous verified data retained')
 payload={'officialDate':display,'source':URLS['block'],'dashboardSource':BASE+'?date='+iso,'worksSource':works_url,'verified':True,'dashboard':summary,'works':works,'engineerMapping':engineer_mapping(),**result}
 OUT.write_text('window.JGSA3_LIVE='+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
 print('JGSA 3.0 official ranking updated:',len(result['block']['rows']),'block rows')
if __name__=='__main__':main()
