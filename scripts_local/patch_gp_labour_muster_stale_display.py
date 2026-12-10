from pathlib import Path


path = Path("gp-labour-muster-module.js")
text = path.read_text(encoding="utf-8")
old = "if(!live||live.date!==today||mismatch.length){box.innerHTML='<h2>'+title+'</h2><p style=\"color:#b91c1c;font-weight:800\">GP / कार्य-प्रकार डेटा का आज की जनपद रिपोर्ट से मिलान लंबित है। GP डेटा की तिथि: '+esc(live?.date||'अनुपलब्ध')+'। '+esc(mismatch.map(r=>normJanpad(r.janpad)).join(', '))+'। अपडेट BAT चलाएँ।</p>';return;}"
new = "const staleWarning=(!live||live.date!==today||mismatch.length)?'<p style=\"border:2px solid #b91c1c;background:#fff1f2;color:#991b1b;padding:12px;font-weight:900\">अंतिम verified GP / कार्य-प्रकार डेटा की तिथि: '+esc(live?.date||'अनुपलब्ध')+'। Protected portal से आज का source उपलब्ध नहीं हुआ; इसे आज का डेटा न माना जाए। जनपद मिलान लंबित: '+esc(mismatch.map(r=>normJanpad(r.janpad)).join(', ')||'सभी')+'।</p>':'';if(!live||!Array.isArray(live.rows)||!live.rows.length){box.innerHTML='<h2>'+title+'</h2>'+staleWarning;return;}"
if old not in text:
    if "const staleWarning=" not in text:
        raise SystemExit("gp labour stale-display guard not found")
else:
    text = text.replace(old, new, 1)
if "box.innerHTML=staleWarning+'<style>" not in text:
    marker = "box.innerHTML='<style>"
    if marker not in text:
        raise SystemExit("gp labour final rendering point not found")
    text = text.replace(marker, "box.innerHTML=staleWarning+'<style>", 1)
path.write_text(text, encoding="utf-8")
print("GP labour/work-type panel will display last verified rows with an explicit source-date warning.")
