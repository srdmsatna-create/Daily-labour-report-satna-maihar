#!/usr/bin/env python3
"""Create browser mapping for official GP, cluster and Sub Engineer rankings."""
import csv,json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'gp-sector-engineer-master-01-11-2026.csv'
OUT=ROOT/'jgsa-engineer-cluster-map.js'

def main():
 rows=[]
 with SOURCE.open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):
   engineer=(r.get('Sub_Engineer') or '').strip().replace('अनिल पटेल अति 02','ब्रजेश सिंह')
   rows.append({'district':(r.get('District') or '').strip().upper(),'janpad':(r.get('Janpad') or '').strip().upper(),'cluster':(r.get('Sector') or '').strip(),'clusterCode':(r.get('Cluster_LGD_Code') or '').strip(),'panchayat':(r.get('Gram_Panchayat') or '').strip(),'gpName':(r.get('GP_20Sep_Name') or '').strip(),'gpCode':(r.get('GP_LGD_Code') or '').strip(),'engineer':engineer or 'Unmapped'})
 if len(rows)!=695 or len({r['gpCode'] for r in rows})!=695:raise RuntimeError('JGSA engineer map requires 695 unique GPs')
 tmp=OUT.with_suffix('.tmp');tmp.write_text('window.JGSA_ENGINEER_CLUSTER_MAP='+json.dumps({'verified':True,'rows':rows},ensure_ascii=False,separators=(',',':'))+';\n',encoding='utf-8');tmp.replace(OUT)
 print('SUCCESS: JGSA cluster/GP engineer map',len(rows),'GPs')
if __name__=='__main__':main()
