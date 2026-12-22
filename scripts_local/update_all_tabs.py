"""Refresh each dashboard data feed independently; roll back failed partial writes."""
import csv,gzip,json,os,subprocess,sys,runpy,time,codecs
from pathlib import Path
from datetime import datetime,timezone,timedelta
IST=timezone(timedelta(hours=5,minutes=30))
ROOT=Path(__file__).resolve().parent.parent
GP_URL=os.environ.get('VBGRAM_DAILY_REPORT_URL','').strip() or runpy.run_path(str(ROOT/'scripts_local/local_auto_update.py'),run_name='source_config')['REPORT_URL']
GROUPS=[
 ('verified_gp_mapping',[
  ['scripts_local/build_jgsa_engineer_cluster_map.py'],
  ['scripts_local/remap_ek_bagiya_verified_master.py']
 ],['jgsa-engineer-cluster-map.js','ek-bagiya/data.js','ek-bagiya/dashboard.html']),
 ('jgsa3_official',[['scripts_local/update_jgsa3_official.py']],['jgsa3-live-data.js']),
 ('jgsa3_work_monitor',[["scripts_local/update_jgsa3_official_works.py"],["scripts_local/update_jgsa3_work_monitor.py"]],['data/jgsa3-official-works-latest.json','jgsa3-work-monitor-data.js']),
 ('shramik_s58_ongoing',[['scripts_local/update_shramik_s58.py']],['shramik-s58-ongoing.js']),
 ('shramik_r511_persondays',[['scripts_local/update_shramik_persondays.py']],['shramik-r511-persondays.js']),
 ('shramik_complete',[
  ['scripts_local/local_auto_update.py'],['scripts/merge_official_summary.py'],
  ['scripts_local/update_gp_emuster.py','--url',GP_URL],
  ['scripts_local/update_shramik_niyojan.py'],['scripts_local/update_shramik_state.py'],
  ['scripts_local/update_shramik_approved.py']
 ],['auto-data.js','auto-status.js','data/official-summary.csv','data/fetch-status.json',
    'shramik-gp-progress-data.js','gp-emuster-data.js','shramik-niyojan-data.js','shramik-district-reports.js',
    'shramik-state-refresh-status.js','shramik-refresh-status.js','shramik-approved-live.js']),
 ('r42_emuster_wagelist',[['scripts_local/update_r42_emuster_wagelist.py']],['data/r42-emuster-wagelist.json']),
 ('muster_emb',[['scripts_local/update_muster_emb_monitoring.py','--update-only']],['muster-emb-data.js']),
 ('pending_mr_fto',[['scripts_local/update_pending_mr_fto.py']],['data/pending-mr-fto.json','data/pending-mr-fto-details.json.gz']),
 ('emb_pending',[['scripts_local/update_emb_pending.py']],['data/emb-pending-latest.json']),
 ('yuktdhara_state',[['scripts_local/update_yuktdhara_state.py']],['data/yuktdhara-state-latest.json']),
 ('yuktdhara_bhuvan',[['scripts_local/update_yuktdhara_monitoring.py','--bhuvan-only']],['yuktdhara-data.js']),
 ('yuktdhara',[['scripts_local/update_yuktdhara_monitoring.py','--official-only']],['yuktdhara-official-data.js']),
 ('yuktdhara_received',[['scripts_local/update_yuktdhara_received.py']],['yuktdhara-received-data.js']),
 ('pending_wage_payment',[['scripts_local/update_pending_wage_payment.py']],['data/pending-wage-payment-latest.json']),
 ('timely_payment',[['scripts_local/update_timely_payment.py']],['data/timely-payment-latest.json']),
 ('delayed_compensation',[['scripts_local/update_delayed_compensation.py']],['data/delayed-compensation-latest.json']),
 ('block_statistics',[['scripts_local/update_satna_block_statistics.py']],['vbg-block-stats.js']),
 ('statistics_ekyc_material',[['scripts_local/update_statistics_ekyc_material.py']],['data/statistics-ekyc-material-latest.json']),
 ('mis_612',[['scripts_local/update_mis_612_work_details.py']],['data/Ongoing_Works_dynamic_work_details_latest.csv','data/mis-6.12-status.json','ongoing-details.js','ongoing-details.json.gz','r612-yd-convergence.js']),
 ('yuktdhara_secure_finance',[['scripts_local/build_yuktdhara_secure_finance.py']],['yuktdhara-secure-finance-data.js']),
 ('pmay_janpad_summary',[['scripts_local/update_pmay_janpad_summary.py']],['pmay-janpad-summary-data.js']),
 ('yuktdhara_today_sources',[['scripts_local/refresh_yuktdhara_today_sources.py','--url',GP_URL]],['shramik-gp-progress-data.js','gp-emuster-data.js']),
 ('yuktdhara_mr_labour_history', [['scripts_local/update_yuktdhara_mr_labour_history.py']], ['data/yuktdhara-mr-labour-history.json']),
 ('pmayg_physical',[['scripts_local/update_pmayg_physical.py']],['data/pmayg-physical-latest.json']),
 ('pmayg',[['scripts_local/update_pmayg.py']],['data/pmayg-latest.json']),
 ('above75',[['scripts_local/update_above75.py']],['data/above75-latest.json']),
 ('planner',[['scripts/fetch_planner_portal_summary.py']],['planner-portal-data.js']),
 ('secure_core',[
  ['scripts_local/update_r37_secure_register.py'],
  ['scripts_local/update_secure_ts.py'],
  ['scripts_local/update_secure_yd_as.py']
 ],['data/r37-secure-register.json','secure-ts-data.js','secure-ts-yuktadhara-data.js',
    'data/secure-ts-yuktadhara-fy2026-27.json','data/secure-as-yuktdhara.json']),
 ('secure_asts_pending',[['scripts_local/update_secure_astspending.py']],['data/secure-asts-pending.json']),
 ('r617_secure_bhuvan',[['scripts_local/update_r617_secure_bhuvan.py']],['data/r617-secure-bhuvan.json']),
 # R6.12 is already refreshed once in the mis_612 group above. Reuse that
 # verified snapshot here instead of downloading the same large report again.
 ('as_geotag_before',[['scripts_local/update_as_geotag_before.py'],['scripts_local/apply_secure_ts_counts.py']],['data/as-geotag-before-latest.json','data/yuktdhara-sanction-dates.json','data/Ongoing_Works_dynamic_work_details_latest.csv','as-geotag-before-data.js']),
 ('ek_bagiya_payment',[['scripts_local/update_ek_bagiya_payment.py']],['data/ek-bagiya-payment-latest.json']),
 ('rejected_wage',[['scripts/update_rejected_wage.py']],['data/rejected-wage-latest.json']),
 ('material_rejected',[['scripts_local/build_material_rejected.py']],['data/material-rejected-latest.json'])
]
# SIPRI reports are normal daily groups.  Keeping them here prevents the
# installer from downloading them a second time after the all-report pass.
GROUPS.extend([
 ('anushravan_sipri',[['scripts_local/update_anushravan_sipri.py']],['anushravan-sipri-data.js']),
 ('sugam_samparkta',[['scripts_local/update_sugam_samparkta.py']],['sugam-samparkta-data.js']),
])
# These obsolete menu reports were explicitly retired.  Do not spend daily
# portal time refreshing hidden/removed R-3.4 or R-3.7 feeds.
GROUPS=[item for item in GROUPS if item[0] not in {'yuktdhara_state'}]
OUTPUTS=list(dict.fromkeys(f for _,_,files in GROUPS for f in files))+['all-tabs-auto-status.json']
def data(path):
 s=path.read_text(encoding='utf-8-sig').strip()
 if path.suffix!='.js':return json.loads(s)
 # Generated data files may intentionally append helper JavaScript after the
 # first assignment. Validate the assigned JSON object without treating that
 # safe trailer as part of the JSON document.
 payload=s.split('=',1)[1].lstrip()
 value,_=json.JSONDecoder().raw_decode(payload)
 return value
