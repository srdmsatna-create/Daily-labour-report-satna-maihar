from pathlib import Path
import csv, json
from datetime import datetime, timezone

root=Path(__file__).resolve().parents[1]
source=root/'data'/'Ongoing_Works_dynamic_work_details_latest.csv'
flags={}; convergence={}
with source.open(encoding='utf-8-sig',newline='') as fh:
    for row in csv.DictReader(fh):
        code=str(row.get('Work Code') or '').strip().upper()
        if '/YD/' not in code or str(row.get('Work Status') or '').strip().upper()!='ONGOING': continue
        secure=str(row.get('Is Secure') or '').strip().upper()
        conv=str(row.get('Convergence') or '').strip().upper()
        if secure in ('YES','NO'): flags[code]=secure
        if conv in ('YES','NO'): convergence[code]=conv
if not flags: raise SystemExit('No ongoing /YD/ R6.12 flags available')
payload={'updatedAt':datetime.now(timezone.utc).isoformat(),'flags':dict(sorted(flags.items())),'convergenceFlags':dict(sorted(convergence.items()))}
(root/'r612-yd-convergence.js').write_text('window.R612_YD_CONVERGENCE='+json.dumps(payload,separators=(',',':'))+';\n',encoding='utf-8')
print('R6.12 convergence rebuilt:',len(flags),'ongoing /YD/ codes')
