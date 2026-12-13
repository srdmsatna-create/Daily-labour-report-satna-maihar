from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]
page=root/'index.html'
if not page.is_file():
    raise SystemExit('index.html not found')
text=page.read_text(encoding='utf-8')
# These cards receive their R-numbers later in JavaScript, so matching visible
# "R-3.4" text is insufficient.  Remove the stable element identity/href from
# the source HTML itself.
physical_patterns=(
 r'<button\b[^>]*\bid=["\']yuktdharaLauncher["\'][^>]*>.*?</button>',
 r'<(?:a|button)\b[^>]*\bid=["\']yuktdharaStateLauncher["\'][^>]*>.*?</(?:a|button)>',
 r'<a\b[^>]*\bhref=["\'][^"\']*yuktdhara-r33-1\.html[^"\']*["\'][^>]*>.*?</a>',
 r'<a\b[^>]*\bdata-report=["\']final-r104-to-r8["\'][^>]*>.*?</a>',
 r'<(?:a|button)\b[^>]*\bdata-report-code-fixed=["\'](?:3\.4|3\.7|3\.9|7\.9)["\'][^>]*>.*?</(?:a|button)>',
)
for pattern in physical_patterns:text=re.sub(pattern,'',text,flags=re.I|re.S)
start='<!-- SRDM_REMOVE_OBSOLETE_REPORTS_START -->'
end='<!-- SRDM_REMOVE_OBSOLETE_REPORTS_END -->'
block=r'''<!-- SRDM_REMOVE_OBSOLETE_REPORTS_START -->
<script>
(function(){
 const obsolete=new Set(['R-3.4','R-3.7','R-3.9','R-7.9']);
 function removeObsolete(){
  document.querySelectorAll('a,button,[data-report],.report-card,.menu-card,.card').forEach(el=>{
   const text=(el.textContent||'').replace(/\s+/g,' ').trim().toUpperCase();
   const fixed=String(el.dataset.reportCode||el.dataset.reportCodeFixed||'').toUpperCase();
   const hit=[...obsolete].find(code=>fixed===code||fixed===code.slice(2)||new RegExp('(?:^|\\s)'+code.replace('.','\\.')+'(?:\\s|$)').test(text));
   if(!hit)return;
   const card=el.closest('.report-card,.menu-card,.card,li,tr')||el;
   card.remove();
  });
 }
 document.readyState==='loading'?document.addEventListener('DOMContentLoaded',removeObsolete):removeObsolete();
 new MutationObserver(removeObsolete).observe(document.documentElement,{childList:true,subtree:true});
})();
</script>
<!-- SRDM_REMOVE_OBSOLETE_REPORTS_END -->'''
if start in text and end in text:
    a=text.index(start); b=text.index(end,a)+len(end); text=text[:a]+block+text[b:]
elif '</body>' in text.lower():
    i=text.lower().rindex('</body>'); text=text[:i]+block+'\n'+text[i:]
else:
    text+='\n'+block+'\n'
page.write_text(text,encoding='utf-8')
# Remove the old R-3.4 entry points embedded inside Yuktdhara modules as well;
# otherwise the retired report can reappear after the module renders.
for name in ('yuktdhara-subengineer.js','yuktdhara-module.js'):
    path=root/name
    if not path.is_file():continue
    source=path.read_text(encoding='utf-8')
    if name=='yuktdhara-subengineer.js':
        source='\n'.join(line for line in source.splitlines() if "stateLink" not in line)+"\n"
    else:
        source=source.replace('<a class="yukt-btn secondary" href="yuktdhara-state.html">R-3.4 — युक्तधारा • 52 जिले</a>','')
    path.write_text(source,encoding='utf-8')
final=page.read_text(encoding='utf-8')
checks=(r'<(?:a|button)\b[^>]*\bid=["\'](?:yuktdharaLauncher|yuktdharaStateLauncher)["\']',r'<a\b[^>]*\bhref=["\'][^"\']*yuktdhara-r33-1\.html',r'<a\b[^>]*\bdata-report=["\']final-r104-to-r8["\']',r'<(?:a|button)\b[^>]*\bdata-report-code-fixed=["\'](?:3\.4|3\.7|3\.9|7\.9)["\']')
for pattern in checks:
    if re.search(pattern,final,re.I):raise RuntimeError('Obsolete interactive tab remains: '+pattern)
print('Removed menu cards: R-3.4, R-3.7, R-3.9, R-7.9')