def validate(group,root):
 if group=='verified_gp_mapping':
  with (root/'gp-sector-engineer-master-01-11-2026.csv').open(encoding='utf-8-sig',newline='') as source:
   master=list(csv.DictReader(source))
  cluster_teams={(norm(r['Janpad']),norm(r['Sector'])) for r in master}
  if len(master)!=695 or len({r['GP_LGD_Code'] for r in master})!=695 or len(cluster_teams)!=59 or any(not r['Sector'] or not r['Sub_Engineer'] for r in master):
   raise ValueError('Verified cluster/Sub Engineer master requires 695 unique GPs and 59 Janpad-clusters')
  mapping=data(root/'jgsa-engineer-cluster-map.js')
  if len(mapping.get('rows',[]))!=695:
   raise ValueError('Browser cluster/Sub Engineer map is incomplete')
 if group=='material_rejected':
  d=data(root/'data/material-rejected-latest.json');rows=d.get('rows',[])
  if not d.get('verified') or d.get('officialDate')!=datetime.now(IST).date().isoformat() or len(rows)!=32:
   raise ValueError('Current verified Material Rejected/Reprocessed 32-row snapshot required')
  if not any(int(r.get('rejectedCount') or 0) or float(r.get('rejectedAmount') or 0) for r in rows):
   raise ValueError('All-zero Material Rejected snapshot rejected')
 if group=='yuktdhara':
  d=data(root/'yuktdhara-official-data.js');rows=d.get('rows',[]);gps=d.get('gpRows',[])
  today=datetime.now(IST).strftime('%d/%m/%Y')
  if d.get('officialDate')!=today or len(rows)!=8 or len(gps)!=695:
   raise ValueError('Current R33.1 requires 8 Janpads and all 695 GP rows')
  for field in ('worksReceived','worksCreated','ongoing'):
   if sum(int(r.get(field) or 0) for r in rows)!=sum(int(r.get(field) or 0) for r in gps):
    raise ValueError('R33.1 GP '+field+' total does not reconcile to Janpad total')
 if group=='anushravan_sipri':
  d=data(root/'anushravan-sipri-data.js')
  if not d.get('verified') or d.get('officialDate')!=datetime.now(IST).strftime('%d-%m-%Y'):raise ValueError('Current official SIPRI Anushravan snapshot required')
  rows=d.get('janpadRows',[]);details=d.get('detailRows',[])
  satna=sum(int(r.get('raised') or 0) for r in rows if r.get('district')=='SATNA')
  satna_details=sum(1 for r in details if r.get('district')=='SATNA')
  if len(rows)!=8 or satna<=0 or satna_details!=satna or not d.get('engineerRows') or not d.get('categoryRows') or not d.get('engineerCategoryRows'):
   raise ValueError('Anushravan zero/partial data rejected: current Satna Janpad/Sub Engineer/category detail required')
 elif group=='sugam_samparkta':
  d=data(root/'sugam-samparkta-data.js')
  if not d.get('verified') or d.get('officialDate')!=datetime.now(IST).strftime('%d-%m-%Y'):raise ValueError('Current official Sugam Samparkta snapshot required')
  if len(d.get('janpadRows',[]))!=8 or not d.get('engineerRows') or not d.get('detailRows'):raise ValueError('Sugam Janpad/Sub Engineer detail incomplete')
 if group=='jgsa3_official':
  d=data(root/'jgsa3-live-data.js')
  if not d.get('verified') or d.get('officialDate')!=datetime.now(IST).strftime('%d-%m-%Y') or len(d.get('block',{}).get('rows',[]))!=8 or len(d.get('gp',{}).get('rows',[]))!=695:raise ValueError('Current official JGSA 3.0 ranking requires 8 blocks and all 695 GPs')
 elif group=='jgsa3_work_monitor':
  d=data(root/'jgsa3-work-monitor-data.js');rows=d.get('rows',[])
  lists={r.get('list') for r in rows}
  if not d.get('verified') or d.get('campaign')!='JGSA 3.0' or d.get('officialDate')!=datetime.now(IST).strftime('%d-%m-%Y') or lists!={'PRE_ABHIYAN','CURRENT_JGSA3'} or any(r.get('officialSource')!='JGSA3_WORK_MONITOR' for r in rows):raise ValueError('Current official JGSA 3.0 Pre-Abhiyan and New Work groups required')
 if group in {'r37_secure_register','secure_core'}:
  d=data(root/'data/r37-secure-register.json'); gps=d['gps']
  current=datetime.fromisoformat(d.get('updatedAt','')).astimezone(IST).date()==datetime.now(IST).date()
  if len(gps)!=695 or len({r['code'] for r in gps})!=695 or not current or any('works' not in r or r['works']<r['ts'] or r['ts']<r['as'] for r in gps):raise ValueError('Current R-3 SECURE GP register incomplete or unreconciled')
  if group=='secure_core':
   ts=data(root/'data/secure-ts-yuktadhara-fy2026-27.json')
   secure_as=data(root/'data/secure-as-yuktdhara.json')
   today=datetime.now(IST).date()
   ts_date=datetime.fromisoformat(ts.get('snapshotAt','')).astimezone(IST).date()
   as_date=datetime.fromisoformat(secure_as.get('snapshotAt','')).astimezone(IST).date()
   register_date=datetime.fromisoformat(d.get('updatedAt','')).astimezone(IST).date()
   if {register_date,ts_date,as_date}!={today}:
    raise ValueError('SECURE Register, TS Detail and AS Detail must be one same-day atomic snapshot')
   runpy.run_path(str(root/'scripts_local/update_secure_ts.py'))['validate'](data(root/'secure-ts-data.js'))
   runpy.run_path(str(root/'scripts_local/update_secure_yd_as.py'))['validate'](secure_as)
 elif group=='secure_asts_pending':
  runpy.run_path(str(root/'scripts_local/update_secure_astspending.py'))['validate'](data(root/'data/secure-asts-pending.json'))
 elif group=='secure_yd_as':
  runpy.run_path(str(root/'scripts_local/update_secure_yd_as.py'))['validate'](data(root/'data/secure-as-yuktdhara.json'))
 elif group=='secure_ts':
  runpy.run_path(str(root/'scripts_local/update_secure_ts.py'))['validate'](data(root/'secure-ts-data.js'))
 elif group=='r617_secure_bhuvan':
  d=data(root/'data/r617-secure-bhuvan.json');rows=d.get('blocks',[]);total=d.get('totals',{})
  janpads={'AMARPATAN','MAIHAR','MAJHGAWAN','NAGOD','RAMNAGAR','RAMPUR BAGHELAN','SATNA','UNCHAHARA'}
  fields=('sentSecure','consumedSecure','sentBhuvan','receivedBhuvan')
  if d.get('officialDate')!=datetime.now(IST).strftime('%d/%m/%Y'):raise ValueError('Current R6.17 official date required')
  if len(rows)!=8 or {r.get('janpad') for r in rows}!=janpads or any(int(total.get(k,-1))!=sum(int(r.get(k,-1)) for r in rows) for k in fields):raise ValueError('R6.17 Janpad totals incomplete or unreconciled')
  if not d.get('gps') or not all(r.get('gpDetailReconciled') is True for r in rows):raise ValueError('R6.17 GP drill-down is incomplete')
 elif group=='as_geotag_before':
  today=datetime.now(IST).date()
  report=data(root/'as-geotag-before-data.js')
  source=data(root/'data/as-geotag-before-latest.json')
  secure=data(root/'data/secure-ts-yuktadhara-fy2026-27.json')
  secure_as=data(root/'data/secure-as-yuktdhara.json')
  bhuvan=data(root/'data/r617-secure-bhuvan.json')
  yuk=data(root/'yuktdhara-official-data.js')
  report_date=datetime.fromisoformat(report.get('fetchedAt','')).astimezone(IST).date()
  source_date=datetime.fromisoformat(source.get('fetchedAt','')).astimezone(IST).date()
  ts_date=datetime.fromisoformat(secure.get('snapshotAt','')).astimezone(IST).date()
  as_date=datetime.fromisoformat(secure_as.get('snapshotAt','')).astimezone(IST).date()
  bhuvan_date=datetime.strptime(bhuvan.get('officialDate',''),'%d/%m/%Y').date()
  yuk_date=datetime.strptime(yuk.get('officialDate','').replace('/','-'),'%d-%m-%Y').date()
  if {report_date,source_date,ts_date,as_date,bhuvan_date,yuk_date}!={today}:
   raise ValueError('AS/TS/GeoTag sources are not all current and same-date; mixed snapshot rejected')
  rows=report.get('rows',[]);summary=report.get('janpadSummary',[])
  if len(summary)!=8 or not rows or report.get('asAvailableCount')!=len(rows):
   raise ValueError('AS/Before report requires all 8 Janpads and reconciled AS detail')
  if report.get('beforePhotoAvailable',0)+report.get('beforePhotoNotAvailable',0)+report.get('beforePhotoUnknown',0)!=len(rows):
   raise ValueError('Before GeoTag status totals do not reconcile')
 elif group=='shramik_s58_ongoing':
  from update_shramik_s58 import validate as validate_s58
  validate_s58(data(root/'shramik-s58-ongoing.js'),root)
 elif group=='shramik_complete':
  validate_shramik(root)
 elif group=='shramik_59':
  d=data(root/'shramik-niyojan-data.js')
  if len(d.get('engineerRows',[]))!=59 or len(d.get('gpMandaysRows',[]))!=695:raise ValueError('Expected verified 59 engineers and 695 GPs')
  if sum(r['target'] for r in d['engineerRows'])!=sum(r['target'] for r in d['rows']):raise ValueError('Sub-Engineer target does not reconcile to Janpad target')
 elif group=='shramik_52':
  d=data(root/'shramik-district-reports.js')
  if len(d.get('districts',{}))!=52:raise ValueError('Expected all 52 districts')
 elif group=='pending_mr_fto':
  d=data(root/'data/pending-mr-fto.json')
  runpy.run_path(str(root/'scripts_local/update_pending_mr_fto.py'))['validate'](d)
  if any(datetime.fromisoformat(r['fetchedAt']).astimezone(IST).date()!=datetime.now(IST).date() for r in d['reports'].values()):raise ValueError('Current pending MR/FTO snapshot required')
 elif group=='emb_pending':
  d=data(root/'data/emb-pending-latest.json')
  runpy.run_path(str(root/'scripts_local/update_emb_pending.py'))['validate'](d)
  if d.get('failedGP',0):raise ValueError(f"Incomplete e-MB coverage: {d['failedGP']} unread GPs; not a fully verified report")
  if datetime.fromisoformat(d['fetchedAt']).astimezone(IST).date()!=datetime.now(IST).date():raise ValueError('Current pending e-MB detail required')
 elif group=='r42_emuster_wagelist':
  d=data(root/'data/r42-emuster-wagelist.json')
  runpy.run_path(str(root/'scripts_local/update_r42_emuster_wagelist.py'))['validate'](d)
 elif group=='muster_emb':
  d=data(root/'muster-emb-data.js')
  if len(d.get('rows',[]))!=8 or len(d.get('gpRows',[]))!=695:raise ValueError('Expected 8 Janpads and 695 GPs')
 elif group=='planner':
  d=data(root/'planner-portal-data.js')
  if len(d.get('blocks',[]))!=8 or len(d.get('panchayats',[]))!=695 or len(d.get('validation',[]))!=8 or not all(r['ok'] for r in d['validation']):raise ValueError('Planner GP totals incomplete or do not reconcile')
 elif group=='rejected_wage':
  d=data(root/'data/rejected-wage-latest.json');rows=d.get('rows',[])
  janpads={'AMARPATAN','MAIHAR','MAJHGAWAN','NAGOD','RAMNAGAR','RAMPUR BAGHELAN','SATNA','UNCHAHARA'}
  expected={(fy,j) for fy in ('2024-25','2025-26','2026-27') for j in janpads}
  actual={(r.get('fy'),norm(r.get('janpad'))) for r in rows}
  if len(rows)!=24 or actual!=expected:raise ValueError('Expected 24 unique rejected wage Janpad/FY records: 8 Janpads for each of 3 years')
  if d.get('date')!=datetime.now(IST).date().isoformat() or not d.get('combined'):raise ValueError('Current combined rejected wage snapshot required')
 elif group=='ek_bagiya_payment':
  d=data(root/'data/ek-bagiya-payment-latest.json')
  if d.get('logicVersion')!='sabhi-reports-logic-v1' or len(d.get('rows',[]))!=8 or d.get('retrievedDate')!=datetime.now(IST).strftime('%d/%m/%Y') or not d.get('sourceDates') or not d.get('works'):raise ValueError('Current complete payment source required')
 elif group=='yuktdhara_mr_labour_history':
  d=data(root/'data/yuktdhara-mr-labour-history.json')
  today=datetime.now(IST).date()
  snapshots=d.get('snapshots',[])
  s=snapshots[-1] if snapshots else {}
  if s.get('snapshotDate')!=today.isoformat() or len(s.get('rows',[]))!=8:raise ValueError('Current R33.1/MR work-code history snapshot required')
  if datetime.fromisoformat(s.get('mis612UpdatedAt','')).astimezone(IST).date()!=today:raise ValueError('Current-day MIS 6.12 source required')
  expected=today.strftime('%d-%m-%Y')
  source_dates={'R33.1':s.get('yuktdharaDataDate'),'e-Muster':s.get('emusterDataDate'),'workers':s.get('workersDataDate')}
  stale=[f'{name}={value}' for name,value in source_dates.items() if str(value).replace('/','-')!=expected]
  if stale:raise ValueError(f'Current source date {expected} required; '+', '.join(stale))
  codes=[w.get('code') for r in s['rows'] for w in r.get('matchedWorks',[]) if w.get('code')]
  if len(codes)!=len(set(codes)) or len(codes)!=int(s.get('totalOngoingWorksWithIssuedMR',-1)):raise ValueError('Matched MR work-code list does not reconcile')
  for r in s['rows']:
   if r.get('mrIssuedWithoutConvergence') is None or r.get('mrIssuedWithConvergence') is None or r.get('totalNewWorksCreated') is None:raise ValueError('R6.12 Is Secure categories and R33.1 new-work total are required')
   if int(r['mrIssuedWithoutConvergence'])+int(r['mrIssuedWithConvergence'])!=int(r['ongoingWorksWithIssuedMR']):raise ValueError('R6.12 Is Secure MR categories do not reconcile')
  if sum(int(r['totalNewWorksCreated']) for r in s['rows'])!=int(s.get('totalNewWorksCreated',-1)):raise ValueError('R33.1 total new works do not reconcile')
 elif group=='yuktdhara_today_sources':
  today=datetime.now(IST).strftime('%d-%m-%Y');gp=data(root/'shramik-gp-progress-data.js');em=data(root/'gp-emuster-data.js')
  if gp.get('date')!=today or em.get('date')!=today:raise ValueError('Today portal GP e-Muster/workers source required')
  if not gp.get('gpProgressVerified') or not em.get('gpProgressVerified') or len(gp.get('rows',[]))!=695 or len(em.get('rows',[]))!=695:raise ValueError('All 695 verified GP source rows required')
  works=em.get('works',[])
  if not works or len({str(w.get('code')) for w in works if w.get('code')})!=len(works):raise ValueError('Current unique e-Muster work-code list required')
 elif group=='pmayg_physical':
  runpy.run_path(str(root/'scripts_local/update_pmayg_physical.py'))['validate'](data(root/'data/pmayg-physical-latest.json'))
 elif group=='pmayg':
  d=data(root/'data/pmayg-latest.json');rows=d.get('rows',[])
  if not d.get('allYears') or not rows or not d.get('nregaRows') or not d.get('vbgRows'):raise ValueError('Both PMAY sources and all work-start years required')
  if len({r['code'] for r in rows})!=len(rows):raise ValueError('Duplicate PMAY work codes')
  for r in rows:
   if r['status'] not in ('Ongoing','Approved') or not r.get('cluster'):raise ValueError('Invalid PMAY status/mapping')
   if abs(r['mandays']-r['nregaMandays']-r['vbgMandays'])>0.000001 or abs(r['balanceMandays']-max(90-r['mandays'],0))>0.000001:raise ValueError('PMAY mandays arithmetic failed')
 elif group=='above75':
  d=data(root/'data/above75-latest.json');rr=d.get('rows',[])
  if d.get('schemaVersion')!=3 or d.get('basis')!='r613-paid-validated' or not rr or d.get('detailedCount')!=len(rr):raise ValueError('Above75 R6.13 snapshot incomplete')
  if datetime.fromisoformat(d['fetchedAt']).astimezone(IST).date()!=datetime.now(IST).date():raise ValueError('Current Above75 snapshot required')
  if len({r['code'] for r in rr})!=len(rr):raise ValueError('Duplicate Above75 work codes')
  import math
  key=lambda value: norm(value).replace(' ','').replace('SATNA','SOHAWAL')
  expected={'AMARPATAN','MAIHAR','MAJHGAWAN','NAGOD','RAMNAGAR','RAMPURBAGHELAN','SOHAWAL','UNCHAHARA'}
  official=d.get('officialSummary',[]);checks=d.get('validation',[])
  if len(official)!=8 or {key(r['janpad']) for r in official}!=expected or len(checks)!=8 or {key(r['janpad']) for r in checks}!=expected or not all(r.get('ok') is True for r in checks):raise ValueError('Above75 requires all 8 verified R6.13 Janpads')
  for r in rr:
   amounts=[r[k] for k in ('sanction','paidWages','paidMaterial','nregaBooked','overallBooked')]
   if any(not math.isfinite(v) or v<0 for v in amounts) or r['status'] not in ('Ongoing','Suspended','Physically Completed') or key(r['janpad']) not in expected:raise ValueError('Invalid Above75 detail')
   if abs(r['overallBooked']-r['paidWages']-r['paidMaterial'])>0.000001 or abs(r['nregaBooked']-r['overallBooked'])>0.000001:raise ValueError('Above75 paid arithmetic failed')
  for o in official:
   members=[r for r in rr if key(r['janpad'])==key(o['janpad']) and r['sanction']>0]
   band=sum(r['overallBooked']*100>r['sanction']*75 and r['overallBooked']*100<r['sanction']*99 for r in members)
   above=sum(r['overallBooked']>r['sanction'] for r in members)
   c=next(r for r in checks if key(r['janpad'])==key(o['janpad']))
   if (band,above)!=(o['band75to100'],o['above100']) or (band,above)!=(c['band'],c['above100']):raise ValueError('Above75 R6.13 reconciliation failed: '+o['janpad'])
  if d['nregaCount']!=sum(r['incomplete'] for r in official) or d['bandCount']!=sum(r['band75to100'] for r in official) or d['above75Count']!=sum(r['overallBooked']*100>r['sanction']*75 for r in rr if r['sanction']>0):raise ValueError('Above75 summary totals failed')
 elif group=='mis_612':
  if not data(root/'ongoing-details.js'):raise ValueError('MIS work details empty')
  with gzip.open(root/'ongoing-details.json.gz','rt',encoding='utf-8') as f: work_rows=json.load(f)
  if not isinstance(work_rows,list) or len(work_rows)<1000:raise ValueError('Compressed MIS work details incomplete')
  from update_mis_612_work_details import ongoing_yd_secure_flags
  report=data(root/'r612-yd-convergence.js')
  meta=data(root/'data/mis-6.12-status.json')
  with (root/'data/Ongoing_Works_dynamic_work_details_latest.csv').open(encoding='utf-8-sig',newline='') as f:
   expected_flags,expected_convergence=ongoing_yd_secure_flags(csv.DictReader(f))
  if not expected_flags or report.get('flags')!=expected_flags or report.get('convergenceFlags')!=expected_convergence or report.get('updatedAt')!=meta.get('updatedAt'):raise ValueError('R6.12 convergence feed does not match validated MIS data')
 elif group=='yuktdhara_state':
  d=data(root/'data/yuktdhara-state-latest.json');rr=d.get('rows',[])
  if len(rr)!=52 or len({r['district'] for r in rr})!=52:raise ValueError('52 unique Yuktdhara districts required')
  if any(sum(r[k] for r in rr)!=v for k,v in d['totals'].items()):raise ValueError('Yuktdhara state totals mismatch')
  if datetime.fromisoformat(d['fetchedAt']).astimezone(IST).date()!=datetime.now(IST).date():raise ValueError('Today verified state snapshot required')
 elif group=='yuktdhara_bhuvan':
  d=data(root/'yuktdhara-data.js');master=d.get('lists',{}).get('master',[])
  if len(master)!=695 or len({(r['janpad'],r['gp']) for r in master})!=695 or len({r['janpad'] for r in master})!=8:
   raise ValueError('Expected 8 Janpads and 695 unique Bhuvan GPs')
 elif group=='yuktdhara':
  official=data(root/'yuktdhara-official-data.js');rows=official.get('rows',[])
  today=datetime.now(IST).strftime('%d-%m-%Y')
  if len(rows)!=8 or official.get('officialDate','').replace('/','-')!=today:raise ValueError('Current official R33.1 eight-Janpad summary required')
  fields=('gp','gpReceived','worksReceived','worksCreated','yetToStart','ongoing','completed')
  if any(not isinstance(r.get(k),int) for r in rows for k in fields):raise ValueError('R33.1 official Janpad counts incomplete')
 elif group=='yuktdhara_received':
  received=data(root/'yuktdhara-received-data.js')
  today=datetime.now(IST).strftime('%d-%m-%Y')
  if not received.get('success') or received.get('officialDate','').replace('/','-')!=today or not received.get('rows'):raise ValueError('Current verified Yuktdhara GP/engineer detail required: '+str(received.get('message','stale or empty detail')))
 elif group=='pending_wage_payment':
  d=data(root/'data/pending-wage-payment-latest.json')
  runpy.run_path(str(root/'scripts_local/update_pending_wage_payment.py'))['validate'](d)
  if datetime.fromisoformat(d['fetchedAt']).astimezone(IST).date()!=datetime.now(IST).date():raise ValueError('Today verified pending wage payment required')
 elif group=='timely_payment':
  d=data(root/'data/timely-payment-latest.json')
  runpy.run_path(str(root/'scripts_local/update_timely_payment.py'))['validate'](d)
  if datetime.fromisoformat(d['fetchedAt']).astimezone(IST).date()!=datetime.now(IST).date():raise ValueError('Today official timely payment snapshot required')
 elif group=='delayed_compensation':
  d=data(root/'data/delayed-compensation-latest.json')
  runpy.run_path(str(root/'scripts_local/update_delayed_compensation.py'))['validate'](d)
  if datetime.fromisoformat(d['fetchedAt']).astimezone(IST).date()!=datetime.now(IST).date():raise ValueError('Today official delayed compensation snapshot required')
 elif group=='block_statistics':
  if len(data(root/'vbg-block-stats.js').get('rows',[]))!=8:raise ValueError('Block statistics incomplete')
