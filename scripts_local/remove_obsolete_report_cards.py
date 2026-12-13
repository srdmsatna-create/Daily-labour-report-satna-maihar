from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]
page=root/'index.html'
if not page.is_file():
    raise SystemExit('index.html not found')
text=page.read_text(encoding='utf-8')
# Physically remove static interactive entries first.  The runtime guard below
# also catches cards that another module creates later.
for code in ('R-3.4','R-3.7','R-3.9','R-7.9'):
    q=code.replace('.',r'\.')
    text=re.sub(r'<(?:a|button)\b[^>]*>(?:(?!</?(?:a|button)\b).)*?'+q+r'(?:(?!</?(?:a|button)\b).)*?</(?:a|button)>','',text,flags=re.I|re.S)
start='<!-- SRDM_REMOVE_OBSOLETE_REPORTS_START -->'
end='<!-- SRDM_REMOVE_OBSOLETE_REPORTS_END -->'
block=r'''<!-- SRDM_REMOVE_OBSOLETE_REPORTS_START -->
<script>
(function(){
 const obsolete=new Set(['R-3.4','R-3.7','R-3.9','R-7.9']);
 function removeObsolete(){
  document.querySelectorAll('a,button,[data-report],.report-card,.menu-card,.card').forEach(el=>{
   const text=(el.textContent||'').replace(/\s+/g,' ').trim().toUpperCase();
   const hit=[...obsolete].find(code=>new RegExp('^'+code.replace('.','\\.')+'(?:\\s|$)').test(text));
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
for code in ('R-3.4','R-3.7','R-3.9','R-7.9'):
    q=code.replace('.',r'\.')
    if re.search(r'<(?:a|button)\b[^>]*>[^<]*'+q,final,re.I|re.S):
        raise RuntimeError('Obsolete interactive tab remains: '+code)
print('Removed menu cards: R-3.4, R-3.7, R-3.9, R-7.9')
