setTimeout(function(){
 const D=window.JGSA3_WORK_MONITOR||{},L=window.JGSA3_LIVE||{},R=Array.isArray(D.rows)?D.rows:[];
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