def norm(value):return ' '.join(str(value or '').split()).upper()
def validate_shramik(root):
 today=datetime.now(IST).strftime('%d-%m-%Y')
 gp=data(root/'shramik-gp-progress-data.js');sn=data(root/'shramik-niyojan-data.js');state=data(root/'shramik-district-reports.js');approved=data(root/'shramik-approved-live.js');auto=data(root/'auto-data.js')
 if gp.get('date')!=today or not gp.get('gpProgressVerified'):raise ValueError('Current verified GP progress snapshot required')
 if sn.get('officialDate','').replace('/','-')!=today or state.get('snapshotDate')!=today or approved.get('officialDate')!=today:raise ValueError('All Shramik views must use today\'s snapshot')
 if set(approved.get('janpads',{}))!={'AMARPATAN','MAIHAR','MAJHGAWAN','NAGOD','RAMNAGAR','RAMPUR BAGHELAN','SOHAWAL','UNCHAHARA'}:raise ValueError('Approved Shramik Ongoing Works must contain all 8 Janpads')
 validate('shramik_59',root);validate('shramik_52',root)
 status=data(root/'shramik-state-refresh-status.js')
 if not all(status.get(k) for k in ('success','persondaysSuccess','labourSuccess','gpSuccess')):raise ValueError('52-district full refresh incomplete')
 rows=gp.get('rows',[]);keys={(norm(r['janpad']),norm(r['panchayat'])) for r in rows}
 monthly={(norm(r['janpad']),norm(r['panchayat'])) for r in sn['gpMandaysRows']}
 if len(rows)!=695 or len(keys)!=695 or keys!=monthly:raise ValueError('695 unique GP details must match monthly GP master')
 # Use the actual official parent rows read in the GP browser session.
 # The category reader runs earlier in a separate session; its ALL values
 # must not be combined with another parent/GP snapshot.
 parents={norm(r['janpad']):r for r in gp.get('blocks',[])}
 expected={'AMARPATAN':75,'MAIHAR':115,'MAJHGAWAN':96,'NAGOD':94,'RAMNAGAR':55,'RAMPUR BAGHELAN':97,'SATNA':93,'UNCHAHARA':70}
 if len(gp.get('blocks',[]))!=8 or set(parents)!=set(expected):raise ValueError('All 8 unique official GP parent rows required')
 for j,p in parents.items():
  rr=[r for r in rows if norm(r['janpad'])==j]
  actual=(len(rr),sum(r['gpsProgress'] for r in rr),sum(r['labour'] for r in rr),sum(r['worksMR'] for r in rr))
  if p['gps']!=expected[j] or actual!=(p['gps'],p['progressGP'],p['labour'],p['works']):raise ValueError('GP details do not match their official parent: '+j)
  if not {'noEkyc','mrs'}<=p.keys():raise ValueError('Official ALL parent columns incomplete: '+j)
 path=root/'data/official-summary.csv'
 with path.open(encoding='utf-8-sig',newline='') as f:
  reader=csv.DictReader(f);fields=reader.fieldnames;summary=list(reader)
 if len(summary)!=8 or {norm(r['janpad']) for r in summary}!=set(expected):raise ValueError('Official category summary incomplete')
 for r in summary:
  p=parents[norm(r['janpad'])]
  for k,v in {'totalGP':p['gps'],'musterGP':p['progressGP'],'dysfunctionalGP':p['gps']-p['progressGP'],'labourAll':p['labour'],'mrAll':p['works'],'noEkyc':p['noEkyc'],'mrs':p['mrs']}.items():r[k]=v
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(summary)
 subprocess.run([sys.executable,'scripts/merge_official_summary.py'],cwd=root,check=True)
 auto=data(root/'auto-data.js')
 auto.setdefault('meta',{})['dailyParentFetchedAt']=gp['fetchedAt']
 auto['meta']['dailyParentSource']=gp['source']
 official={norm(r['janpad']):r for r in auto['official']}
 if len(official)!=8:raise ValueError('8 official Janpads required')
 for j,o in official.items():
  members=[r for r in rows if norm(r['janpad'])==j]
  totals={'totalGP':len(members),'musterGP':sum(r['gpsProgress'] for r in members),'labourAll':sum(r['labour'] for r in members),'mrAll':sum(r['worksMR'] for r in members)}
  differences={k:{'official':o.get(k),'GP_total':v} for k,v in totals.items() if float(o.get(k,-1))!=v}
  if differences:raise ValueError('Live GP/Janpad total mismatch: '+j+' '+json.dumps(differences,ensure_ascii=False))
  if any(r['gpsProgress'] not in (0,1) for r in members):raise ValueError('Invalid GP progress flag')
 validate_work_types(root,gp)
 # Replace old workbook daily metrics only after every feed validates.
 auto['rows']=rows
 auto.setdefault('meta',{}).setdefault('sourceDates',{})['RepDay']=today
 auto['meta']['gpProgressVerified']=True
 p=root/'auto-data.js';p.write_text('window.AUTO_REPORT = '+json.dumps(auto,ensure_ascii=False)+';\n',encoding='utf-8')
