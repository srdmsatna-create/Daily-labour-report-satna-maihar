(function(){
  const live=window.JGSA3_LIVE||{}, monitor=window.JGSA3_WORK_MONITOR||{};
  const money=v=>Number(v||0).toLocaleString('en-IN',{maximumFractionDigits:0});
  const esc=v=>String(v??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const table=(headers,rows)=>'<table style="width:100%;border-collapse:collapse;font-size:15px"><thead><tr>'+headers.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td style="border:1px solid #9ab;padding:5px">'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
  const blocks=live.block||{}, hs=blocks.headers||[], raw=blocks.rows||[];
  const ix=p=>hs.findIndex(x=>p.test(String(x)));
  const bi=ix(/block|janpad/i), ri=ix(/rank/i), si=ix(/score|marks/i);
  let ranked=[];
  if(live.verified&&bi>=0&&ri>=0&&si>=0) ranked=raw.map(r=>({name:r[bi],rank:Number(r[ri]),score:r[si]})).filter(x=>x.name&&Number.isFinite(x.rank));
  const district=n=>['AMARPATAN','MAIHAR','RAMNAGAR'].includes(String(n).toUpperCase())?'MAIHAR':'SATNA';
  if(ranked.length){
    ranked.sort((a,b)=>a.rank-b.rank);
    rankSlides.innerHTML=table(['जिला','जनपद','Rank','Official Score'],ranked.map(x=>[district(x.name),esc(x.name),x.rank,esc(x.score)]));
    const parts=[];
    ['SATNA','MAIHAR','TOTAL'].forEach(d=>{
      const a=(d==='TOTAL'?ranked:ranked.filter(x=>district(x.name)===d));
      const top=a.slice(0,5),bottom=a.slice(-5).reverse();
      parts.push('<h2>'+d+'</h2>'+table(['भाग','जनपद','Rank','Official Score'],top.map(x=>['Top‑5',esc(x.name),x.rank,esc(x.score)]).concat(bottom.map(x=>['Bottom‑5',esc(x.name),x.rank,esc(x.score)]))));
    });
    topBottomSlides.innerHTML=parts.join('');
  }
  const rows=Array.isArray(monitor.rows)?monitor.rows:[];
  function summary(filter,key){
    const m=new Map;
    rows.filter(filter).forEach(r=>{
      const k=key(r),x=m.get(k)||{c:0,ws:0,ms:0,s:0,bw:0,bm:0,b:0};
      x.c++;x.ws+=Number(r.wageSanction||0);x.ms+=Number(r.materialSanction||0);x.s+=Number(r.sanction||0);
      x.bw+=Number(r.bookedWage||0);x.bm+=Number(r.bookedMaterial||0);x.b+=Number(r.booked||0);m.set(k,x);
    });
    return [...m].map(([k,x])=>[esc(k),x.c,money(x.ws),money(x.ms),money(x.s),money(x.bw),money(x.bm),money(x.b),(x.s?100*x.b/x.s:0).toFixed(2)+'%',money(Math.max(0,x.s-x.b)),'—']);
  }
  const H=['समूह','कार्य','Wage Sanction','Material Sanction','Total Sanction','Booked Wage','Booked Material','Total Booked','Exp %','Remaining','Official Marks'];
  const districtKey=r=>r.district==='SATNA'?'SATNA':r.district==='MAIHAR'?'MAIHAR':'Unmapped';
  function three(filter){
    const list=summary(filter,districtKey),total=summary(filter,()=> 'SATNA + MAIHAR TOTAL');
    return '<h2>Satna</h2>'+table(H,list.filter(r=>r[0]==='SATNA'))+
      '<h2>Maihar</h2>'+table(H,list.filter(r=>r[0]==='MAIHAR'))+
      '<h2>Satna + Maihar Total</h2>'+table(H,total);
  }
  currentFinancial.innerHTML=three(r=>r.list==='CURRENT_JGSA3');
  const officialOld=rows.filter(r=>r.list==='PRE_ABHIYAN');
  oldFinancial.innerHTML=officialOld.length?three(r=>r.list==='PRE_ABHIYAN'):
    '<b>Official JGSA 3.0 Pre-Abhiyan list उपलब्ध नहीं है। JGSA 2.0 अथवा सामान्य पुराने water works यहाँ नहीं जोड़े गए हैं।</b>';
  const detailed=summary(()=>true,r=>r.district+' — '+r.janpad+' — '+r.engineer+' — '+r.workType).sort((a,b)=>Number(b[1])-Number(a[1])).slice(0,35);
  engineerFinancial.innerHTML=table(H,detailed)+'<p>Official Marks केवल official ranking source में उपलब्ध होने पर भरे जाएंगे; कोई अनुमान नहीं।</p>';
  const gp=live.gp||{},gh=gp.headers||[],gr=gp.rows||[],gix=p=>gh.findIndex(x=>p.test(String(x))),gpi=gix(/gp|panchayat/i),gsi=gix(/score|marks/i);
  const gpScore=new Map(gpi>=0&&gsi>=0?gr.map(x=>[String(x[gpi]||'').trim().toUpperCase(),Number(x[gsi])]).filter(x=>x[0]&&Number.isFinite(x[1])):[]);
  const em=new Map;rows.forEach(r=>{const p=String(r.panchayat||'').trim().toUpperCase(),e=String(r.engineer||'Unmapped');if(!gpScore.has(p))return;if(!em.has(e))em.set(e,new Map);em.get(e).set(p,gpScore.get(p))});
  const er=[...em].map(([e,m])=>{const a=[...m.values()];return{e,n:a.length,s:a.reduce((q,x)=>q+x,0)/a.length}}).sort((a,b)=>b.s-a.s);
  const tb=er.slice(0,5).map((x,i)=>['Top‑5',i+1,esc(x.e),x.n,x.s.toFixed(2)]).concat(er.slice(-5).reverse().map((x,i)=>['Bottom‑5',er.length-i,esc(x.e),x.n,x.s.toFixed(2)]));
  const sec=document.createElement('section');sec.className='slide';sec.innerHTML='<h1>Top‑5 एवं Bottom‑5 उपयंत्री</h1><div class="card">'+table(['भाग','Rank','उपयंत्री','Official-score वाले GP','Score'],tb)+'</div><p class="source">Score = mapped GP के official JGSA 3.0 composite score का average; कोई अनुमान नहीं।</p>';document.body.insertBefore(sec,document.currentScript);
  const total=rows.reduce((a,r)=>{a.works++;a.s+=Number(r.sanction||0);a.b+=Number(r.booked||0);const st=String(r.status||'').toUpperCase();if(st.includes('PHYS'))a.physical++;else if(st.includes('COMPLETE'))a.completed++;else a.ongoing++;return a},{works:0,s:0,b:0,ongoing:0,completed:0,physical:0});
  const pct=total.s?100*total.b/total.s:0,remaining=Math.max(0,total.s-total.b);
  const alerts=[];
  const add=(kind,tag,title,body)=>alerts.push('<div class="key-alert '+kind+'"><span class="alert-tag">'+esc(tag)+'</span><strong>'+esc(title)+'</strong>'+body+'</div>');
  if(!live.verified)add('critical','DATA ALERT','Official Ranking/Score उपलब्ध नहीं','आज का official ranking refresh सफल होने तक score या rank अनुमान से नहीं दिखाया जाएगा।');
  else add('good','VERIFIED','Official Ranking verified',ranked.length+' जनपद की official rank/score तालिका PPT में उपलब्ध है।');
  if(!total.works)add('critical','WORK ALERT','Current JGSA 3.0 work detail उपलब्ध नहीं','Official work-detail refresh करें; blank data को zero progress नहीं माना गया है।');
  else add(pct<50?'critical':pct<75?'warning-alert':'good','EXPENDITURE',pct.toFixed(2)+'% booked','कुल '+total.works+' current /YD/ कार्य • Sanction ₹'+money(total.s)+' • Booked ₹'+money(total.b)+' • Remaining ₹'+money(remaining));
  if(total.works)add(total.ongoing>total.completed+total.physical?'warning-alert':'good','STATUS','कार्य स्थिति','Ongoing '+total.ongoing+' • Completed '+total.completed+' • Physically Completed '+total.physical+'। Ongoing कार्यों पर प्राथमिक follow-up करें।');
  if(er.length){const low=er.slice(-5).reverse();add('warning-alert','BOTTOM‑5','कम score वाले उपयंत्री',low.map(x=>esc(x.e)+' ('+x.s.toFixed(2)+')').join(' • '));}
  else add('info','MAPPING','उपयंत्री score mapping प्रतीक्षित','GP का official composite score और work-detail की Panchayat/Engineer mapping मिलने पर ही Top‑5/Bottom‑5 बनेगा।');
  add('info','DATA RULE','JGSA 2.0 data अलग रखा गया','PPT में current JGSA 3.0 हेतु केवल /YD/ work rows हैं; सामान्य old/JGSA 2.0 data इसमें नहीं मिलाया गया।');
  const alertSec=document.createElement('section');alertSec.className='slide';alertSec.innerHTML='<h1>Key Alerts एवं Action Points</h1><div class="key-alerts">'+alerts.join('')+'</div><p class="source-note">Alerts official refresh में उपलब्ध verified values पर आधारित हैं; blank या अनुमानित score प्रकाशित नहीं होता।</p>';document.body.insertBefore(alertSec,sec);
})();
