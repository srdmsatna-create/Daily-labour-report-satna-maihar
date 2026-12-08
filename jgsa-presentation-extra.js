(function(){
  const live=window.JGSA3_LIVE||{}, monitor=window.JGSA3_WORK_MONITOR||{},scope=String(window.JGSA_PPT_SCOPE||'').toUpperCase().trim();
  const money=v=>Number(v||0).toLocaleString('en-IN',{maximumFractionDigits:0});
  const amount=v=>{const s=String(v??'').replaceAll(',',''),n=Number((s.match(/[\d.]+/)||[0])[0]);return /\bCr\b/i.test(s)?n*10000000:/\bL\b/i.test(s)?n*100000:n};
  const esc=v=>String(v??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const norm=v=>String(v??'').toUpperCase().replace(/[^A-Z0-9\u0900-\u097f]/g,'');
  const inScope=v=>!scope||norm(v)===norm(scope),scopeLabel=scope||'SATNA + MAIHAR',verifiedMap=(Array.isArray(live.engineerMapping)?live.engineerMapping:[]).filter(r=>inScope(r.janpad)),engineerByGP=new Map(verifiedMap.map(r=>[norm(r.janpad)+'|'+norm(r.gp),r]));
  const table=(headers,rows)=>'<table style="width:100%;border-collapse:collapse;font-size:15px"><thead><tr>'+headers.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td style="border:1px solid #9ab;padding:5px">'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
  const blocks=live.block||{}, hs=blocks.headers||[], rawAll=blocks.rows||[];
  const ix=p=>hs.findIndex(x=>p.test(String(x)));
  const bi=ix(/block|janpad/i), ri=ix(/rank/i), si=ix(/^score$|composite|total score/i), ni=ix(/new works/i), pi=ix(/pre.?abhiyan/i);
  let ranked=[];
  const blockOrder=['AMARPATAN','MAIHAR','RAMNAGAR','MAJHGAWAN','NAGOD','RAMPUR BAGHELAN','SATNA','UNCHAHARA'];
  const blockName=v=>{const s=String(v||'').toUpperCase();return blockOrder.find(x=>s.includes(x))||String(v||'').trim()};
  const firstNumber=v=>Number(((String(v||'').replaceAll(',','').match(/[\d.]+/)||[])[0]));
  const raw=bi>=0?rawAll.filter(r=>inScope(blockName(r[bi]))):rawAll;
  if(live.verified&&bi>=0&&ri>=0&&si>=0) ranked=raw.map(r=>({name:blockName(r[bi]),rank:firstNumber(r[ri]),score:firstNumber(r[si]),newMarks:ni>=0?firstNumber(r[ni]):NaN,pre:pi>=0?firstNumber(r[pi]):NaN})).filter(x=>x.name&&Number.isFinite(x.rank)&&Number.isFinite(x.score));
  const district=n=>['AMARPATAN','MAIHAR','RAMNAGAR'].includes(String(n).toUpperCase())?'MAIHAR':'SATNA';
  if(ranked.length){
    ranked.sort((a,b)=>a.rank-b.rank);
    rankSlides.innerHTML=table(['जिला','जनपद','Rank','Official Score'],ranked.map(x=>[district(x.name),esc(x.name),x.rank,esc(x.score)]));
    const parts=[];
    (scope?[scope]:['SATNA','MAIHAR','TOTAL']).forEach(d=>{
      const a=(scope?ranked:(d==='TOTAL'?ranked:ranked.filter(x=>district(x.name)===d)));
      const top=a.slice(0,5),bottom=a.slice(-5).reverse();
      parts.push('<h2>'+d+'</h2>'+table(['भाग','जनपद','Rank','Official Score'],top.map(x=>['Top‑5',esc(x.name),x.rank,esc(x.score)]).concat(bottom.map(x=>['Bottom‑5',esc(x.name),x.rank,esc(x.score)]))));
    });
    topBottomSlides.innerHTML=parts.join('');
  }
  const works=live.works||{},wh=works.headers||[],wr=works.rows||[],wix=p=>wh.findIndex(x=>p.test(String(x)));
  const wi={gp:wix(/gram panchayat|\bgp\b/i),block:wix(/block/i),kind:wix(/^kind$|work kind|new.*pre/i),group:wix(/work group|category/i),status:wix(/status/i),sanction:wix(/sanction|cost/i),spent:wix(/expenditure|spent|booked/i)};
  const rows=live.verified&&wr.length?wr.filter(r=>inScope(r[wi.block])).map(r=>{const janpad=String(r[wi.block]||'').trim().toUpperCase(),panchayat=String(r[wi.gp]||'').trim(),mapped=engineerByGP.get(norm(janpad)+'|'+norm(panchayat))||{};return{district:['AMARPATAN','MAIHAR','RAMNAGAR'].includes(janpad)?'MAIHAR':'SATNA',janpad,panchayat,cluster:mapped.cluster||'Unmapped Cluster',engineer:mapped.engineer||'Unmapped Engineer',kind:wi.kind>=0?String(r[wi.kind]||'').trim():'',workType:String(r[wi.group]||'Other'),list:'CURRENT_JGSA3',status:String(r[wi.status]||'').trim().toUpperCase(),sanction:amount(r[wi.sanction]),booked:amount(r[wi.spent])}}).filter(r=>/^(ONGOING|COMPLETED|PHYSICALLY COMPLETED)$/.test(r.status)):[];
  const workBox=document.getElementById('workLive');
  if(rows.length){const s=rows.reduce((a,r)=>(a.count++,a.s+=r.sanction,a.b+=r.booked,a[r.status]=(a[r.status]||0)+1,a),{count:0,s:0,b:0});workBox.className='card';workBox.innerHTML='<b>Official JGSA Works • '+esc(live.officialDate)+'</b><br>कुल कार्य: '+money(s.count)+' • Ongoing: '+money(s.ONGOING||0)+' • Completed: '+money(s.COMPLETED||0)+' • Physically Completed: '+money(s['PHYSICALLY COMPLETED']||0)+'<br>Sanction: ₹'+money(s.s)+' • Expenditure: ₹'+money(s.b)+' • Remaining: ₹'+money(Math.max(0,s.s-s.b));}else workBox.textContent='आज की official JGSA Works table उपलब्ध नहीं है; operational MIS को official total नहीं माना गया।';
  function summary(filter,key){
    const m=new Map;
    rows.filter(filter).forEach(r=>{
      const k=key(r),x=m.get(k)||{c:0,s:0,b:0};
      x.c++;x.s+=Number(r.sanction||0);x.b+=Number(r.booked||0);m.set(k,x);
    });
    return [...m].map(([k,x])=>[esc(k),x.c,money(x.s),money(x.b),(x.s?100*x.b/x.s:0).toFixed(2)+'%',money(Math.max(0,x.s-x.b)),'—']);
  }
  const H=['समूह','कार्य','Total Sanction','Official Expenditure','Exp %','Remaining','Official Marks'];
  const districtKey=r=>r.district==='SATNA'?'SATNA':r.district==='MAIHAR'?'MAIHAR':'Unmapped';
  function three(filter){
    if(scope)return table(H,summary(filter,()=>scopeLabel));
    const list=summary(filter,districtKey),total=summary(filter,()=> 'SATNA + MAIHAR TOTAL');
    return '<h2>Satna</h2>'+table(H,list.filter(r=>r[0]==='SATNA'))+
      '<h2>Maihar</h2>'+table(H,list.filter(r=>r[0]==='MAIHAR'))+
      '<h2>Satna + Maihar Total</h2>'+table(H,total);
  }
  currentFinancial.innerHTML=three(r=>r.list==='CURRENT_JGSA3');
  const detailed=summary(r=>r.list==='CURRENT_JGSA3',r=>r.district+' — '+r.janpad+' — '+r.engineer+' — '+r.workType).sort((a,b)=>Number(b[1])-Number(a[1])).slice(0,35);
  engineerFinancial.innerHTML=table(H,detailed)+'<p>Official Marks केवल official ranking source में उपलब्ध होने पर भरे जाएंगे; कोई अनुमान नहीं।</p>';
  const gp=live.gp||{},gh=gp.headers||[],gr=gp.rows||[],gix=p=>gh.findIndex(x=>p.test(String(x))),gpi=gix(/gp|panchayat/i),gbi=gix(/block/i),gsi=gix(/score|marks/i);
  const gpScore=new Map;
  if(gpi>=0&&gbi>=0&&gsi>=0)for(const m of verifiedMap){const row=gr.find(x=>blockName(x[gbi])===String(m.janpad).toUpperCase()&&norm(x[gpi]).startsWith(norm(m.gp))),score=row?firstNumber(row[gsi]):NaN;if(Number.isFinite(score))gpScore.set(norm(m.janpad)+'|'+norm(m.gp),score)}
  const em=new Map;verifiedMap.forEach(r=>{const p=norm(r.janpad)+'|'+norm(r.gp),e=String(r.engineer||'Unmapped'),k=[r.janpad,e].join('|||');if(!gpScore.has(p))return;if(!em.has(k))em.set(k,{district:['AMARPATAN','MAIHAR','RAMNAGAR'].includes(String(r.janpad).toUpperCase())?'MAIHAR':'SATNA',janpad:String(r.janpad).toUpperCase(),e,clusters:new Set,gps:new Map});em.get(k).clusters.add(r.cluster);em.get(k).gps.set(p,gpScore.get(p))});
  const er=[...em.values()].map(x=>{const a=[...x.gps.values()];return{district:x.district,janpad:x.janpad,e:x.e,cluster:[...x.clusters].join(', '),n:a.length,s:a.reduce((q,v)=>q+v,0)/a.length}}).sort((a,b)=>b.s-a.s).map((x,i)=>({...x,rank:i+1}));
  const grade=s=>s>=85?'A+':s>=80?'A':s>=70?'B':s>=60?'C':'D';
  const scoreRows=er.map(x=>[x.rank,esc(x.district),esc(x.janpad),esc(x.cluster),esc(x.e),x.n,x.s.toFixed(2),grade(x.s)]);
  const chunks=[];for(let i=0;i<scoreRows.length;i+=14)chunks.push(scoreRows.slice(i,i+14));
  if(chunks.length){
    engineerScore.className='card';engineerScore.innerHTML=table(['Overall Rank','जिला','जनपद','Cluster','उपयंत्री','Official-score वाले GP','Score','Grade'],chunks[0]);
    for(let i=1;i<chunks.length;i++){const more=document.createElement('section');more.className='slide';more.innerHTML='<h1>उपयंत्री Ranking एवं Official Score — '+(i+1)+'</h1><div class="card">'+table(['Overall Rank','जिला','जनपद','Cluster','उपयंत्री','Official-score वाले GP','Score','Grade'],chunks[i])+'</div><p class="source">Score = verified cluster mapping वाले GP के official composite score का average</p>';engineerScore.closest('.slide').after(more);}
  }else engineerScore.textContent='Official GP score और Panchayat–Engineer mapping उपलब्ध नहीं है; कोई अनुमानित उपयंत्री score नहीं बनाया गया।';
  const tb=er.slice(0,5).map(x=>['Top‑5',x.rank,esc(x.district),esc(x.janpad),esc(x.cluster),esc(x.e),x.n,x.s.toFixed(2)]).concat(er.slice(-5).reverse().map(x=>['Bottom‑5',x.rank,esc(x.district),esc(x.janpad),esc(x.cluster),esc(x.e),x.n,x.s.toFixed(2)]));
  const sec=document.createElement('section');sec.className='slide';sec.innerHTML='<h1>Top‑5 एवं Bottom‑5 उपयंत्री</h1><div class="card">'+table(['भाग','Rank','जिला','जनपद','Cluster','उपयंत्री','Official-score वाले GP','Score'],tb)+'</div><p class="source">Score = verified cluster mapping वाले GP के official composite score का average; कोई अनुमान नहीं।</p>';document.body.insertBefore(sec,document.currentScript);
  function addTableSlides(title,headers,data,size=11){
    const chunks=[];for(let i=0;i<data.length;i+=size)chunks.push(data.slice(i,i+size));
    (chunks.length?chunks:[[]]).forEach((chunk,i)=>{const slide=document.createElement('section');slide.className='slide';slide.innerHTML='<h1>'+esc(title)+(chunks.length>1?' — '+(i+1):'')+'</h1><div class="card">'+(chunk.length?table(headers,chunk):'आज का verified data उपलब्ध नहीं है।')+'</div><p class="source">Official JGSA 3.0 • '+esc(live.officialDate||'')+'</p>';document.body.insertBefore(slide,document.currentScript);});
  }
  const janpadRows=summary(r=>r.list==='CURRENT_JGSA3',r=>r.janpad).sort((a,b)=>String(a[0]).localeCompare(String(b[0])));
  addTableSlides('जनपदवार कुल कार्य, Budget एवं Expenditure',H,janpadRows,8);
  const typeRows=summary(r=>r.list==='CURRENT_JGSA3',r=>r.janpad+' — '+r.workType).sort((a,b)=>String(a[0]).localeCompare(String(b[0])));
  addTableSlides('जनपदवार Type of Work, Budget एवं Expenditure',H,typeRows,10);
  const preScore=new Map(ranked.map(r=>[String(r.name).toUpperCase(),Number.isFinite(r.pre)?r.pre:null])),oldWorks=rows.filter(r=>/PRE.?ABHIYAN|OLD/i.test(r.kind));
  const oldHeaders=['Old Work Type','कुल','Ongoing','Completed','Physically Completed','Sanction Amount','Official Expenditure','Exp %','Remaining Exp','Pre-Abhiyan Score'];
  function oldWorkRows(janpad,engineer=''){const selected=oldWorks.filter(r=>r.janpad===janpad&&(!engineer||r.engineer===engineer)),m=new Map;selected.forEach(r=>{const k=r.workType||'Other',x=m.get(k)||{n:0,o:0,c:0,p:0,s:0,e:0};x.n++;const st=String(r.status||'').toUpperCase();if(st.includes('PHYS'))x.p++;else if(st.includes('COMPLETE'))x.c++;else if(st.includes('ONGOING'))x.o++;x.s+=Number(r.sanction||0);x.e+=Number(r.booked||0);m.set(k,x)});const score=preScore.get(janpad),make=(k,x)=>[esc(k),x.n,x.o,x.c,x.p,'₹'+money(x.s),'₹'+money(x.e),(x.s?100*x.e/x.s:0).toFixed(2)+'%','₹'+money(Math.max(0,x.s-x.e)),score==null?'—':score.toFixed(2)],out=[...m].map(([k,x])=>make(k,x)).sort((a,b)=>Number(b[1])-Number(a[1]));if(selected.length){const t=selected.reduce((x,r)=>{x.n++;const st=String(r.status||'').toUpperCase();if(st.includes('PHYS'))x.p++;else if(st.includes('COMPLETE'))x.c++;else if(st.includes('ONGOING'))x.o++;x.s+=Number(r.sanction||0);x.e+=Number(r.booked||0);return x},{n:0,o:0,c:0,p:0,s:0,e:0});out.push(make('TOTAL OLD WORKS',t))}return out}
  blockOrder.filter(j=>!scope||j===scope).forEach(j=>{addTableSlides(j+' — Pre-Abhiyan Old Works by Type',oldHeaders,oldWorkRows(j),7);const engineers=[...new Set(oldWorks.filter(r=>r.janpad===j).map(r=>r.engineer).filter(Boolean))].sort((a,b)=>a.localeCompare(b));engineers.forEach(e=>addTableSlides(j+' — '+e+' — Pre-Abhiyan Old Works',oldHeaders,oldWorkRows(j,e),7))});
  const newScore=new Map(ranked.map(r=>[String(r.name).toUpperCase(),Number.isFinite(r.newMarks)?r.newMarks:null])),compositeScore=new Map(ranked.map(r=>[String(r.name).toUpperCase(),Number(r.score)])),newWorks=rows.filter(r=>/^NEW$|NEW WORK/i.test(r.kind));
  const newHeaders=['New Work Type','कुल','Ongoing','Completed','Physically Completed','Sanction Amount','Official Expenditure','Exp %','Remaining Exp','New Works Score','Grade'];
  function newWorkRows(janpad,engineer=''){const selected=newWorks.filter(r=>r.janpad===janpad&&(!engineer||r.engineer===engineer)),m=new Map;selected.forEach(r=>{const k=r.workType||'Other',x=m.get(k)||{n:0,o:0,c:0,p:0,s:0,e:0};x.n++;const st=String(r.status||'').toUpperCase();if(st.includes('PHYS'))x.p++;else if(st.includes('COMPLETE'))x.c++;else if(st.includes('ONGOING'))x.o++;x.s+=Number(r.sanction||0);x.e+=Number(r.booked||0);m.set(k,x)});const marks=newScore.get(janpad),overall=compositeScore.get(janpad),make=(k,x)=>[esc(k),x.n,x.o,x.c,x.p,'₹'+money(x.s),'₹'+money(x.e),(x.s?100*x.e/x.s:0).toFixed(2)+'%','₹'+money(Math.max(0,x.s-x.e)),marks==null?'—':marks.toFixed(2),Number.isFinite(overall)?grade(overall):'—'],out=[...m].map(([k,x])=>make(k,x)).sort((a,b)=>Number(b[1])-Number(a[1]));if(selected.length){const t=selected.reduce((x,r)=>{x.n++;const st=String(r.status||'').toUpperCase();if(st.includes('PHYS'))x.p++;else if(st.includes('COMPLETE'))x.c++;else if(st.includes('ONGOING'))x.o++;x.s+=Number(r.sanction||0);x.e+=Number(r.booked||0);return x},{n:0,o:0,c:0,p:0,s:0,e:0});out.push(make('TOTAL NEW WORKS',t))}return out}
  blockOrder.filter(j=>!scope||j===scope).forEach(j=>{addTableSlides(j+' — New Works by Type',newHeaders,newWorkRows(j),6);const engineers=[...new Set(newWorks.filter(r=>r.janpad===j).map(r=>r.engineer).filter(Boolean))].sort((a,b)=>a.localeCompare(b));engineers.forEach(e=>addTableSlides(j+' — '+e+' — New Works',newHeaders,newWorkRows(j,e),6))});
  const ekBagiyaRows=summary(r=>r.list==='CURRENT_JGSA3'&&/EK\s*BAGIYA|एक\s*बगिया/i.test(r.workType),r=>r.janpad+' — '+r.cluster+' — '+r.engineer).sort((a,b)=>String(a[0]).localeCompare(String(b[0])));
  addTableSlides('Ek Bagiya — Cluster, उपयंत्री, Budget एवं Expenditure',H,ekBagiyaRows,10);
  const janpadEngineer=[];
  blockOrder.forEach(j=>{const a=er.filter(x=>String(x.janpad).toUpperCase()===j).sort((x,y)=>y.s-x.s);if(!a.length)return;const top=a.slice(0,2),bottom=a.slice(-2).reverse();top.forEach((x,i)=>janpadEngineer.push([j,'Top‑'+(i+1),x.rank,esc(x.cluster),esc(x.e),x.n,x.s.toFixed(2),grade(x.s)]));bottom.forEach((x,i)=>janpadEngineer.push([j,'Bottom‑'+(i+1),x.rank,esc(x.cluster),esc(x.e),x.n,x.s.toFixed(2),grade(x.s)]));});
  addTableSlides('हर जनपद के Top‑2 एवं Bottom‑2 उपयंत्री',['जनपद','भाग','Overall Rank','Cluster','उपयंत्री','Official-score GP','Score','Grade'],janpadEngineer,12);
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
  add('info','DATA RULE','केवल current JGSA 3.0 data','PPT में official current /YD/ work rows और official ranking/score ही प्रकाशित हैं।');
  const alertSec=document.createElement('section');alertSec.className='slide';alertSec.innerHTML='<h1>Key Alerts एवं Action Points</h1><div class="key-alerts">'+alerts.join('')+'</div><p class="source-note">Alerts official refresh में उपलब्ध verified values पर आधारित हैं; blank या अनुमानित score प्रकाशित नहीं होता।</p>';document.body.insertBefore(alertSec,sec);
})();