def validate_work_types(root,gp):
 d=data(root/'gp-emuster-data.js')
 if d.get('date')!=gp['date'] or not d.get('gpProgressVerified'):raise ValueError('Today verified GP work-type snapshot required')
 keys=lambda rr:{(norm(r['janpad']),norm(r['panchayat'])):r for r in rr}
 workrows=d.get('rows',[]);detail=keys(workrows);progress=keys(gp['rows'])
 if len(workrows)!=695 or len(detail)!=695 or set(detail)!=set(progress):raise ValueError('Work-type feed must contain the same 695 GPs')
 for k,r in detail.items():
  if any(r.get(f)!=progress[k].get(f) for f in ('labour','gpsProgress')):raise ValueError('Work-type GP snapshot differs: '+str(k))
  if r.get('summaryWorksMR',r.get('worksMR'))!=progress[k].get('worksMR'):raise ValueError('Work-type summary reference differs: '+str(k))
  issued=r.get('issuedWorks')
  if not isinstance(issued,dict) or any(not isinstance(v,int) or v<0 for v in issued.values()) or sum(issued.values())!=r['worksMR']:raise ValueError('MR-issued work categories incomplete: '+str(k))
 works=d.get('works',[]);expected=sum(r['worksMR'] for r in workrows)
 if d.get('totalWorks')!=expected or len(works)!=expected or len({w['code'] for w in works})!=expected:raise ValueError('MR-issued work list count/unique codes do not reconcile')

