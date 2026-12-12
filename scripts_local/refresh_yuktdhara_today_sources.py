#!/usr/bin/env python3
"""Guarantee today's verified GP e-Muster and worker feeds before history."""
import argparse,json,subprocess,sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
TODAY=datetime.now(ZoneInfo('Asia/Kolkata')).strftime('%d-%m-%Y')

def read_js(path):
 text=path.read_text(encoding='utf-8-sig').strip()
 return json.loads(text.split('=',1)[1].strip().rstrip(';'))

def current():
 try:
  gp=read_js(ROOT/'shramik-gp-progress-data.js')
  em=read_js(ROOT/'gp-emuster-data.js')
 except (OSError,ValueError,KeyError,json.JSONDecodeError):return False
 if gp.get('date')!=TODAY or em.get('date')!=TODAY:return False
 if not gp.get('gpProgressVerified') or not em.get('gpProgressVerified'):return False
 if len(gp.get('rows',[]))!=695 or len(em.get('rows',[]))!=695:return False
 if not em.get('works') or len({str(w.get('code')) for w in em['works'] if w.get('code')})!=len(em['works']):return False
 return True

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--url',required=True);args=parser.parse_args()
 if current():
  print('TODAY VERIFIED: GP e-Muster and workers already refreshed for '+TODAY,flush=True);return
 print('REFRESH REQUIRED: official GP e-Muster/workers are not '+TODAY+'; fetching all 695 GPs now.',flush=True)
 subprocess.run([sys.executable,'-u',str(ROOT/'scripts_local/update_gp_emuster.py'),'--url',args.url],cwd=ROOT,check=True)
 if not current():raise RuntimeError('Official GP refresh finished but 695-GP e-Muster/workers data is not verified for '+TODAY)
 print('SUCCESS: 695-GP e-Muster/workers verified for '+TODAY,flush=True)

if __name__=='__main__':main()
