setTimeout(function(){
 const D=window.JGSA3_WORK_MONITOR||{},L=window.JGSA3_LIVE||{},ALL=Array.isArray(D.rows)?D.rows.filter(r=>r.officialSource==='JGSA3_WORK_MONITOR'):[],R=ALL.filter(r=>r.list==='CURRENT_JGSA3'),OLD=ALL.filter(r=>r.list==='PRE_ABHIYAN');
 const main=document.querySelector('main.wrap'),num=x=>Number(x||0),fmt=x=>num(x).toLocaleString('en-IN',{maximumFractionDigits:2});
 const esc=x=>String(x??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 function panel(title,headers,rows){
  const s=document.createElement('section');s.className='panel';
  s.innerHTML='<h2>'+esc(title)+'</h2><table><thead><tr>'+headers.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+
   (rows.length?rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join(''):'<tr><td colspan="'+headers.length+'">Official verified data unavailable</td></tr>')+
   '</tbody></table>';main.appendChild(s);
 }
 function sums(rows){return rows.reduce((a,r)=>(a.c++,a.s+=num(r.sanction),a.ws+=num(r.wageSanction),a.ms+=num(r.materialSanction),a.bw+=num(r.bookedWage),a.bm+=num(r.bookedMaterial),a.b+=num(r.booked),a),{c:0,s:0,ws:0,ms:0,bw:0,bm:0,b:0})}
 function financial(label,a){return[label,fmt(a.c),fmt(a.ws),fmt(a.ms),fmt(a.s),fmt(a.bw),fmt(a.bm),fmt(a.b),(a.s?100*a.b/a.s:0).toFixed(2)+'%',fmt(Math.max(0,a.s-a.b))]}
 const sat=R.filter(r=>r.district==='SATNA'),mai=R.filter(r=>r.district==='MAIHAR');
 panel('जिलावार एवं संयुक्त Total',['जिला','कार्य','Wage Sanction','Material Sanction','Total Sanction','Booked Wage','Booked Material','Total Booked','Exp %','Remaining'],
  [financial('SATNA — 5 जनपद',sums(sat)),financial('MAIHAR — 3 जनपद',sums(mai)),financial('SATNA + MAIHAR — 8 जनपद',sums(R))]);
 function rankRows(){
  const b=L.block||{},h=b.headers||[],rows=b.rows||[],ix=p=>h.findIndex(x=>p.test(String(x))),ni=ix(/block|janpad/i),ri=ix(/rank/i),si=ix(/score|marks/i);
  if(!L.verified||ni<0||ri<0||si<0)return[];return rows.map(x=>[esc(x[ni]),esc(x[ri]),esc(x[si])]).filter(x=>x[0]).sort((a,b)=>num(a[1])-num(b[1]));
 }
 const officialJanpad=rankRows();
 if(OLD.length){
  const byDistrict=['SATNA','MAIHAR'].map(d=>financial(d+' — Official Pre-Abhiyan/Old',sums(OLD.filter(r=>r.district===d))));
  panel('Official JGSA 3.0 Pre-Abhiyan / Old Work',['जिला/समूह','कार्य','Wage Sanction','Material Sanction','Total Sanction','Booked Wage','Booked Material','Total Booked','Exp %','Remaining'],byDistrict.concat([financial('SATNA + MAIHAR — Old Total',sums(OLD))]));
 }
 panel('जनपद Official Ranking एवं Score',['जनपद','Official Rank','Official Score'],officialJanpad);
 if(officialJanpad.length){
  const maihar=new Set(['AMARPATAN','MAIHAR','RAMNAGAR']),groups={SATNA:[],MAIHAR:[]};
  officialJanpad.forEach(x=>groups[maihar.has(String(x[0]).toUpperCase())?'MAIHAR':'SATNA'].push(num(x[2])));
  const avg=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:0,ds=[{n:'SATNA',s:avg(groups.SATNA)},{n:'MAIHAR',s:avg(groups.MAIHAR)}].sort((a,b)=>b.s-a.s);
  panel('जिला Ranking/Score — official Janpad score average',['District Rank','जिला','Score'],ds.map((x,i)=>[i+1,x.n,x.s.toFixed(2)]).concat([['—','SATNA + MAIHAR संयुक्त',avg(ds.map(x=>x.s)).toFixed(2)]]));
 }
 function engineerRows(){
  const g=L.gp||{},h=g.headers||[],rows=g.rows||[],ix=p=>h.findIndex(x=>p.test(String(x))),gi=ix(/gp|panchayat/i),si=ix(/score|marks/i);
  if(!L.verified||gi<0||si<0)return[];const score=new Map(rows.map(x=>[String(x[gi]||'').trim().toUpperCase(),num(x[si])]).filter(x=>x[0]&&Number.isFinite(x[1]))),map=new Map;
  R.forEach(r=>{const gp=String(r.panchayat||'').trim().toUpperCase(),eng=String(r.engineer||'Unmapped');if(!gp||!score.has(gp))return;if(!map.has(eng))map.set(eng,new Map);map.get(eng).set(gp,score.get(gp))});
  return[...map].map(([eng,gps])=>{const a=[...gps.values()];return{eng,gps:a.length,score:a.reduce((s,x)=>s+x,0)/a.length}}).sort((a,b)=>b.score-a.score).map((x,i)=>[i+1,esc(x.eng),x.gps,x.score.toFixed(2)]);
 }
 const engineers=engineerRows();
 panel('उपयंत्री Ranking एवं Score — mapped official GP score average',['Rank','उपयंत्री','Official-score वाले GP','Score'],engineers);
 const top5=engineers.slice(0,5).map(x=>['Top‑5'].concat(x));
 const bottom5=engineers.slice(-5).reverse().map(x=>['Bottom‑5'].concat(x));
 panel('Top‑5 एवं Bottom‑5 उपयंत्री — Official GP Score Average',['भाग','Rank','उपयंत्री','Official-score वाले GP','Score'],top5.concat(bottom5));
},0);

/* Janpad × Sub Engineer × Work Type ranking using only official JGSA 3.0 GP
   parameter scores.  Financial values stay sourced from official work detail. */
setTimeout(function(){
 const D=window.JGSA3_WORK_MONITOR||{},L=window.JGSA3_LIVE||{},works=(Array.isArray(D.rows)?D.rows:[]).filter(r=>r.officialSource==='JGSA3_WORK_MONITOR'&&r.list==='CURRENT_JGSA3'),gp=L.gp||{},h=gp.headers||[],raw=gp.rows||[];
 const main=document.querySelector('main.wrap'),num=x=>Number(x||0),esc=x=>String(x??'').replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c])),norm=x=>String(x??'').trim().toUpperCase();
 const ix=re=>h.findIndex(x=>re.test(String(x))),gpi=ix(/gram panchayat|^gp$|पंचायत/i),scorei=ix(/^score$|composite|समग्र/i);
 const parameterIndexes=h.map((name,i)=>({name:String(name).replace(/\s*▸\s*/g,''),i})).filter(x=>/Budget Utilisation|New Works|Recharge \(MWC\)|Recharge \(SVS\)|Pre-Abhiyan Works/i.test(x.name));
 function panel(title,headers,rows,note){const s=document.createElement('section');s.className='panel';s.innerHTML='<h2>'+esc(title)+'</h2>'+(note?'<div class="meta">'+esc(note)+'</div>':'')+'<table><thead><tr>'+headers.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+(rows.length?rows.map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join(''):'<tr><td colspan="'+headers.length+'">आज का official GP parameter score या work mapping उपलब्ध नहीं है।</td></tr>')+'</tbody></table>';main.appendChild(s)}
 if(!L.verified||gpi<0||scorei<0){panel('JGSA 3.0 Parameter-wise Ranking',['स्थिति'],[],'Blank या अनुमानित score प्रकाशित नहीं किया गया');return}
 const scoreMap=new Map(raw.map(r=>[norm(r[gpi]),{composite:num(r[scorei]),params:parameterIndexes.map(x=>num(r[x.i]))}]).filter(x=>x[0]&&Number.isFinite(x[1].composite)));
 function aggregate(keyFn){const map=new Map;for(const r of works){const sc=scoreMap.get(norm(r.panchayat));if(!sc)continue;const key=keyFn(r),x=map.get(key)||{district:r.district||'',janpad:r.janpad||'',engineer:r.engineer||'Unmapped',workType:r.workType||r.category||'Unmapped',gps:new Map,works:0,sanction:0,booked:0};x.gps.set(norm(r.panchayat),sc);x.works++;x.sanction+=num(r.sanction);x.booked+=num(r.booked);map.set(key,x)}return[...map.values()].map(x=>{const a=[...x.gps.values()],avg=f=>a.length?a.reduce((s,v)=>s+f(v),0)/a.length:0;return{...x,gpCount:a.length,composite:avg(v=>v.composite),params:parameterIndexes.map((_,i)=>avg(v=>v.params[i]))}}).sort((a,b)=>b.composite-a.composite).map((x,i)=>({...x,rank:i+1}))}
 const pheads=parameterIndexes.map(x=>x.name),fmt=x=>num(x).toLocaleString('en-IN',{maximumFractionDigits:2}),grade=x=>x>=85?'A+':x>=80?'A':x>=70?'B':x>=60?'C':'D';
 const eng=aggregate(r=>[r.district,r.janpad,r.engineer].join('|||'));
 panel('जनपद × उपयंत्री JGSA 3.0 Parameter-wise Ranking',['Rank','जिला','जनपद','उपयंत्री','Scored GP'].concat(pheads,['Composite','Grade']),eng.map(x=>[x.rank,esc(x.district),esc(x.janpad),esc(x.engineer),x.gpCount].concat(x.params.map(v=>v.toFixed(2)),[x.composite.toFixed(2),grade(x.composite)])),'हर parameter और composite score mapped GPs के official JGSA 3.0 score का average है');
 const type=aggregate(r=>[r.district,r.janpad,r.engineer,r.workType||r.category].join('|||'));
 const heads=['Rank','जिला','जनपद','उपयंत्री','Work Type','कार्य','Scored GP'].concat(pheads,['Composite','Sanction','Booked','Exp %','Remaining']);
 const rows=type.map(x=>[x.rank,esc(x.district),esc(x.janpad),esc(x.engineer),esc(x.workType),x.works,x.gpCount].concat(x.params.map(v=>v.toFixed(2)),[x.composite.toFixed(2),fmt(x.sanction),fmt(x.booked),(x.sanction?100*x.booked/x.sanction:0).toFixed(2)+'%',fmt(Math.max(0,x.sanction-x.booked))]));
 for(let i=0;i<rows.length;i+=40)panel('Work Type × जनपद × उपयंत्री Parameter Ranking '+(i/40+1),heads,rows.slice(i,i+40),'Rank official mapped GP composite score पर है; financial values official work-detail से हैं');
},0);
