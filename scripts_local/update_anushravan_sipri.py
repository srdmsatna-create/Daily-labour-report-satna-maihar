#!/usr/bin/env python3
"""Fetch official SIPRI Anushravan RFI totals for Satna and Maihar."""
import csv, json, re, ssl, time, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
HOME='https://sipri.mp.gov.in/AnushravanDashboard/anushravan_dashboard'
DISTRICTS={'429':'SATNA','784':'MAIHAR'}
IST=timezone(timedelta(hours=5,minutes=30))
SSL_CONTEXT=ssl.create_default_context()
SSL_CONTEXT.options |= getattr(ssl,'OP_LEGACY_SERVER_CONNECT',0x4)
try: SSL_CONTEXT.set_ciphers('DEFAULT:@SECLEVEL=1')
except ssl.SSLError: pass

def get(url):
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36'})
 with urllib.request.urlopen(req,timeout=120,context=SSL_CONTEXT) as r:return r.read().decode('utf-8','ignore')

def post(url,payload):
 req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/128 Safari/537.36'})
 with urllib.request.urlopen(req,timeout=180,context=SSL_CONTEXT) as r:data=json.loads(r.read())
 if not data.get('isSuccess'):
  if str(data.get('message','')).strip().casefold()=='list not found':return []
  raise RuntimeError(data.get('message') or 'SIPRI API failed')
 return data.get('data') or []

def post_ready(url,body,ready,what,attempts=8):
 """SIPRI sometimes returns an empty/zero warm-up response before real data."""
 last=[]
 for attempt in range(1,attempts+1):
  last=post(url,body)
  if ready(last):return last
  if attempt<attempts:
   print(f'WAIT: {what} warm-up response {attempt}/{attempts}; retrying in 5 seconds',flush=True)
   time.sleep(5)
 raise RuntimeError(f'{what} remained empty/zero after {attempts} official API attempts')

def source_config():
 html=get(HOME);m=re.search(r'src=["\']([^"\']*main-[^"\']+\.js)',html,re.I)
 if not m:raise RuntimeError('SIPRI application script not found')
 js=get(urllib.request.urljoin(HOME,m.group(1)))
 base=re.search(r'apiBaseUrl:"([^"]+)"',js);token=re.search(r'apiToken:"([^"]+)"',js)
 if not base or not token:raise RuntimeError('SIPRI public dashboard API configuration not found')
 return base.group(1),token.group(1)

def payload(token,dist,engineer='0'):
 return {'token':token,'dist_cd':dist,'b_cd':'0','lgd_gp_cd':'0','sub_engg_id':str(engineer),'category_id':'0','sub_category_id':'0','from_date':'','to_date':'','approval_status':'0'}

def pick(row,*names,default=''):
 for name in names:
  value=row.get(name)
  if value not in (None,''):return value
 return default

