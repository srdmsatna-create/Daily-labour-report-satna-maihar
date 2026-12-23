import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import shutil

ROOT=Path(__file__).resolve().parents[1]
def load(name):
 spec=importlib.util.spec_from_file_location(name,ROOT/'scripts_local'/f'{name}.py')
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

class DailyTests(unittest.TestCase):
 def test_jgsa3_requires_all_five_official_parameters(self):
  j=load('update_jgsa3_official')
  headers=['Rank','Gram Panchayat','Score','Budget Utilisation','New Works','Recharge (MWC)','Recharge (SVS)','Pre-Abhiyan Works','Grade']
  j.validate_table('gp',{'headers':headers,'rows':[['1','GP','80','40','20','5','5','10','A']]})
  with self.assertRaises(RuntimeError):
   j.validate_table('gp',{'headers':[x for x in headers if x!='Recharge (SVS)'],'rows':[]})
 def test_work_pagination_uses_complete_detail_and_rejects_repeated_pages(self):
  m=load('update_gp_emuster');cell=lambda t:{'text':t,'links':[]}
  header=list(map(cell,['Panchayat','Work Code','Work Name','Work Category','Work Type']))
  allrows=[list(map(cell,['TEST',f'1712008013/IF/{100000+i}','PMAY house','Individuals','PMAY-G'])) for i in range(39)]
  class Page:
   def __init__(self):self.index=0;self.pages=[[[header]+allrows[i:i+8]] for i in range(0,39,8)]
   def locator(self,*args):return self
   def evaluate_all(self,*args):return [{'i':0,'text':'Next','href':'javascript:nextPage()','cls':'next','disabled':False}] if self.index<len(self.pages)-1 else []
   def nth(self,*args):return self
   def click(self):self.index+=1
   def wait_for_load_state(self,*args,**kwargs):pass
   def evaluate(self,*args):return self.pages[self.index]
  p=Page();works=m.paged_works(p,lambda url:p.pages[0],'source',39,'TEST')
  self.assertEqual(len(works),39);self.assertEqual(p.index,4)
  p=Page();self.assertEqual(len(m.paged_works(p,lambda url:p.pages[0],'source',36,'TEST')),39)
  p=Page();p.pages=p.pages[:1]
  self.assertEqual(len(m.paged_works(p,lambda url:p.pages[0],'source',39,'TEST')),8)
  p=Page();p.pages=[p.pages[0],p.pages[0]]
  with self.assertRaises(ValueError):m.paged_works(p,lambda url:p.pages[0],'source',39,'TEST')
 def test_work_detail_with_category_and_type_columns(self):
  m=load('update_gp_emuster');cell=lambda t:{'text':t,'links':[]}
  headers=['S No.','Panchayat','Work Code','Work Name','Work Category','Work Type','Agency Name']
  row=['1','AHIRGAON','1712006039/DP/22012034626235','वृक्षारोपण कार्य','Drought Proofing','Boundary Line Plantation of Forestry-Community','GP-RD Deptt']
  tables=[[list(map(cell,headers)),list(map(cell,row))]]
  works=m.works_from(tables,1,'AHIRGAON')
  self.assertEqual(len(works),1);self.assertEqual(works[0]['type'],row[5]);self.assertEqual(works[0]['code'],row[2])
  with self.assertRaises(ValueError):m.works_from(tables,2,'AHIRGAON')
 def test_shramik_uses_verified_official_parent_snapshot(self):
  m=load('update_all_tabs')
  counts={'AMARPATAN':75,'MAIHAR':115,'MAJHGAWAN':96,'NAGOD':94,'RAMNAGAR':55,'RAMPUR BAGHELAN':97,'SATNA':93,'UNCHAHARA':70}
  rows=[{'janpad':j,'panchayat':str(i),'gpsProgress':int(i>0),'labour':1,'worksMR':1} for j,n in counts.items() for i in range(n)]
  parents=[{'janpad':j,'gps':n,'progressGP':n-1,'labour':n,'works':n,'noEkyc':0,'mrs':n} for j,n in counts.items()]
  today=m.datetime.now(m.IST).strftime('%d-%m-%Y')
  gp={'date':today,'gpProgressVerified':True,'rows':rows,'blocks':parents,'fetchedAt':'verified GP session','source':m.GP_URL}
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'data').mkdir();(root/'scripts').mkdir()
   shutil.copy(ROOT/'scripts/merge_official_summary.py',root/'scripts/merge_official_summary.py')
   shutil.copy(ROOT/'data/official-summary.csv',root/'data/official-summary.csv')
   def write(name,value):
    p=root/name;p.write_text((('window.AUTO_REPORT=' if name=='auto-data.js' else 'window.DATA=')+json.dumps(value)+';' if p.suffix=='.js' else json.dumps(value)),encoding='utf-8')
   write('auto-data.js',{'official':[],'rows':[]})
   write('shramik-gp-progress-data.js',gp)
   workrows=[dict(r,issuedWorks={'Other Works':1}) for r in rows]
   write('gp-emuster-data.js',{'date':today,'gpProgressVerified':True,'rows':workrows,'totalWorks':695,'works':[{'code':str(i)} for i in range(695)]})
   last_janpad=list(counts)[-1]
   gp_mandays=[dict(row,engineer='Engineer '+str(int(row['panchayat']) % (9 if row['janpad']==last_janpad else 7))) for row in rows]
   engineer_keys=sorted({(row['janpad'],row['engineer']) for row in gp_mandays})
   self.assertEqual(len(engineer_keys),58)
   engineer_rows=[{'janpad':j,'engineer':e,'target':621552 if i==0 else 0} for i,(j,e) in enumerate(engineer_keys)]
   shramik={'officialDate':today,'engineerRows':engineer_rows,'gpMandaysRows':gp_mandays,'rows':[{'target':621552}]}
   write('shramik-niyojan-data.js',shramik)
   write('shramik-niyojan-data.js',dict(shramik,engineerRows=engineer_rows[:-1]+[engineer_rows[0]]))
   with self.assertRaisesRegex(ValueError,'must match the verified GP assignments'):
    m.validate('shramik_59',root)
   write('shramik-niyojan-data.js',shramik)
   write('shramik-district-reports.js',{'snapshotDate':today,'districts':{str(i):{} for i in range(52)}})
   write('shramik-approved-live.js',{'officialDate':today,'janpads':{j:{} for j in (set(counts)-{'SATNA'})|{'SOHAWAL'}}})
   write('shramik-state-refresh-status.js',{k:True for k in ('success','persondaysSuccess','labourSuccess','gpSuccess')})
   m.validate_shramik(root)
   official={r['janpad']:r for r in m.data(root/'auto-data.js')['official']}
   self.assertEqual((official['AMARPATAN']['totalGP'],official['AMARPATAN']['musterGP']),(75,74))
   before=(root/'auto-data.js').read_bytes()
   gp['blocks'][0]['progressGP']=67;write('shramik-gp-progress-data.js',gp)
   with self.assertRaises(ValueError):m.validate_shramik(root)
   self.assertEqual((root/'auto-data.js').read_bytes(),before)
   workrows[0]['issuedWorks']={}
   write('gp-emuster-data.js',{'date':today,'gpProgressVerified':True,'rows':workrows,'totalWorks':695,'works':[{'code':str(i)} for i in range(695)]})
   with self.assertRaises(ValueError):m.validate_work_types(root,gp)
 def test_official_parser_preserves_empty_columns_and_ignores_layout(self):
  m=load('local_auto_update')
  html='<table><tr><td><table><tr><td>1</td><td>AMARPATAN</td><td>75</td><td>74</td><td>280</td><td>184</td><td></td><td>190</td></tr></table></td></tr></table>'
  row=m.parse_all_report(html)['AMARPATAN']
  self.assertEqual((row['totalGP'],row['musterGP'],row['labourAll'],row['mrAll'],row['noEkyc'],row['mrs']),(75,74,280,184,0,190))
 def test_rejected_wage_requires_all_three_years_without_duplicates(self):
  m=load('update_all_tabs')
  janpads=['AMARPATAN','MAIHAR','MAJHGAWAN','NAGOD','RAMNAGAR','RAMPUR BAGHELAN','SATNA','UNCHAHARA']
  rows=[{'fy':fy,'janpad':j} for fy in ('2024-25','2025-26','2026-27') for j in janpads]
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'data').mkdir();path=root/'data/rejected-wage-latest.json'
   def write(rr):path.write_text(json.dumps({'date':m.datetime.now(m.IST).date().isoformat(),'combined':True,'rows':rr}))
   write(rows);m.validate('rejected_wage',root)
   write(rows[:8])
   with self.assertRaises(ValueError):m.validate('rejected_wage',root)
   write(rows[:-1]+[rows[0]])
   with self.assertRaises(ValueError):m.validate('rejected_wage',root)
 def test_jgsa_work_monitor_validates_json_with_javascript_trailer(self):
  m=load('update_all_tabs')
  janpads=('AMARPATAN','MAIHAR','MAJHGAWAN','NAGOD','RAMNAGAR','RAMPUR BAGHELAN','SATNA','UNCHAHARA')
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);path=root/'jgsa3-work-monitor-data.js'
   payload={'verified':True,'campaign':'JGSA 3.0','officialDate':m.datetime.now(m.IST).strftime('%d-%m-%Y'),
            'rows':[{'janpad':j,'list':kind,'officialSource':'JGSA3_WORK_MONITOR','workType':'water; recharge'}
                    for j in janpads for kind in ('PRE_ABHIYAN','CURRENT_JGSA3')]}
   def write():
    path.write_text('window.JGSA3_WORK_MONITOR='+json.dumps(payload)+';\nsetTimeout(function(){}, 0);',encoding='utf-8')
   write()
   m.validate('jgsa3_work_monitor',root)
   payload['rows']=[r for r in payload['rows'] if r['list']=='PRE_ABHIYAN']
   write()
   with self.assertRaises(ValueError):m.validate('jgsa3_work_monitor',root)
 def test_failed_second_step_restores_entire_group(self):
  m=load('update_all_tabs')
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'old.js').write_text('verified yesterday')
   def executor(command,root):
    if command[0]=='first':
     (root/'old.js').write_text('partial today');(root/'new.js').write_text('partial today')
    else:raise RuntimeError('official source unavailable')
   result=m.refresh_group('test',[['first'],['second']],['old.js','new.js'],root,executor,lambda *args:None)
   self.assertFalse(result['success']);self.assertEqual((root/'old.js').read_text(),'verified yesterday');self.assertFalse((root/'new.js').exists())
 def test_validator_failure_also_rolls_back(self):
  m=load('update_all_tabs')
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'report.js').write_text('good')
   def execute(command,root):(root/'report.js').write_text('bad totals')
   def validate(*args):raise ValueError('GP total mismatch')
   result=m.refresh_group('test',[['fetch']],['report.js'],root,execute,validate)
   self.assertFalse(result['success']);self.assertEqual((root/'report.js').read_text(),'good')
 def test_gp_progress_is_not_inferred_from_labour(self):
  m=load('update_gp_emuster')
  cell=lambda value:{'text':str(value),'links':[]}
  headers=['Panchayat','Maximum Expected Labour Engagement','Ongoing Works for which Muster issued','Works in Progress']
  # Active GP without today's labour must still count as active.
  tables=[[list(map(cell,headers)),list(map(cell,['GP A',0,0,1])),list(map(cell,['GP B',2,1,0]))]]
  expected={'janpad':'TEST','gps':2,'labour':2,'works':1,'progressGP':1}
  rows=m.gps_from(tables,expected)
  self.assertEqual([r['gpsProgress'] for r in rows],[1,0]);self.assertTrue(all(r['gpProgressVerified'] for r in rows))
  expected['progressGP']=2;rows=m.gps_from(tables,expected)
  self.assertTrue(all(r['gpsProgress'] is None for r in rows))
 def test_missing_progress_column_does_not_reuse_old_flag(self):
  m=load('update_gp_emuster');cell=lambda value:{'text':str(value),'links':[]}
  tables=[[list(map(cell,['Panchayat','Expected Labour Engagement','Ongoing Works for which Muster issued'])),list(map(cell,['GP A',2,1]))]]
  rows=m.gps_from(tables,{'janpad':'TEST','gps':1,'labour':2,'works':1,'progressGP':1})
  self.assertIsNone(rows[0]['gpsProgress']);self.assertFalse(rows[0]['gpProgressVerified'])

if __name__=='__main__':unittest.main()