def restore(root,saved):
 for name,content in saved.items():
  p=root/name
  if content is None:
   if p.exists():p.unlink()
  else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
def run_logged(command,root,group,timeout):
 # Keep child errors even when the outer BAT log is unavailable. Stream
 # progress to the console while storing an exact per-report log on disk.
 log=root/'data/daily-run-logs'/f'{group}.log'
 log.parent.mkdir(parents=True,exist_ok=True)
 with log.open('ab') as output:
  output.write(('\nCOMMAND '+repr(command)+'\n').encode('utf-8'));output.flush()
  offset=output.tell()
  with log.open('rb') as reader:
   reader.seek(offset)
   decoder=codecs.getincrementaldecoder('utf-8')(errors='replace')
   args=[sys.executable,'-u']+command
   with subprocess.Popen(args,cwd=root,stdout=output,stderr=subprocess.STDOUT) as process:
    deadline=time.monotonic()+timeout
    while True:
     try:process.wait(timeout=min(0.25,max(0.001,deadline-time.monotonic())))
     except subprocess.TimeoutExpired:pass
     text=decoder.decode(reader.read())
     if text:print(text,end='',flush=True)
     if process.poll() is not None:
      text=decoder.decode(reader.read(),final=True)
      if text:print(text,end='',flush=True)
      if process.returncode:raise subprocess.CalledProcessError(process.returncode,args)
      return
     if time.monotonic()>=deadline:
      process.kill();process.wait()
      raise subprocess.TimeoutExpired(args,timeout)

