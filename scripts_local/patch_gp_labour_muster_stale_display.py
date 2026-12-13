from pathlib import Path
import re


path = Path("gp-labour-muster-module.js")
text = path.read_text(encoding="utf-8")

# Treat the detailed protected snapshot as current only when it has today's
# verified flag and the exact 695-GP distribution.  The old UI compared it to
# a separately cached parent summary even when that summary was older, which
# falsely marked all eight Janpads pending.
replacement = r''' const expectedGps={AMARPATAN:75,MAIHAR:115,RAMNAGAR:55,MAJHGAWAN:96,NAGOD:94,'RAMPUR BAGHELAN':97,SATNA:93,UNCHAHARA:70};
 const coverageMissing=Object.entries(expectedGps).filter(([j,n])=>(actual.get(j)?.gps||0)!==n).map(([j])=>j);
 const parentDate=String(autoMeta?.sourceDates?.RepDay||'').replaceAll('/','-');
 const sameDayParent=parentDate===String(live?.date||'').replaceAll('/','-');
 const parentMismatch=sameDayParent?mismatch:[];
 const pending=[...new Set([...coverageMissing,...parentMismatch.map(r=>normJanpad(r.janpad))])];
 const verifiedToday=!!live&&live.gpProgressVerified===true&&live.date===today&&Array.isArray(live.rows)&&live.rows.length===695&&coverageMissing.length===0;
 const staleWarning=(!verifiedToday||parentMismatch.length)?'<p style="border:2px solid #b91c1c;background:#fff1f2;color:#991b1b;padding:12px;font-weight:900">अंतिम verified GP / कार्य-प्रकार डेटा की तिथि: '+esc(live?.date||'अनुपलब्ध')+'। '+(live?.date===today?'आज के विस्तृत source का सत्यापन अधूरा है।':'Protected portal से आज का source उपलब्ध नहीं हुआ; इसे आज का डेटा न माना जाए।')+' जनपद मिलान लंबित: '+esc(pending.join(', ')||'विस्तृत स्रोत')+'।</p>':'';if(!live||!Array.isArray(live.rows)||!live.rows.length){box.innerHTML='<h2>'+title+'</h2>'+staleWarning;return;}'''

pattern = re.compile(
    r" const staleWarning=.*?if\(!live\|\|!Array\.isArray\(live\.rows\)\|\|!live\.rows\.length\)"
    r"\{box\.innerHTML='<h2>'\+title\+'</h2>'\+staleWarning;return;\}", re.S)
if pattern.search(text):
    text = pattern.sub(replacement, text, count=1)
else:
    old = "if(!live||live.date!==today||mismatch.length){box.innerHTML='<h2>'+title+'</h2><p style=\"color:#b91c1c;font-weight:800\">GP / कार्य-प्रकार डेटा का आज की जनपद रिपोर्ट से मिलान लंबित है। GP डेटा की तिथि: '+esc(live?.date||'अनुपलब्ध')+'। '+esc(mismatch.map(r=>normJanpad(r.janpad)).join(', '))+'। अपडेट BAT चलाएँ।</p>';return;}"
    if old not in text:
        raise SystemExit("gp labour stale-display guard not found")
    text = text.replace(old, replacement.strip(), 1)

if "box.innerHTML=staleWarning+'<style>" not in text:
    marker = "box.innerHTML='<style>"
    if marker not in text:
        raise SystemExit("gp labour final rendering point not found")
    text = text.replace(marker, "box.innerHTML=staleWarning+'<style>", 1)
path.write_text(text, encoding="utf-8")
print("GP labour/work-type date and 695-GP Janpad validation corrected.")
