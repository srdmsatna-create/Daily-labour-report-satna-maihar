/* Official JGSA labels include qualifiers, for example
   "AMARPATAN MWC SATNA, 75 GPs" and "PAGARKHURD SVS MAJHGAWAN, SATNA".
   Keep one parser for every slide so those qualifiers never break district or
   Panchayat-to-engineer mapping. */
const JGSA_JANPADS=['RAMPUR BAGHELAN','AMARPATAN','MAJHGAWAN','UNCHAHARA','RAMNAGAR','MAIHAR','NAGOD','SATNA'];
const jgsaNorm=v=>String(v??'').trim().replace(/\s+/g,' ').toUpperCase();
function jgsaBlockLabel(v){const s=jgsaNorm(v);return JGSA_JANPADS.find(x=>s===x||s.startsWith(x+' ')||s.includes(' '+x+' '))||s.split(',')[0];}
function jgsaGpLabel(v){const raw=jgsaNorm(v),pre=raw.split(',')[0].trim();let janpad=JGSA_JANPADS.find(j=>pre===j||pre.endsWith(' '+j))||'';let gp=pre;if(janpad&&gp.length>janpad.length)gp=gp.slice(0,gp.length-janpad.length);gp=gp.replace(/\b(?:MWC|SVS)\b/g,' ').replace(/[,\s]+$/g,'').replace(/\s+/g,' ').trim();return{gp,janpad};}
function jgsaDistrict(j){return ['AMARPATAN','MAIHAR','RAMNAGAR'].includes(jgsaBlockLabel(j))?'MAIHAR':'SATNA';}
function jgsaOfficialRows(mon){const a=Array.isArray(mon&&mon.rows)?mon.rows:[],s=new Set(a.map(r=>r.list));return mon&&mon.verified===true&&mon.campaign==='JGSA 3.0'&&s.size===2&&s.has('PRE_ABHIYAN')&&s.has('CURRENT_JGSA3')&&a.every(r=>r.officialSource==='JGSA3_WORK_MONITOR')?a:[];}
const JGSA_ASC=(new URLSearchParams(location.search).get('order')||'desc').toLowerCase()==='asc';
const JGSA_JANPAD_FILTER=jgsaNorm(new URLSearchParams(location.search).get('janpad')||'ALL');
const JGSA_LIVE_COMPLETE=(()=>{const d=window.JGSA3_LIVE||{};return d.verified===true&&Array.isArray(d.block?.rows)&&d.block.rows.length===8&&Array.isArray(d.gp?.rows)&&d.gp.rows.length===695})();
/* Official ranks can contain a movement marker such as "86▲8" or "31▼2".
   Parse only the leading rank; Number("86▲8") is NaN and used to blank slides. */
function jgsaRank(v){const m=String(v??'').replace(/,/g,'').match(/^\s*(\d+(?:\.\d+)?)/);return m?Number(m[1]):NaN;}