def refresh_group(group,commands,files,root=ROOT,executor=None,validator=validate):
 saved={f:(root/f).read_bytes() if (root/f).exists() else None for f in files}
 gp_checkpoint=None
 try:
  for command in commands:
   if executor:executor(command,root)
   else:run_logged(command,root,group,timeout=7200 if command[0] in ('scripts_local/update_gp_emuster.py','scripts_local/refresh_yuktdhara_today_sources.py','scripts_local/update_secure_ts.py','scripts_local/update_pending_mr_fto.py','scripts_local/update_ek_bagiya_payment.py','scripts_local/update_emb_pending.py','scripts_local/update_as_geotag_before.py') else 1800 if command[0] in ('scripts_local/update_yuktdhara_received.py','scripts_local/update_mis_612_work_details.py','scripts_local/update_pmayg_physical.py','scripts_local/update_pmayg.py','scripts_local/update_above75.py') else 900)
   # The 695-GP crawl is the slowest daily source.  Once it completes and both
   # files validate for today, checkpoint it independently.  A later Shramik
   # sub-report failure must not roll it back and force the same crawl again.
   if group=='shramik_complete' and command[0]=='scripts_local/update_gp_emuster.py':
    gp=data(root/'shramik-gp-progress-data.js');em=data(root/'gp-emuster-data.js');today=datetime.now(IST).strftime('%d-%m-%Y')
    if gp.get('date')!=today or em.get('date')!=today or len(gp.get('rows',[]))!=695 or len(em.get('rows',[]))!=695 or not gp.get('gpProgressVerified') or not em.get('gpProgressVerified') or not em.get('works'):
     raise ValueError('695-GP crawl finished without a complete today-verified checkpoint')
    gp_checkpoint={name:(root/name).read_bytes() for name in ('shramik-gp-progress-data.js','gp-emuster-data.js')}
    print('CHECKPOINT SAVED: today 695-GP e-Muster/workers will not be downloaded again.',flush=True)
  runpy.run_path(str(root/'scripts_local/apply_sector_allocations.py'))['apply'](root,files)
  validator(group,root)
  result={'success':True,'files':files}
  if group=='shramik_complete':
   gp=data(root/'shramik-gp-progress-data.js')
   source_date=gp.get('sourceLastUpdated')
   result['r69GpSourceDate']=source_date
   result['r69GpRetrievedDate']=gp['date']
   result['r69GpCurrent']=source_date==gp['date']
   if not result['r69GpCurrent']:
    print(f"R6.9 GP source as of {source_date or 'unknown'}; retrieved {gp['date']}. Today's GP figures are unconfirmed.",flush=True)
  return result
 except Exception as e:
  restore(root,saved)
  if gp_checkpoint:
   for name,content in gp_checkpoint.items():(root/name).write_bytes(content)
   print('CHECKPOINT RESTORED: retained today 695-GP e-Muster/workers despite a later Shramik failure.',flush=True)
  print(group + ': validation/fetch failed: ' + str(e), flush=True)
  log=root/'data/daily-run-logs'/f'{group}.log'
  tail=log.read_bytes()[-6000:].decode('utf-8','replace') if log.exists() else ''
  return {'success':False,'message':str(e),'errorTail':tail,'files':files}
