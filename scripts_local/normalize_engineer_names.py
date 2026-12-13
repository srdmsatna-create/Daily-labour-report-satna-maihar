#!/usr/bin/env python3
"""Apply user-verified engineer-name corrections to every published report."""
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
REPLACEMENTS={'अनिल पटेल अति 02':'ब्रजेश सिंह'}
EXTENSIONS={'.html','.js','.json','.csv'}

def main():
 changed=[]
 for path in ROOT.rglob('*'):
  if not path.is_file() or path.suffix.lower() not in EXTENSIONS or '.git' in path.parts:continue
  try:text=path.read_text(encoding='utf-8-sig')
  except UnicodeDecodeError:continue
  updated=text
  for old,new in REPLACEMENTS.items():updated=updated.replace(old,new)
  # The same additional-charge suffix appears with several spellings in
  # official exports (अति02, अति 02, अति0).  User-verified correction applies
  # to every Anil Patel occurrence so duplicate engineer ranks are not created.
  updated=re.sub(r'अनिल\s+पटेल(?:\s+अति\s*0*2?|\s+अति0)?', 'ब्रजेश सिंह', updated)
  if updated!=text:
   path.write_text(updated,encoding='utf-8');changed.append(str(path.relative_to(ROOT)))
 print('ENGINEER NAME CORRECTION: replaced Anil Patel Ati 02 with Brajesh Singh in',len(changed),'published files')
if __name__=='__main__':main()
