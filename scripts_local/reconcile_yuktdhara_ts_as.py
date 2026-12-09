from pathlib import Path
import csv, json
from datetime import datetime, timezone

root=Path(__file__).resolve().parents[1]
data=root/'data'
ts=json.loads((data/'secure-ts-yuktadhara-fy2026-27.json').read_text(encoding='utf-8'))
ass=json.loads((data/'secure-as-yuktdhara.json').read_text(encoding='utf-8'))
start=ts.get('startDate') or ass.get('startDate') or '2026-10-01'

def code(v): return str(v or '').strip().upper()
ts_codes={code(r.get('workCode')):dict(r,source='SECURE TS') for r in ts.get('works',[]) if code(r.get('workCode'))}
as_codes={code(r.get('workCode')):dict(r,source='SECURE AS') for r in ass.get('works',[]) if code(r.get('workCode'))}
csv_path=data/'Ongoing_Works_dynamic_work_details_latest.csv'
with csv_path.open(encoding='utf-8-sig',newline='') as fh:
    for r in csv.DictReader(fh):
        wc=code(r.get('Work Code'))
        if '/YD/' not in wc: continue
        td=str(r.get('TS Sanction Date') or '').strip()
        ad=str(r.get('AS Sanction Date') or '').strip()
        common={'workCode':wc,'district':r.get('District Name',''),'block':r.get('Janpad / Block Name',''),'panchayat':r.get('Panchayat Name',''),'status':r.get('Work Status','')}
        if td>=start: ts_codes.setdefault(wc,{**common,'tsDate':td,'source':'R6.12'})
        if ad>=start: as_codes.setdefault(wc,{**common,'asDate':ad,'source':'R6.12'})

def blocks(rows):
    out={}
    for wc in rows:
        bc=wc[:7]; out[bc]=out.get(bc,0)+1
    return out

payload={'schemaVersion':1,'method':'work-code union: SECURE register + R6.12 official sanction dates','startDate':start,'generatedAt':datetime.now(timezone.utc).isoformat(),'tsWorks':sorted(ts_codes.values(),key=lambda x:x['workCode']),'asWorks':sorted(as_codes.values(),key=lambda x:x['workCode']),'tsByBlock':blocks(ts_codes),'asByBlock':blocks(as_codes)}
(data/'yuktdhara-ts-as-reconciled.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
print('Reconciled TS',len(ts_codes),'AS',len(as_codes),'Nagod TS',payload['tsByBlock'].get('1712003',0),'AS',payload['asByBlock'].get('1712003',0))