def main():
 states={}
 prior={}
 # PMAY-G pulls thousands of work/person-day rows and was taking nearly two
 # hours.  The normal office run keeps its last verified snapshot.  Run it
 # only on demand with: set SRDM_FULL_PMAY=1
 heavy_optional={'pmayg','pmayg_physical','pmay_janpad_summary'}
 full_pmay=os.environ.get('SRDM_FULL_PMAY','').strip()=='1'
 try:
  old=json.loads((ROOT/'all-tabs-auto-status.json').read_text(encoding='utf-8'))
  checked=datetime.fromisoformat(old.get('checkedAt','')).astimezone(IST).date()
  if checked==datetime.now(IST).date():prior=old.get('reports',{})
 except Exception:pass
 for i,(group,commands,files) in enumerate(GROUPS,1):
  print(f'[{i}/{len(GROUPS)}] Check {group}',flush=True)
  if group in heavy_optional and not full_pmay:
   states[group]={'success':True,'skipped':True,'optional':True,'message':'FAST DAILY: retained last verified PMAY-G snapshot; weekly/on-demand only','files':files}
   print(group+': FAST DAILY SKIP — last verified snapshot retained (set SRDM_FULL_PMAY=1 for full refresh)',flush=True)
   continue
  # A restarted updater must not repeat a report that already has a complete
  # current-day verified snapshot.  Validation is the gate: stale, partial or
  # failed sources still run normally and retain the previous verified files
  # if their retry fails.
  try:
   if not prior.get(group,{}).get('success'):raise ValueError('no successful current-day checkpoint')
   validate(group,ROOT)
   states[group]={'success':True,'skipped':True,'message':'Already verified for today; no repeat download','files':files}
   print(group+': SKIPPED — already verified for today',flush=True)
   continue
  except Exception as precheck:
   print(group+': refresh required — '+str(precheck),flush=True)
  print(f'[{i}/{len(GROUPS)}] Refresh {group}',flush=True)
  states[group]=refresh_group(group,commands,files)
  print(group+': '+('SUCCESS' if states[group]['success'] else 'FAILED — previous verified files restored'),flush=True)
 payload={'checkedAt':datetime.now(timezone.utc).isoformat(),'schedule':'08:00 Asia/Kolkata','reports':states,'success':all(r['success'] for r in states.values())}
 p=ROOT/'all-tabs-auto-status.json';t=p.with_suffix('.tmp');t.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(t,p)
 # Keep failed sources visible to the scheduler while allowing fresh sources to publish.
 return 0 if payload['success'] else 1
if __name__=='__main__':sys.exit(main())

