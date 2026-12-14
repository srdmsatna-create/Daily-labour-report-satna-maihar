#!/usr/bin/env python3
"""Refresh official SUGAM Samparkta proposed-road totals and engineer mapping."""
import csv,json,re,ssl,unicodedata,urllib.request
from datetime import datetime,timezone,timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE='https://sipri.mp.gov.in/sipri_api/api/RIMS'
TOKEN='8KQ1I4HZ-7e66ded3-29c3-41e2-be86-b2476d6f7b6a'
DISTRICTS={'429':'SATNA','784':'MAIHAR'}
IST=timezone(timedelta(hours=5,minutes=30))
SSL_CONTEXT=ssl.create_default_context()
SSL_CONTEXT.options |= getattr(ssl,'OP_LEGACY_SERVER_CONNECT',0x4)
try: SSL_CONTEXT.set_ciphers('DEFAULT:@SECLEVEL=1')
except ssl.SSLError: pass

def norm(v):return re.sub(r'[^A-Z0-9]','',unicodedata.normalize('NFKD',str(v or '')).encode('ascii','ignore').decode().upper())
def post(endpoint,payload):
 req=urllib.request.Request(BASE+'/'+endpoint,data=json.dumps({'token':TOKEN,**payload}).encode(),headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 Chrome/128 Safari/537.36'})
 with urllib.request.urlopen(req,timeout=180,context=SSL_CONTEXT) as r:data=json.load(r)
 if not data.get('isSuccess'):raise RuntimeError(data.get('message') or endpoint+' failed')
 return data.get('data') or []
def status_key(value):
 s=str(value or '').casefold()
 if 'reject' in s:return 'rejected'
 if 'state' in s or 'reviewed' in s:return 'stateReviewed'
 if 'executive' in s or ' ee' in s:return 'eeApproved'
 if 'assistant' in s or ' ae' in s:return 'aeApproved'
 return 'pending'
def bucket(key,base):
 return base.setdefault(key,{'roads':0,'lengthKm':0.0,'pending':0,'aeApproved':0,'eeApproved':0,'stateReviewed':0,'rejected':0,'culverts':0,'workCodeAssigned':0})

def main():
 gpmap={}
 with (ROOT/'gp-sector-engineer-master-01-11-2026.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):
   for name in (r.get('Gram_Panchayat'),r.get('GP_20Sep_Name')):
    gpmap[(norm(r.get('District')),norm(r.get('Janpad')),norm(name))]=(r.get('Sub_Engineer','').strip() or 'Unmapped',r.get('Sector','').strip())
 source_district_rows=[];janpad={};engineers={};details=[]
 for code,source_district in DISTRICTS.items():
  summary=post('Get_ProposedRoad_CountDashboard_RIMS',{'dist_cd':code,'approval_status':0})
  roads=post('Get_ProposedRoad_List_RIMS',{'dist_cd':code,'approval_status_id':0})
  if not summary or int(summary[0].get('proposed_nos') or 0)!=len(roads):raise RuntimeError(source_district+' proposed-road detail does not match dashboard total')
  s=summary[0];source_district_rows.append({'district':source_district,'roads':len(roads),'lengthKm':float(s.get('proposed_km') or 0),'aeApproved':int(s.get('ae_nos') or 0),'eeApproved':int(s.get('ee_nos') or 0),'stateReviewed':int(s.get('sa_nos') or 0),'rejected':int(s.get('rejected_nos') or 0)})
  for r in roads:
   j=str(r.get('b_nm_e') or 'Unmapped').strip();district='MAIHAR' if norm(j) in {'AMARPATAN','MAIHAR','RAMNAGAR'} else 'SATNA';gp=str(r.get('gp_nm_e') or 'Unmapped').strip();eng,sector=gpmap.get((norm(district),norm(j),norm(gp)),('Unassigned / GP mapping unavailable',''))
   st=status_key(r.get('approval_status'));length=float(r.get('road_length') or 0);culverts=int(r.get('culvert_count') or 0);assigned=1 if str(r.get('work_code_assigned')).casefold()=='yes' else 0
   for x in (bucket((district,j),janpad),bucket((district,j,eng,sector),engineers)):
    x['roads']+=1;x['lengthKm']+=length;x[st]+=1;x['culverts']+=culverts;x['workCodeAssigned']+=assigned
   details.append({'district':district,'janpad':j,'gp':gp,'engineer':eng,'sector':sector,'roadName':str(r.get('proposed_road_name') or ''),'status':str(r.get('approval_status') or ''),'lengthKm':length,'culverts':culverts,'workCodeAssigned':bool(assigned),'createdAt':str(r.get('created_at') or '')})
 def expand(m,names):return [{**dict(zip(names,k)),**v} for k,v in m.items()]
 janpad_rows=expand(janpad,['district','janpad']);engineer_rows=expand(engineers,['district','janpad','engineer','sector'])
 district_rows=[]
 for d in DISTRICTS.values():
  parts=[x for x in janpad_rows if x['district']==d];tot={k:sum(float(x.get(k) or 0) for x in parts) for k in ('roads','lengthKm','pending','aeApproved','eeApproved','stateReviewed','rejected','culverts','workCodeAssigned')};tot['district']=d;district_rows.append(tot)
  expected=tot['roads']
  if sum(x['roads'] for x in janpad_rows if x['district']==d)!=expected or sum(x['roads'] for x in engineer_rows if x['district']==d)!=expected:raise RuntimeError(d+' mapped totals do not reconcile')
 if len({(x['district'],norm(x['janpad'])) for x in janpad_rows})!=8:raise RuntimeError('Current Satna/Maihar split must contain exactly 8 Janpads')
 data={'verified':True,'officialDate':datetime.now(IST).strftime('%d-%m-%Y'),'fetchedAt':datetime.now(timezone.utc).isoformat(),'source':'https://sipri.mp.gov.in/SipriDashboard/','districtRows':district_rows,'sourceDistrictRows':source_district_rows,'administrativeNote':'Legacy source-district records are regrouped by current Janpad: Satna 5, Maihar 3.','janpadRows':sorted(janpad_rows,key=lambda x:(x['district'],x['janpad'])),'engineerRows':sorted(engineer_rows,key=lambda x:(x['district'],x['janpad'],x['engineer'])),'detailRows':details}
 out=ROOT/'sugam-samparkta-data.js';tmp=out.with_suffix('.tmp');tmp.write_text('window.SUGAM_SAMPARKTA='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8');tmp.replace(out)
 print('SUCCESS: SUGAM Samparkta',sum(x['roads'] for x in district_rows),'roads,',len(janpad_rows),'Janpad rows,',len(engineer_rows),'engineer rows')
if __name__=='__main__':main()