def main():
 base,token=source_config();api=base+'/JalRekhaAnushrawan'
 janpads=[];engineers=[];detail_rows=[]
 for dist,district in DISTRICTS.items():
  # Satna has live RFIs and must never be accepted as an all-zero response.
  # Maihar is currently legitimately zero on the official district dashboard.
  ready=(lambda rows:any(int(r.get('rfi_raised') or 0)>0 for r in rows)) if district=='SATNA' else (lambda rows:len(rows)==3)
  rows=post_ready(api+'/Get_DistrictSummary_JRAnushr',payload(token,dist),ready,f'{district} Janpad summary')
  for r in rows:
   janpads.append({'district':district,'janpad':r['block_nm'],'blockCode':str(r['block_cd']),'raised':int(r.get('rfi_raised') or 0),'pending':int(r.get('pending_se') or 0),'approved':int(r.get('approved') or 0),'rejected':int(r.get('rejected') or 0)})
 def block_details(j):
  body={'token':token,'dist_cd':'429' if j['district']=='SATNA' else '784','b_cd':j['blockCode'],'lgd_gp_cd':'0','sub_engg_id':0,'category_id':0,'sub_category_id':0,'from_date':'','to_date':'','approval_status':'0'}
  expected_count=int(j['raised'])
  rows=post_ready(api+'/Get_DashbordList_JRAnushr',body,lambda rows:len(rows)>=expected_count,f"{j['district']} / {j['janpad']} detail") if expected_count else []
  return j,rows
 with ThreadPoolExecutor(max_workers=8) as pool:
  futures={pool.submit(block_details,j):j for j in janpads}
  for f in as_completed(futures):
   j,rows=f.result()
   for row in rows:
    row['_district']=j['district'];row['_janpad']=j['janpad']
   detail_rows.extend(rows)
 expected={'SATNA':5,'MAIHAR':3}
 if {d:sum(r['district']==d for r in janpads) for d in expected}!=expected:raise RuntimeError('SIPRI did not return all 8 Janpads')
 master={}
 with (ROOT/'gp-sector-engineer-master-01-11-2026.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):master[str(r['GP_LGD_Code']).strip()]=(r['Sub_Engineer'].strip() or 'Unmapped',r['Sector'].strip())
 grouped={}; category_grouped={}; engineer_category_grouped={};official_details=[]
 for r in detail_rows:
  district=str(r.get('_district') or DISTRICTS.get(str(pick(r,'dist_cd','district_code')),'UNMAPPED'));janpad=str(r.get('_janpad') or pick(r,'block_nm','block','janpad_name')).strip();gpcode=str(pick(r,'lgd_gp_cd','gp_code')).strip()
  engineer,sector=master.get(gpcode,('Unassigned / GP mapping unavailable',''))
  key=(district,janpad,engineer,sector);x=grouped.setdefault(key,{'district':district,'janpad':janpad,'engineer':engineer,'sector':sector,'raised':0,'pending':0,'approved':0,'rejected':0})
  x['raised']+=1;status=str(pick(r,'approval_status','approvalStatus','rfi_status','status')).strip().casefold()
  if status=='approved':x['approved']+=1
  elif status=='rejected':x['rejected']+=1
  else:x['pending']+=1
  category=str(pick(r,'category_nm','category_name','categoryName','category',default='Unspecified')).strip();sub_category=str(pick(r,'sub_category_nm','sub_category_name','subCategoryName','subCategory',default='Unspecified')).strip()
  gp_name=str(pick(r,'gp_nm','gp_name','gram_panchayat','panchayat_name')).strip()
  rfi_date=str(pick(r,'rfi_date','created_date','inspection_date','entry_date','createdAt')).strip()
  official_details.append({'district':district,'janpad':janpad,'gp':gp_name,'gpCode':gpcode,'engineer':engineer,'sector':sector,'category':category,'subCategory':sub_category,'status':status or 'pending','date':rfi_date})
  ck=(district,janpad,category,sub_category);c=category_grouped.setdefault(ck,{'district':district,'janpad':janpad,'category':category,'subCategory':sub_category,'raised':0,'pending':0,'approved':0,'rejected':0})
  ek=(district,janpad,engineer,sector,category,sub_category);e=engineer_category_grouped.setdefault(ek,{'district':district,'janpad':janpad,'engineer':engineer,'sector':sector,'category':category,'subCategory':sub_category,'raised':0,'pending':0,'approved':0,'rejected':0})
  for y in (c,e):
   y['raised']+=1
   if status=='approved':y['approved']+=1
   elif status=='rejected':y['rejected']+=1
   else:y['pending']+=1
 engineers=list(grouped.values())
 satna_total=sum(r['raised'] for r in janpads if r['district']=='SATNA')
 if satna_total<=0:raise RuntimeError('Satna official Janpad total is zero; refusing to publish a false zero report')
 if len([r for r in detail_rows if r.get('_district')=='SATNA'])!=satna_total:
  raise RuntimeError('Satna detail count does not match official Janpad total')
 for d in expected:
  j=[r for r in janpads if r['district']==d];e=[r for r in engineers if r['district']==d]
  for k in ('raised','pending','approved','rejected'):
   if sum(r[k] for r in e)!=sum(r[k] for r in j):raise RuntimeError(f'{d} engineer totals do not reconcile for {k}')
 category_rows=list(category_grouped.values());engineer_category_rows=list(engineer_category_grouped.values())
 for d in expected:
  j=[r for r in janpads if r['district']==d]
  for collection,label in ((category_rows,'category'),(engineer_category_rows,'engineer/category')):
   z=[r for r in collection if r['district']==d]
   for k in ('raised','pending','approved','rejected'):
    if sum(r[k] for r in z)!=sum(r[k] for r in j):raise RuntimeError(f'{d} {label} totals do not reconcile for {k}')
 data={'verified':True,'officialDate':datetime.now(IST).strftime('%d-%m-%Y'),'fetchedAt':datetime.now(timezone.utc).isoformat(),'source':HOME,'sourceLabel':'Official SIPRI Anushravan API; Sub Engineer from verified GP allocation master','janpadRows':sorted(janpads,key=lambda r:(r['district'],r['janpad'])),'engineerRows':sorted(engineers,key=lambda r:(r['district'],r['janpad'],r['engineer'].casefold(),r['sector'])),'categoryRows':sorted(category_rows,key=lambda r:(r['district'],r['janpad'],r['category'],r['subCategory'])),'engineerCategoryRows':sorted(engineer_category_rows,key=lambda r:(r['district'],r['janpad'],r['engineer'].casefold(),r['category'],r['subCategory'])),'detailRows':official_details}
 out=ROOT/'anushravan-sipri-data.js';tmp=out.with_suffix('.tmp');tmp.write_text('window.ANUSHRAVAN_SIPRI='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8');tmp.replace(out)
 print('SUCCESS: SIPRI Anushravan',len(janpads),'Janpads and',len(engineers),'Sub Engineer/Janpad rows')

if __name__=='__main__':main()
