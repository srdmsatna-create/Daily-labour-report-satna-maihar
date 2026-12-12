from pathlib import Path
p=Path('index.html')
if not p.is_file():
 print('WARNING: index.html unavailable; standalone SUGAM report still installed')
 raise SystemExit(0)
s=p.read_text(encoding='utf-8')
if 'sugam-samparkta.html' not in s:
 link='<a href="sugam-samparkta.html" style="display:inline-block;margin:6px;padding:10px 14px;border-radius:8px;background:#075b7b;color:#fff;font-weight:800;text-decoration:none">SUGAM संपर्कता — अनुश्रवण RFI</a>'
 s=s.replace('</body>',link+'</body>',1)
 p.write_text(s,encoding='utf-8')
print('SUGAM Anushravan link present on main page')
