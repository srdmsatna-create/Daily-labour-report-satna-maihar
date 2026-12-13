#!/usr/bin/env python3
"""Build Material Rejected/Reprocessed rows from the verified R8.1.5 snapshot."""
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'data/rejected-wage-latest.json'
DEST=ROOT/'data/material-rejected-latest.json'

def main():
 data=json.loads(SOURCE.read_text(encoding='utf-8'))
 today=datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat()
 if data.get('date')!=today or not data.get('combined'):
  raise RuntimeError('Current verified Rejected Wage source unavailable; prior Material snapshot retained')
 sources=data.get('sources') or []
 if len(sources)!=4:raise RuntimeError('All four official rejected sources were not verified')
 rows=[]
 for source in sources:
  portal='VB-GRAM G' if source.get('scheme')=='VBGRAMG' else 'MGNREGA'
  fy=source.get('fy','')
  for r in source.get('rows') or []:
   rows.append({'portal':portal,'financialYear':fy,'district':r.get('district',''),'janpad':r.get('janpad',''),
    'rejectedCount':int(r.get('total') or 0),'rejectedAmount':float(r.get('totalAmount') or 0),
    'pendingCount':int(r.get('pending') or 0),'pendingAmount':float(r.get('pendingAmount') or 0),
    'reprocessedCount':int(r.get('success') or 0),'reprocessedAmount':float(r.get('successAmount') or 0),
    'bankPendingCount':int(r.get('bankPending') or 0),'bankPendingAmount':float(r.get('bankPendingAmount') or 0)})
 if len(rows)!=32 or len({(r['portal'],r['financialYear'],r['janpad']) for r in rows})!=32:
  raise RuntimeError('Material Rejected conversion incomplete; expected 32 official Janpad/FY rows')
 if not any(r['rejectedCount'] or r['rejectedAmount'] for r in rows):raise RuntimeError('All-zero Material Rejected response rejected')
 out={'verified':True,'officialDate':today,'fetchedAt':data.get('fetchedAt'),'sourceStatus':'verified','rows':rows}
 tmp=DEST.with_suffix('.tmp');tmp.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(DEST)
 print('SUCCESS: Material Rejected/Reprocessed',len(rows),'official Janpad/FY rows',flush=True)

if __name__=='__main__':main()