(function(){
  const live=window.JGSA3_LIVE||{}, monitor=window.JGSA3_WORK_MONITOR||{},scope=document.body.dataset.pptScope||'COMBINED';
  if(!live.verified||live.block?.rows?.length!==8){return;}
  const money=v=>Number(v||0).toLocaleString('en-IN',{maximumFractionDigits:0});
  const esc=v=>String(v??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const table=(headers,rows)=>'<table style="width:100%;border-collapse:collapse;font-size:15px"><thead><tr>'+headers.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(x=>'<td style="border:1px solid #9ab;padding:5px">'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
  const blocks=live.block||{}, hs=blocks.headers||[], raw=blocks.rows||[];
  const ix=p=>hs.findIndex(x=>p.test(String(x)));
  const bi=ix(/block|janpad|जनपद|ब्लॉक/i), ri=ix(/rank|रैंक/i), si=ix(/score|marks|अंक|स्कोर/i);
  let ranked=[];
  if(live.verified&&bi>=0&&ri>=0&&si>=0) ranked=raw.map(r=>({name:jgsaBlockLabel(r[bi]),rank:jgsaRank(r[ri]),score:r[si]})).filter(x=>x.name&&Number.isFinite(x.rank));
  const district=jgsaDistrict;
  if(ranked.length){
    ranked.sort((a,b)=>JGSA_ASC?b.rank-a.rank:a.rank-b.rank);
    rankSlides.innerHTML=table(['जिला','जनपद','Rank','Official Score'],ranked.map(x=>[district(x.name),esc(x.name),x.rank,esc(x.score)]));
    const parts=[];
    (scope==='COMBINED'?['SATNA','MAIHAR','TOTAL']:[scope]).forEach(d=>{
      const a=(d==='TOTAL'?ranked:ranked.filter(x=>district(x.name)===d));
      const top=a.slice(0,5),bottom=a.slice(-5).reverse();
      parts.push('<h2>'+d+'</h2>'+table(['भाग','जनपद','Rank','Official Score'],top.map(x=>['Top‑5',esc(x.name),x.rank,esc(x.score)]).concat(bottom.map(x=>['Bottom‑5',esc(x.name),x.rank,esc(x.score)]))));
    });
    topBottomSlides.innerHTML=parts.join('');
  }
  if(!JGSA_LIVE_COMPLETE){engineerScore.textContent='695 GP का verified snapshot उपलब्ध नहीं; उपयंत्री ranking रोक दी गई है।';currentFinancial.textContent='Official work detail refresh प्रतीक्षित है।';engineerFinancial.textContent='Official work detail refresh प्रतीक्षित है।';return;}
  const rows=jgsaOfficialRows(monitor).filter(r=>r.list==='CURRENT_JGSA3');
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
    if(scope!=='COMBINED')return '<h2>'+scope+'</h2>'+table(H,list.filter(r=>r[0]===scope));
    return '<h2>Satna</h2>'+table(H,list.filter(r=>r[0]==='SATNA'))+
      '<h2>Maihar</h2>'+table(H,list.filter(r=>r[0]==='MAIHAR'))+
      '<h2>Satna + Maihar Total</h2>'+table(H,total);
  }
  currentFinancial.innerHTML=rows.length?three(r=>r.list==='CURRENT_JGSA3'):'Official JGSA 3.0 New Works snapshot उपलब्ध नहीं; राशि शून्य नहीं मानी गई।';
  const detailed=summary(r=>r.list==='CURRENT_JGSA3',r=>r.district+' — '+r.janpad+' — '+r.engineer+' — '+r.workType).sort((a,b)=>Number(b[1])-Number(a[1])).slice(0,35);
  engineerFinancial.innerHTML=rows.length?table(H,detailed):'Official JGSA 3.0 work detail उपलब्ध नहीं।';engineerFinancial.innerHTML+='<p>Official Marks केवल official ranking source में उपलब्ध होने पर भरे जाएंगे; कोई अनुमान नहीं।</p>';
  const gp=live.gp||{},gh=gp.headers||[],gr=gp.rows||[],gix=p=>gh.findIndex(x=>p.test(String(x)));
  const gpi=gix(/gp|panchayat|ग्राम पंचायत|पंचायत/i),gsi=gix(/^score$|^marks$|स्कोर|कुल अंक/i),
    gbu=gix(/budget utilisation|बजट/i),gnw=gix(/new works|नए कार्य/i),gmwc=gix(/recharge.*mwc|एमडब्ल्यूसी/i),
    gsvs=gix(/recharge.*svs|एसवीएस/i),gpre=gix(/pre-abhiyaan|pre-abhiyan|पूर्व.*अभियान/i);
  const gpMetrics=new Map;
  if(gpi>=0&&gsi>=0)gr.forEach(r=>{const p=jgsaGpLabel(r[gpi]),key=[p.janpad,p.gp].join('|||'),val=i=>i>=0&&Number.isFinite(Number(r[i]))?Number(r[i]):0;if(p.gp&&p.janpad)gpMetrics.set(key,{score:val(gsi),budget:val(gbu),newWorks:val(gnw),mwc:val(gmwc),svs:val(gsvs),pre:val(gpre)})});
  const em=new Map;((window.JGSA_ENGINEER_CLUSTER_MAP||{}).rows||[]).forEach(r=>{const p=jgsaNorm(r.panchayat),e=String(r.engineer||'Unmapped'),j=jgsaBlockLabel(r.janpad),d=jgsaDistrict(j),metric=gpMetrics.get([j,p].join('|||')),k=[d,j,e].join('|||');if(!metric)return;if(!em.has(k))em.set(k,{district:d,janpad:j,e,gps:new Map});em.get(k).gps.set(p,metric)});
  const avg=(a,k)=>a.length?a.reduce((q,v)=>q+v[k],0)/a.length:0;
  const officialTie=(a,b)=>(b.s-a.s)||(b.budget-a.budget)||(b.pre-a.pre)||String(a.e).localeCompare(String(b.e),'hi');
  const er=[...em.values()].map(x=>{const a=[...x.gps.values()];return{district:x.district,janpad:x.janpad,e:x.e,n:a.length,s:avg(a,'score'),budget:avg(a,'budget'),newWorks:avg(a,'newWorks'),mwc:avg(a,'mwc'),svs:avg(a,'svs'),pre:avg(a,'pre')}}).sort(officialTie).map((x,i)=>({...x,rank:i+1}));
  const grade=s=>s>=85?'A+':s>=80?'A':s>=70?'B':s>=60?'C':'D';
  const orderLabel=JGSA_ASC?'Score Ascending':'Score Descending',janpadOrder=JGSA_JANPADS.filter(j=>er.some(x=>x.janpad===j)&&(JGSA_JANPAD_FILTER==='ALL'||JGSA_JANPAD_FILTER===j));
  const pages=[];
  janpadOrder.forEach(j=>{const ranked=[...er.filter(x=>x.janpad===j)].sort(officialTie).map((x,i)=>({...x,janpadRank:i+1})),display=JGSA_ASC?[...ranked].reverse():ranked;for(let i=0;i<display.length;i+=10){const chunk=display.slice(i,i+10),scoreRows=chunk.map(x=>[x.janpadRank,esc(x.e),x.n,x.budget.toFixed(2),x.newWorks.toFixed(2),x.mwc.toFixed(2),x.svs.toFixed(2),x.pre.toFixed(2),'<b>'+x.s.toFixed(2)+'</b>',grade(x.s)]);pages.push({j,page:i/10+1,rows:scoreRows})}});
  if(pages.length){
    const parameterTable=p=>'<div class="parameter-ranking">'+table(['Rank','उपयंत्री','Official GP','Budget','New Works','MWC','SVS','Pre-Abhiyan','कुल Score','Grade'],p.rows)+'</div>';
    const first=pages[0],base=engineerScore.closest('.slide');base.dataset.module='se-parameters';base.querySelector('h1').textContent=first.j+' जनपद — उपयंत्री Ranking ('+orderLabel+')'+(first.page>1?' — '+first.page:'');engineerScore.className='card';engineerScore.innerHTML=parameterTable(first);
    let slideAnchor=base;
    for(let i=1;i<pages.length;i++){const p=pages[i],more=document.createElement('section');more.className='slide';more.dataset.module='se-parameters';more.innerHTML='<h1>'+p.j+' जनपद — उपयंत्री Ranking ('+orderLabel+')'+(p.page>1?' — '+p.page:'')+'</h1><div class="card">'+parameterTable(p)+'</div><p class="source">जनपद Rank = mapped GP के official पाँचों JGSA 3.0 parameter marks का औसत; कुल Score official GP composite score का औसत।</p>';slideAnchor.after(more);slideAnchor=more;}
  }else engineerScore.textContent='Official GP score और Panchayat–Engineer mapping उपलब्ध नहीं है; कोई अनुमानित उपयंत्री score नहीं बनाया गया।';
  const tb=er.slice(0,5).map(x=>['Top‑5',x.rank,esc(x.district),esc(x.janpad),esc(x.e),x.n,x.s.toFixed(2)]).concat(er.slice(-5).reverse().map(x=>['Bottom‑5',x.rank,esc(x.district),esc(x.janpad),esc(x.e),x.n,x.s.toFixed(2)]));
  const sec=document.createElement('section');sec.className='slide';sec.innerHTML='<h1>Top‑5 एवं Bottom‑5 उपयंत्री</h1><div class="card">'+table(['भाग','Rank','जिला','जनपद','उपयंत्री','Official-score वाले GP','Score'],tb)+'</div><p class="source">Score = mapped GP के official JGSA 3.0 composite score का average; कोई अनुमान नहीं।</p>';document.body.insertBefore(sec,document.currentScript);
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

/* Cluster-wise and GP-wise Sub Engineer ranking slides. */
(function(){
 const live=window.JGSA3_LIVE||{},map=(window.JGSA_ENGINEER_CLUSTER_MAP||{}).rows||[],gp=live.gp||{},h=gp.headers||[],raw=gp.rows||[];
 if(!JGSA_LIVE_COMPLETE)return;
 const esc=v=>String(v??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])),norm=v=>String(v??'').trim().toUpperCase(),ix=re=>h.findIndex(x=>re.test(String(x)));
 const ni=ix(/gp|panchayat|ग्राम पंचायत|पंचायत/i),ri=ix(/rank|रैंक/i),ci0=ix(/composite|total score|कुल अंक|समग्र/i),ci=ci0>=0?ci0:ix(/^score$|^marks$|स्कोर/i);
 if(!live.verified||ni<0||ci<0||!map.length)return;
 const scores=new Map(raw.map(r=>[jgsaGpLabel(r[ni]).gp,{score:Number(r[ci]),rank:ri>=0?jgsaRank(r[ri]):null}]).filter(x=>x[0]&&Number.isFinite(x[1].score)));
 const rows=map.map(r=>{const s=scores.get(norm(r.panchayat));return s?{district:norm(r.district),janpad:norm(r.janpad),cluster:r.cluster,engineer:String(r.engineer||'Unmapped'),gp:r.panchayat,score:s.score,gpRank:s.rank}:null}).filter(Boolean);
 const grade=s=>s>=85?'A+':s>=80?'A':s>=70?'B':s>=60?'C':'D',table=(head,body)=>'<table><thead><tr>'+head.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+body.map(r=>'<tr>'+r.map((x,i)=>'<td'+(i===0||typeof x==='number'?' style="font-size:17px;font-weight:900"':'')+'>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>',add=(title,html,note,module)=>{const s=document.createElement('section');s.className='slide';s.dataset.module=module||'';s.innerHTML='<h1>'+esc(title)+'</h1><div class="card">'+html+'</div><p class="source">'+esc(note)+'</p>';document.body.insertBefore(s,document.currentScript)};
 const cm=new Map;for(const r of rows){const k=[r.district,r.janpad,r.cluster,r.engineer].join('|||'),x=cm.get(k)||{...r,scores:[]};x.scores.push(r.score);cm.set(k,x)}
 const clusterRanked=[...cm.values()].map(x=>({...x,count:x.scores.length,avg:x.scores.reduce((a,b)=>a+b,0)/x.scores.length})).sort((a,b)=>b.avg-a.avg).map((x,i)=>({...x,rank:i+1}));
 const clusters=JGSA_ASC?[...clusterRanked].reverse():clusterRanked;
 for(let i=0;i<clusters.length;i+=12){const a=clusters.slice(i,i+12);add('Cluster-wise उपयंत्री Ranking '+(i/12+1),table(['Rank','जिला','जनपद','Cluster','उपयंत्री','Scored GP','Composite Score','Grade'],a.map(x=>[x.rank,esc(x.district),esc(x.janpad),esc(x.cluster),esc(x.engineer),x.count,x.avg.toFixed(2),grade(x.avg)])),'Score = Cluster के mapped GPs का official composite-score average','se-cluster');}
 const gpRanked=rows.sort((a,b)=>b.score-a.score).map((x,i)=>({...x,rank:i+1}));
 const ranked=JGSA_ASC?[...gpRanked].reverse():gpRanked;
 for(let i=0;i<ranked.length;i+=14){const a=ranked.slice(i,i+14);add('GP-wise उपयंत्री Ranking '+(i/14+1),table(['Rank','जिला','जनपद','Cluster','उपयंत्री','GP','Official GP Rank','Score','Grade'],a.map(x=>[x.rank,esc(x.district),esc(x.janpad),esc(x.cluster),esc(x.engineer),esc(x.gp),Number.isFinite(x.gpRank)?x.gpRank:'—',x.score.toFixed(2),grade(x.score)])),'Official JGSA 3.0 GP composite score; कोई अनुमान नहीं','se-gp');}
})();

/* Complete official JGSA 3.0 PPT sections.  Values come only from the two
   verified data objects loaded above; no score or financial value is inferred. */
(function(){
 const live=window.JGSA3_LIVE||{}, mon=window.JGSA3_WORK_MONITOR||{}, rows=jgsaOfficialRows(mon).filter(r=>r.list==='CURRENT_JGSA3'),scope=document.body.dataset.pptScope||'COMBINED';
 if(!JGSA_LIVE_COMPLETE)return;
 const esc=v=>String(v??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 const num=v=>Number(v||0), money=v=>num(v).toLocaleString('en-IN',{maximumFractionDigits:0});
 const table=(h,rr)=>'<div class="table-wrap"><table><thead><tr>'+h.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+rr.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 const insert=(title,html,note)=>{const s=document.createElement('section');s.className='slide';s.innerHTML='<h1>'+esc(title)+'</h1><div class="card">'+html+'</div>'+(note?'<p class="source">'+esc(note)+'</p>':'');document.body.insertBefore(s,document.currentScript);return s};
 const aggregate=(filter,key)=>{const m=new Map;rows.filter(filter).forEach(r=>{const k=key(r),x=m.get(k)||{works:0,approved:0,ongoing:0,completed:0,physical:0,ws:0,ms:0,s:0,bw:0,bm:0,b:0};x.works++;let st=String(r.status||'').toUpperCase();if(st.includes('PHYS'))x.physical++;else if(st.includes('COMPLETE'))x.completed++;else if(st.includes('ONGOING'))x.ongoing++;else x.approved++;x.ws+=num(r.wageSanction);x.ms+=num(r.materialSanction);x.s+=num(r.sanction);x.bw+=num(r.bookedWage);x.bm+=num(r.bookedMaterial);x.b+=num(r.booked);m.set(k,x)});return [...m].map(([k,x])=>({k,...x,p:x.s?100*x.b/x.s:0,rem:Math.max(0,x.s-x.b)}))};
 const financeRows=a=>a.map(x=>[esc(x.k),x.works,x.approved,x.ongoing,x.completed,x.physical,money(x.ws),money(x.ms),money(x.s),money(x.bw),money(x.bm),money(x.b),x.p.toFixed(2)+'%',money(x.rem)]);
 const FH=['समूह','कार्य','Approved','Ongoing','Completed','Phy. Completed','Wage Sanction','Material Sanction','Total Sanction','Booked Wage','Booked Material','Total Booked','Exp %','Remaining'];
 if(rows.length){
  const districts=aggregate(()=>true,r=>r.district).sort((a,b)=>a.k.localeCompare(b.k));
  const grand=aggregate(()=>true,()=> scope==='COMBINED'?'SATNA + MAIHAR TOTAL':'जिला '+scope+' TOTAL');
  insert('जिलावार JGSA 3.0 कार्य एवं वित्तीय स्थिति',table(FH,financeRows(districts.concat(grand))),'Official current JGSA 3.0 work-detail: '+(mon.officialDate||'source date unavailable'));
  const janpads=aggregate(()=>true,r=>r.district+' — '+r.janpad).sort((a,b)=>a.k.localeCompare(b.k));
  insert('जनपदवार कार्य एवं वित्तीय स्थिति',table(FH,financeRows(janpads)),'सतना 5 जनपद, मैहर 3 जनपद');
  const wt=aggregate(()=>true,r=>r.district+' — '+r.janpad+' — '+r.workType).sort((a,b)=>a.k.localeCompare(b.k));
  for(let i=0;i<wt.length;i+=12)insert('जनपद एवं कार्य प्रकार सारांश '+(i/12+1),table(FH,financeRows(wt.slice(i,i+12))),'Official work type and financial breakup');
  const eng=aggregate(()=>true,r=>r.district+' — '+r.janpad+' — '+r.engineer).sort((a,b)=>a.k.localeCompare(b.k));
  for(let i=0;i<eng.length;i+=12)insert('उपयंत्रीवार कार्य एवं वित्तीय स्थिति '+(i/12+1),table(FH,financeRows(eng.slice(i,i+12))),'Official work-detail totals; score अलग official GP ranking mapping से');
 }
 const block=live.block||{},bh=block.headers||[],br=block.rows||[],find=(h,re)=>h.findIndex(x=>re.test(String(x))),bni=find(bh,/block|janpad|जनपद|ब्लॉक/i),bri=find(bh,/rank|रैंक/i),bsi=find(bh,/score|marks|अंक|स्कोर/i);
 const district=jgsaDistrict;
 if(live.verified&&bni>=0&&bri>=0&&bsi>=0){
  const a=br.map(r=>({n:jgsaBlockLabel(r[bni]),rank:jgsaRank(r[bri]),score:num(r[bsi])})).filter(x=>x.n&&Number.isFinite(x.rank)).sort((x,y)=>x.rank-y.rank);
  for(const d of (scope==='COMBINED'?['SATNA','MAIHAR','TOTAL']:[scope])){const z=d==='TOTAL'?a:a.filter(x=>district(x.n)===d),out=z.slice(0,5).map(x=>['Top-5',esc(x.n),x.rank,x.score.toFixed(2)]).concat(z.slice(-5).reverse().map(x=>['Bottom-5',esc(x.n),x.rank,x.score.toFixed(2)]));insert(d+' जनपद Top-5 एवं Bottom-5',table(['भाग','जनपद','Official Rank','Official Score'],out),'Official JGSA 3.0 block ranking');}
 }
 const gp=live.gp||{},gh=gp.headers||[],gr=gp.rows||[],gni=find(gh,/gp|panchayat|ग्राम पंचायत|पंचायत/i),gri=find(gh,/rank|रैंक/i),gsi=find(gh,/score|marks|अंक|स्कोर/i),gbi=find(gh,/block|janpad|जनपद|ब्लॉक/i);
 if(live.verified&&gni>=0&&gsi>=0){
  const ga=gr.map(r=>{const p=jgsaGpLabel(r[gni]);return{n:p.gp,j:p.janpad||(gbi>=0?jgsaBlockLabel(r[gbi]):''),rank:gri>=0?jgsaRank(r[gri]):0,score:num(r[gsi])}}).filter(x=>x.n&&Number.isFinite(x.score));
  for(const d of (scope==='COMBINED'?['SATNA','MAIHAR']:[scope])){const z=ga.filter(x=>district(x.j)===d).sort((x,y)=>y.score-x.score),out=z.slice(0,5).map(x=>['Top-5',esc(x.j),esc(x.n),x.rank||'—',x.score.toFixed(2)]).concat(z.slice(-5).reverse().map(x=>['Bottom-5',esc(x.j),esc(x.n),x.rank||'—',x.score.toFixed(2)]));insert(d+' ग्राम पंचायत Top-5 एवं Bottom-5',table(['भाग','जनपद','ग्राम पंचायत','Rank','Score'],out),'Official GP composite score');}
 }
})();

/* Official JGSA 3.0 Pre-Abhiyan/Old works: never inferred from MIS names. */
(function(){
 const mon=window.JGSA3_WORK_MONITOR||{},rows=jgsaOfficialRows(mon).filter(r=>r.list==='PRE_ABHIYAN'&&r.officialSource==='JGSA3_WORK_MONITOR');
 if(!JGSA_LIVE_COMPLETE)return;
 if(!rows.length)return;
 const esc=v=>String(v??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])),num=v=>Number(v||0),money=v=>num(v).toLocaleString('en-IN',{maximumFractionDigits:0});
 const groups=new Map;for(const r of rows){const k=r.district+' — '+r.janpad,x=groups.get(k)||{n:0,s:0,b:0,o:0,c:0,p:0};x.n++;x.s+=num(r.sanction);x.b+=num(r.booked);const st=String(r.status||'').toUpperCase();if(st.includes('PHYS'))x.p++;else if(st.includes('COMPLETE'))x.c++;else x.o++;groups.set(k,x)}
 const rr=[...groups].map(([k,x])=>[esc(k),x.n,x.o,x.c,x.p,money(x.s),money(x.b),(x.s?100*x.b/x.s:0).toFixed(2)+'%',money(Math.max(0,x.s-x.b))]);
 const table='<table><thead><tr>'+['जिला — जनपद','Old Work','Ongoing','Completed','Phy. Completed','Sanction','Booked','Exp %','Remaining'].map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rr.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
 const s=document.createElement('section');s.className='slide';s.dataset.module='official-old-work';s.innerHTML='<h1>Official JGSA 3.0 Pre-Abhiyan / Old Work स्थिति</h1><div class="card">'+table+'</div><p class="source">स्रोत: Official JGSA 3.0 Work Monitor का स्पष्ट Pre-Abhiyan group • JGSA 2.0 और अनुमानित MIS rows शामिल नहीं हैं।</p>';document.body.insertBefore(s,document.currentScript);
})();

