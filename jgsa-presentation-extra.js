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
  oldFinancial.innerHTML=three(r=>r.list==='PRE_ABHIYAN');
  const detailed=summary(()=>true,r=>r.district+' — '+r.janpad+' — '+r.engineer+' — '+r.workType).sort((a,b)=>Number(b[1])-Number(a[1])).slice(0,35);
  engineerFinancial.innerHTML=table(H,detailed)+'<p>Official Marks केवल official ranking source में उपलब्ध होने पर भरे जाएंगे; कोई अनुमान नहीं।</p>';
})();
