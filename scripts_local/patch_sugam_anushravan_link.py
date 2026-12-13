from pathlib import Path
import re
p=Path('index.html')
if not p.is_file():
 print('WARNING: index.html unavailable; standalone SUGAM report still installed')
 raise SystemExit(0)
s=p.read_text(encoding='utf-8')
# Existing cards must open the local district / Janpad / Sub Engineer reports,
# not merely send the officer back to SIPRI.
s=re.sub(r'href="anushravan-rfi\.html[^\"]*"', 'href="sugam-samparkta.html?report=anushravan"', s)
s=re.sub(r'href="https://sipri\.mp\.gov\.in/AnushravanDashboard/[^\"]*"', 'href="sugam-samparkta.html?report=anushravan"', s)
# The RIMS card normally appears immediately before its visible title.
s=re.sub(r'href="[^\"]*"(?=[^>]*>\s*<span[^>]*>[^<]*</span>\s*<span[^>]*>\s*<strong>सुगम संपर्कता)', 'href="sugam-samparkta.html?report=sugam"', s)
links='''<div id="srdm-sipri-local-links" style="padding:10px;text-align:center">
<a href="sugam-samparkta.html?report=sugam" style="display:inline-block;margin:6px;padding:10px 14px;border-radius:8px;background:#075b7b;color:#fff;font-weight:800;text-decoration:none">SUGAM संपर्कता — जनपद / उपयंत्री</a>
<a href="sugam-samparkta.html?report=anushravan" style="display:inline-block;margin:6px;padding:10px 14px;border-radius:8px;background:#9b3d16;color:#fff;font-weight:800;text-decoration:none">अनुश्रवण RFI — जनपद / उपयंत्री / Category</a></div>'''
if 'id="srdm-sipri-local-links"' not in s:s=s.replace('</body>',links+'</body>',1)
p.write_text(s,encoding='utf-8')
print('SUGAM and Anushravan cards now open local Janpad/Sub Engineer reports')
