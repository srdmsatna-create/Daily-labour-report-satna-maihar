#!/usr/bin/env python3
"""Fetch official JGSA 3.0 ranking tables; never substitutes JGSA 2.0 data."""
import json, re
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'jgsa3-live-data.js'
URLS={'block':'https://jgsa.nregsmp.org/rankings.php?level=block&district=1712','gp':'https://jgsa.nregsmp.org/rankings.php?level=gp&district=1712'}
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
def main():
 from playwright.sync_api import sync_playwright
 result={}
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True);page=browser.new_page(user_agent='Mozilla/5.0 Chrome/128 Safari/537.36')
  for level,url in URLS.items():
   page.goto(url,wait_until='domcontentloaded',timeout=90000);result[level]=parse(page.content())
  browser.close()
 expected={'AMARPATAN','MAIHAR','MAJHGAWAN','NAGOD','RAMNAGAR','RAMPUR BAGHELAN','SATNA','UNCHAHARA'}
 rows=result['block']['rows']
 blocks=[re.sub(r' (?:MWC )?SATNA,.*$', '', row[1].upper()) for row in rows if len(row)>1]
 if len(blocks)!=len(expected) or set(blocks)!=expected:
  raise RuntimeError('Official JGSA 3.0 rankings must contain all eight Satna-Maihar Janpads')
 payload={'officialDate':datetime.now(timezone(timedelta(hours=5,minutes=30))).strftime('%d-%m-%Y'),'source':URLS['block'],'verified':True,**result}
 OUT.write_text('window.JGSA3_LIVE='+json.dumps(payload,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8')
 print('JGSA 3.0 official ranking updated:',len(result['block']['rows']),'block rows')
if __name__=='__main__':main()
