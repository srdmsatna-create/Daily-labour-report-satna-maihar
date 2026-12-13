(function(){
const mergedCategory=t=>['IAY Houses','PMAY G','PMAY-G'].includes(String(t).trim())?'PMAY-G':t;
const title='उपयंत्री/सेक्टरवार कार्य-श्रेणीवार — प्रगतिरत कार्य, MR जारी कार्य एवं संलग्न श्रमिक';
let box;
let columnSort=null;
let moduleJanpad='ALL';
const lowLabourGP=g=>g.counts.slice(1,6).reduce((a,b)=>a+b,0);
const lowLabourPercentage=g=>g.workingGP>0?lowLabourGP(g)*100/g.workingGP:null;
const mrPercentage=g=>!g.issuedMissing&&g.ongoing>0?g.issuedTotal*100/g.ongoing:null;
function draw(){
 if(!box){box=document.createElement('section');box.id='gpLabourMusterModule';box.style.cssText='margin:16px 0;padding:16px;border:2px solid #14588c;border-radius:12px;background:#fff;color:#102b46';document.getElementById('reportTable').parentElement.insertAdjacentElement('afterend',box);}
 let topPrint=document.getElementById('gpModuleTopPrint');
 if(!topPrint&&document.getElementById('printBtn')){
  topPrint=document.createElement('button');topPrint.id='gpModuleTopPrint';topPrint.textContent='कार्य-श्रेणी Print / PDF';
  topPrint.className=document.getElementById('printBtn').className;
  document.getElementById('printBtn').insertAdjacentElement('afterend',topPrint);
  topPrint.onclick=()=>document.getElementById('gpLabourMusterPrint')?.click();
 }
 box.hidden=view!=='official';if(topPrint)topPrint.hidden=box.hidden;if(box.hidden)return;
 const live=window.GP_WORK_TYPE_MUSTER_REPORT;
 const today=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',day:'2-digit',month:'2-digit',year:'numeric'}).format(new Date()).replaceAll('/','-');
 const actual=new Map();for(const r of live?.rows||[]){const j=normJanpad(r.janpad);if(!actual.has(j))actual.set(j,{labour:0,works:0,gps:0});const a=actual.get(j);a.labour+=Number(r.labour);a.works+=Number(r.detailWorks??r.worksMR);a.gps++;}
 const mismatch=(official||[]).filter(r=>{const a=actual.get(normJanpad(r.janpad));return !a||a.labour!==Number(r.labourAll)||a.gps!==Number(r.totalGP);});
 const expectedGps={AMARPATAN:75,MAIHAR:115,RAMNAGAR:55,MAJHGAWAN:96,NAGOD:94,'RAMPUR BAGHELAN':97,SATNA:93,UNCHAHARA:70};
 const coverageMissing=Object.entries(expectedGps).filter(([j,n])=>(actual.get(j)?.gps||0)!==n).map(([j])=>j);
 const parentDate=String(autoMeta?.sourceDates?.RepDay||'').replaceAll('/','-');
 const sameDayParent=parentDate===String(live?.date||'').replaceAll('/','-');
 const parentMismatch=sameDayParent?mismatch:[];
 const pending=[...new Set([...coverageMissing,...parentMismatch.map(r=>normJanpad(r.janpad))])];
 const verifiedToday=!!live&&live.gpProgressVerified===true&&live.date===today&&Array.isArray(live.rows)&&live.rows.length===695&&coverageMissing.length===0;
 const staleWarning=(!verifiedToday||parentMismatch.length)?'<p style="border:2px solid #b91c1c;background:#fff1f2;color:#991b1b;padding:12px;font-weight:900">अंतिम verified GP / कार्य-प्रकार डेटा की तिथि: '+esc(live?.date||'अनुपलब्ध')+'। '+(live?.date===today?'आज के विस्तृत source का सत्यापन अधूरा है।':'Protected portal से आज का source उपलब्ध नहीं हुआ; इसे आज का डेटा न माना जाए।')+' जनपद मिलान लंबित: '+esc(pending.join(', ')||'विस्तृत स्रोत')+'।</p>':'';if(!live||!Array.isArray(live.rows)||!live.rows.length){box.innerHTML='<h2>'+title+'</h2>'+staleWarning;return;}
 const sourceData=live&&Array.isArray(live.rows)?filterRows(live.rows):filteredRows();
 const data=sortRows(sourceData.filter(r=>moduleJanpad==='ALL'||normJanpad(r.janpad)===moduleJanpad),'labour',['janpad','panchayat']);
 const date=live?.date||autoMeta?.sourceDates?.RepDay||extractDate(reportTitle)||'तिथि उपलब्ध नहीं';
 const bands=[[0,0,'शून्य'],[1,1,'01'],[2,2,'02'],[3,3,'03'],[4,4,'04'],[5,5,'05'],[6,10,'06 से 10'],[11,20,'11 से 20'],[21,30,'21 से 30'],[31,50,'31 से 50'],[51,100,'51 से 100'],[101,Infinity,'100 से अधिक']];
 const workTypes=[...new Set(['Amrit Sarovar',...(live?.workCategories||[]).map(mergedCategory),...ongoingDetails.map(r=>mergedCategory(r.finalCategory||'Other Works'))])].sort((a,b)=>a.localeCompare(b,'en'));
 if(!workTypes.length)workTypes.push('PMAY-G','Cement Concrete','Gravel Road','Play Field','Farm Pond','Watershed Related Works','Water conservation & recharge','Ek Bagiya','Gap Filling in Plantation','Other Works');
 // Count issued-MR works from column 6 drill-down by work type; do not use muster roll totals.
 const source=window.GP_WORK_TYPE_MUSTER_REPORT;
 const sourceRows=source&&Array.isArray(source.rows)?source.rows:[];
 const gpKey=r=>normJanpad(r.janpad)+'¦'+clean(r.panchayat).toUpperCase().replace(/[^A-Z0-9\u0900-\u097f]/g,'');
 const officialWorkCounts=new Map(sourceRows.map(r=>[gpKey(r),r]));
 const ongoingByGP=new Map(),ongoingTypesByGP=new Map(),seenOngoingCodes=new Set();
 for(const work of ongoingDetails){
  if(!work.code||seenOngoingCodes.has(work.code))continue;
  seenOngoingCodes.add(work.code);
  const k=gpKey(work);ongoingByGP.set(k,(ongoingByGP.get(k)||0)+1);
  if(!ongoingTypesByGP.has(k))ongoingTypesByGP.set(k,{});const types=ongoingTypesByGP.get(k);const type=mergedCategory(work.finalCategory||work.category||'Other Works');types[type]=(types[type]||0)+1;
 }
 const groups=new Map(),seen=new Set();
 for(const r of data){
 const key=normJanpad(r.janpad)+'¦'+clean(r.panchayat).toUpperCase();
 if(seen.has(key))continue;seen.add(key);
 const j=normJanpad(r.janpad);
 const engineer=clean(r.engineer)||'नाम उपलब्ध नहीं',sector=clean(r.cluster)||'सेक्टर उपलब्ध नहीं';
 const groupKey=[j,engineer,sector].join('¦');
 if(!groups.has(groupKey))groups.set(groupKey,{janpad:j,engineer,sector,total:0,ongoing:0,issuedTotal:0,issuedMissing:false,workingGP:0,counts:bands.map(()=>0),missing:0,ongoingCounts:workTypes.map(()=>0),workCounts:workTypes.map(()=>0),workMissing:workTypes.map(()=>false)});
 const g=groups.get(groupKey);g.total++;g.ongoing+=ongoingByGP.get(gpKey(r))||0;
 const workRow=officialWorkCounts.get(gpKey(r));
 const issuedCount=workRow?.detailWorks??workRow?.worksMR;
 if(issuedCount===null||issuedCount===undefined||!Number.isInteger(Number(issuedCount))||Number(issuedCount)<0)g.issuedMissing=true;
 else g.issuedTotal+=Number(issuedCount);
 workTypes.forEach((type,i)=>{
 g.ongoingCounts[i]+=ongoingTypesByGP.get(gpKey(r))?.[type]||0;
 const raw=workRow?.issuedWorks;
 const v=type==='PMAY-G'&&raw?['PMAY-G','PMAY G','IAY Houses'].reduce((sum,k)=>sum+Number(raw[k]??0),0):raw?(raw[type]??0):undefined;
 if(v===null||v===undefined||v===''||!Number.isInteger(Number(v))||Number(v)<0)g.workMissing[i]=true;
 else g.workCounts[i]+=Number(v);
 });
 const n=r.labour===null||r.labour===undefined||clean(r.labour)===''?NaN:Number(r.labour);
 const bi=Number.isInteger(n)&&n>=0?bands.findIndex(b=>n>=b[0]&&n<=b[1]):-1;
 if(bi<0)g.missing++;else {g.counts[bi]++;if(n>0)g.workingGP++;}
 }
 const summary=[...groups.values()].sort((a,b)=>a.janpad.localeCompare(b.janpad,'hi')||a.engineer.localeCompare(b.engineer,'hi')||a.sector.localeCompare(b.sector,'hi'));
 const hasMissing=summary.some(g=>g.missing>0);
 const headers=['जनपद का नाम','उपयंत्री का नाम/सेक्टर का नाम','कुल प्रभार की ग्राम पंचायत','श्रमिक संलग्न GPs',...bands.map(b=>b[2]+' श्रमिक वाली GPs'),'1–5 श्रमिक वाली कुल GPs','1–5 श्रमिक वाली GPs %',...(hasMissing?['श्रमिक डेटा अनुपलब्ध GPs']:[]),...workTypes.flatMap(t=>t==='Amrit Sarovar'?['मस्टर रोल जारी कार्यों की कुल संख्या / कुल प्रगतिरत कार्य','मस्टर रोल जारी %',t]:[t])];
 const sortValues=g=>[g.janpad,g.engineer+' / '+g.sector,g.total,g.workingGP,...g.counts,lowLabourGP(g),lowLabourPercentage(g),...(hasMissing?[g.missing]:[]),...workTypes.flatMap((t,i)=>t==='Amrit Sarovar'?[g.issuedMissing?null:g.issuedTotal,mrPercentage(g),g.workMissing[i]?null:g.workCounts[i]]:[g.workMissing[i]?null:g.workCounts[i]])];
 const compareGroups=(a,b)=>{
  if(!columnSort)return 0;
  const x=sortValues(a)[columnSort.index],y=sortValues(b)[columnSort.index];
  if(x==null||y==null)return x==null?(y==null?0:1):-1;
  const order=typeof x==='number'&&typeof y==='number'?x-y:String(x).localeCompare(String(y),'hi',{numeric:true});
  return columnSort.direction==='asc'?order:-order;
 };
 const columnWidths=headers.map((x,i)=>i===0?180:i===1?260:i===2?76:i===3?76:i<4+bands.length?60:x.includes('मस्टर रोल जारी कार्यों की कुल संख्या')?180:110);
 let table='<table style="width:'+columnWidths.reduce((a,b)=>a+b,0)+'px;table-layout:fixed;border-collapse:collapse"><colgroup>'+columnWidths.map(w=>'<col style="width:'+w+'px">').join('')+'</colgroup><thead><tr>'+headers.map((x,i)=>'<th'+(x==='PMAY-G'?' class="pmay-column"':'')+(i===2?' style="width:60px;min-width:60px;max-width:60px;white-space:normal"':x.includes('मस्टर रोल जारी कार्यों की कुल संख्या')?' style="background:#15803d;color:#fff;font-weight:900"':'')+'>'+'<button type="button" class="gp-mr-sort" data-column="'+i+'" aria-label="'+esc(x)+' — आरोही / अवरोही क्रम" title="आरोही / अवरोही क्रम">'+(i===2?'कुल प्रभार की<br>ग्राम पंचायत':esc(x))+' <span class="gp-mr-sort-arrow">'+(columnSort?.index===i?(columnSort.direction==='asc'?'▲':'▼'):'↕')+'</span></button></th>').join('')+'</tr></thead><tbody>';
 const pair=(g,i)=>{
 const mr=g.workCounts[i],ongoing=g.ongoingCounts[i],missing=g.workMissing[i];
 const value=fmt(mr)+(missing?'*':'')+' / '+fmt(ongoing);
 if(missing)return '<span style="font-weight:900;color:#9a3412" title="'+esc('कम से कम '+fmt(mr)+' कार्यों में MR जारी है। कुछ GP का कार्य-प्रकार विवरण अनुपलब्ध है; यह पूर्ण कुल नहीं है।')+'">'+value+'</span>';
 const gap=Math.max(0,ongoing-mr);
 const cls=ongoing>0&&mr===0?'mr-none':gap>0?'mr-gap':'mr-ok';
 const hint=ongoing>0&&mr===0?'MR जारी नहीं':gap>0?'MR रहित: '+fmt(gap):'';
 return '<span class="'+cls+'" title="'+esc(hint||'MR जारी कार्य / कुल प्रगतिरत कार्य')+'">'+value+'</span>';
 };
 const cells=g=>[g.total,g.workingGP,...g.counts].map(v=>'<td style="font-weight:800;text-align:center">'+fmt(v)+'</td>').join('')+'<td class="low-labour">'+fmt(lowLabourGP(g))+'</td><td class="low-labour">'+(lowLabourPercentage(g)==null?'—':lowLabourPercentage(g).toFixed(2)+'%')+'</td>'+(hasMissing?'<td>'+fmt(g.missing)+'</td>':'')+workTypes.map((type,i)=>(type==='Amrit Sarovar'?'<td style="font-weight:800;text-align:center;white-space:nowrap;color:#15803d;background:#ecfdf5;font-weight:900">'+(g.issuedMissing?'—':fmt(g.issuedTotal))+' / '+fmt(g.ongoing)+'</td><td style="font-weight:900;text-align:center;color:#15803d;background:#ecfdf5">'+(mrPercentage(g)==null?'—':mrPercentage(g).toFixed(2)+'%')+'</td>':'')+'<td'+(type==='PMAY-G'?' class="pmay-column"':'')+' style="font-weight:800;text-align:center">'+pair(g,i)+'</td>').join('');
 const janpadTotals=[];
 const janpads=[...new Set(summary.map(g=>g.janpad))];
 if(columnSort?.index===0)janpads.sort((a,b)=>(columnSort.direction==='asc'?1:-1)*a.localeCompare(b,'hi'));
 for(const janpad of janpads){
 const entries=summary.filter(g=>g.janpad===janpad).sort(compareGroups);
 table+=entries.map(g=>'<tr>'+[g.janpad,g.engineer+' / '+g.sector].map(v=>'<td style="font-weight:800">'+esc(v)+'</td>').join('')+cells(g)+'</tr>').join('');
 const subtotal={total:entries.reduce((s,g)=>s+g.total,0),ongoing:entries.reduce((s,g)=>s+g.ongoing,0),issuedTotal:entries.reduce((s,g)=>s+g.issuedTotal,0),issuedMissing:entries.some(g=>g.issuedMissing),workingGP:entries.reduce((s,g)=>s+g.workingGP,0),counts:bands.map((b,i)=>entries.reduce((s,g)=>s+g.counts[i],0)),missing:entries.reduce((s,g)=>s+g.missing,0),ongoingCounts:workTypes.map((t,i)=>entries.reduce((s,g)=>s+g.ongoingCounts[i],0)),workCounts:workTypes.map((t,i)=>entries.reduce((s,g)=>s+g.workCounts[i],0)),workMissing:workTypes.map((t,i)=>entries.some(g=>g.workMissing[i]))};
 janpadTotals.push({janpad,...subtotal});
 table+='<tr style="background:#dbeafe;font-weight:800"><td colspan="2">'+esc(janpad)+' — जनपद कुल</td>'+cells(subtotal)+'</tr>';
 }
 if(!summary.length)table+='<tr><td colspan="'+headers.length+'">चयन के लिए ग्राम पंचायत डेटा उपलब्ध नहीं है।</td></tr>';

 const grand={total:summary.reduce((s,g)=>s+g.total,0),workingGP:summary.reduce((s,g)=>s+g.workingGP,0),ongoing:summary.reduce((s,g)=>s+g.ongoing,0),issuedTotal:summary.reduce((s,g)=>s+g.issuedTotal,0),issuedMissing:summary.some(g=>g.issuedMissing),counts:bands.map((b,i)=>summary.reduce((s,g)=>s+g.counts[i],0)),missing:summary.reduce((s,g)=>s+g.missing,0),ongoingCounts:workTypes.map((t,i)=>summary.reduce((s,g)=>s+g.ongoingCounts[i],0)),workCounts:workTypes.map((t,i)=>summary.reduce((s,g)=>s+g.workCounts[i],0)),workMissing:workTypes.map((t,i)=>summary.some(g=>g.workMissing[i]))};
 table+='<tr style="background:#e5f0fa;font-weight:800"><td colspan="2">कुल</td>'+cells(grand)+'</tr></tbody></table>';
 const summaryHeaders=['जनपद का नाम','कुल प्रभार की ग्राम पंचायत','श्रमिक संलग्न GPs',...bands.map(b=>b[2]+' श्रमिक वाली GPs'),'1–5 श्रमिक वाली कुल GPs','1–5 श्रमिक वाली GPs %','मस्टर रोल जारी कार्यों की कुल संख्या / कुल प्रगतिरत कार्य','मस्टर रोल जारी %'];
 const summaryCells=g=>[g.total,g.workingGP,...g.counts].map(v=>'<td>'+fmt(v)+'</td>').join('')+'<td class="low-labour">'+fmt(lowLabourGP(g))+'</td><td class="low-labour">'+(lowLabourPercentage(g)==null?'—':lowLabourPercentage(g).toFixed(2)+'%')+'</td>'+'<td style="background:#ecfdf5;color:#15803d">'+(g.issuedMissing?'—':fmt(g.issuedTotal))+' / '+fmt(g.ongoing)+'</td><td style="background:#ecfdf5;color:#15803d">'+(mrPercentage(g)==null?'—':mrPercentage(g).toFixed(2)+'%')+'</td>';
 const summaryTable='<table class="janpad-short-summary" style="width:100%;border-collapse:collapse"><thead><tr>'+summaryHeaders.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+janpadTotals.map(g=>'<tr><td>'+esc(g.janpad)+'</td>'+summaryCells(g)+'</tr>').join('')+'<tr style="background:#dbeafe"><td>कुल</td>'+summaryCells(grand)+'</tr></tbody></table>';
 const zeroPercent=g=>g.total>0?g.counts[0]*100/g.total:0;
 const zeroSummary=janpadTotals.map(g=>esc(g.janpad)+': '+fmt(g.counts[0])+' / '+fmt(g.total)+' GP ('+zeroPercent(g).toFixed(2)+'%)').join(' • ');
 const labourWarning='<p style="border:2px solid #15803d;background:#f0fdf4;color:#166534;padding:12px;font-size:16px;font-weight:900;line-height:1.6">चेतावनी: शून्य श्रमिक वाली ग्राम पंचायतें — '+zeroSummary+'। संबंधित जनपद में शून्य श्रमिक वाली GP का प्रतिशत जितना है, उसके अनुसार सतत समीक्षा एवं सुधार हेतु संबंधित अतिरिक्त कार्यक्रम अधिकारी (APO), सहायक यंत्री (AE) और उपयंत्री की जिम्मेदारी तय की जाएगी। शून्य श्रमिक वाली GP के GRS एवं सचिव तथा संबंधित APO, सहायक यंत्री (AE) एवं उपयंत्री से कारण बताओ नोटिस द्वारा स्पष्टीकरण लिया जाएगा। सहायक यंत्री (AE) भी अतिरिक्त कार्यक्रम अधिकारी (APO) के समान जिम्मेदार होंगे। जिन जनपदों की ग्राम पंचायतों में 5 या उससे कम श्रमिक संलग्न हैं, वहाँ संबंधित APO द्वारा सतत समीक्षा न किया जाना प्रगति में बाधक है। संबंधित APO नियमित समीक्षा कर श्रमिक नियोजन बढ़ाना सुनिश्चित करें। जिन ग्राम पंचायतों में 5 या उससे कम श्रमिक संलग्न पाए जाएँगे, उनके संबंधित उपयंत्री, ग्राम रोजगार सहायक (GRS) एवं सचिव की जिम्मेदारी तय की जाएगी।</p>';
 const noticeControls='<div style="margin:12px 0;padding:12px;border:2px solid #991b1b"><strong>कारण बताओ नोटिस का प्रारूप</strong> <select id="gpNoticeJanpad">'+janpadTotals.map(g=>'<option value="'+esc(g.janpad)+'">'+esc(g.janpad)+'</option>').join('')+'</select> <select id="gpNoticeRole"><option>अतिरिक्त कार्यक्रम अधिकारी (APO)</option><option>सहायक यंत्री (AE)</option><option>उपयंत्री</option><option>ग्राम रोजगार सहायक (GRS)</option><option>सचिव</option></select> <select id="gpNoticeSector" style="display:none"></select> <select id="gpNoticeGP" style="display:none"></select> <select id="gpNoticeAEName" style="display:none"><option>श्री परितोष सिंह</option><option>श्री सुमित पाण्डेय</option></select> <button type="button" id="gpNoticePrint">नोटिस प्रारूप Print / PDF</button></div>';
 const shortSummary='<h2 style="margin:18px 0 8px">जनपदवार श्रमिक एवं MR कार्य सारांश</h2><button type="button" id="gpJanpadSummaryPrint" style="padding:9px 15px;background:#14588c;color:white;border:0;border-radius:7px;font-weight:800">जनपद सारांश Print / PDF</button><div style="overflow:auto;margin-top:10px">'+summaryTable+'</div>'+labourWarning+noticeControls;
 const workTable='';
 const filterJanpads=[...new Set((live.rows||[]).map(r=>normJanpad(r.janpad)))].sort();
 const janpadTabs='<div id="gpModuleJanpadTabs" style="display:flex;gap:6px;flex-wrap:wrap;margin:10px 0">'+['ALL',...filterJanpads].map(j=>'<button type="button" data-janpad="'+esc(j)+'" style="padding:8px 12px;border:1px solid #14588c;border-radius:6px;font-weight:800;background:'+(moduleJanpad===j?'#14588c;color:white':'white;color:#14588c')+'">'+esc(j==='ALL'?'सभी जनपद':j)+'</button>').join('')+'</div>';
 box.innerHTML=staleWarning+'<style>.pmay-column{background:#ede9fe!important;color:#5b21b6!important}.pmay-column .mr-gap,.pmay-column .mr-ok{background:transparent;color:#5b21b6;font-weight:900}th.pmay-column{background:#6d28d9!important;color:#fff!important}#gpLabourMusterModule .gp-mr-sort{display:block;width:100%;border:0;background:transparent;color:inherit;font:inherit;font-weight:900;line-height:inherit;text-align:center;padding:0;cursor:pointer}#gpLabourMusterModule .gp-mr-sort:focus-visible{outline:2px solid #facc15}#gpLabourMusterModule .gp-mr-sort-arrow{color:#fde047;white-space:nowrap}.mr-none{display:block;background:#fee2e2;color:#b91c1c;font-weight:900;padding:3px;border:1px solid #ef4444;border-radius:3px}.mr-gap{display:block;background:#fff7ed;color:#9a3412;font-weight:800;padding:3px}.mr-ok{color:#15803d;font-weight:800}#gpLabourMusterModule table{font-size:13px;table-layout:auto}#gpLabourMusterModule th{white-space:normal!important;overflow-wrap:break-word;min-width:0;max-width:none;line-height:1.3}#gpLabourMusterModule th,#gpLabourMusterModule td{border:1px solid #7894ac;padding:3px}#gpLabourMusterModule table:first-of-type th:nth-child(3),#gpLabourMusterModule table:first-of-type td:nth-child(3){width:76px!important;min-width:76px!important;max-width:76px!important;white-space:normal!important;overflow-wrap:anywhere;padding:3px!important;text-align:center;font-size:14px;line-height:1.3}#gpLabourMusterModule th:nth-child(2),#gpLabourMusterModule td:nth-child(2){white-space:nowrap;min-width:0;text-align:left}#gpLabourMusterModule th{background:#14588c;color:white}#gpLabourMusterModule tbody tr:nth-child(even){background:#f0f6fb}#gpLabourMusterModule table{border:2px solid #1f2937!important;border-collapse:collapse!important}#gpLabourMusterModule th,#gpLabourMusterModule td{border:1.5px solid #1f2937!important;line-height:1.5!important;vertical-align:middle;padding:7px 5px!important;box-sizing:border-box}#gpLabourMusterModule td{font-size:19px!important;font-weight:900!important;white-space:normal!important;overflow-wrap:break-word}#gpLabourMusterModule th{font-size:14px!important}#gpLabourMusterModule td span{line-height:1.5!important}#gpLabourMusterModule .janpad-short-summary{min-width:1450px;table-layout:fixed}#gpLabourMusterModule .janpad-short-summary th:first-child{width:140px}#gpLabourMusterModule table:not(.janpad-short-summary) td:first-child{white-space:nowrap!important;overflow-wrap:normal!important}#gpLabourMusterModule .janpad-short-summary{min-width:1700px!important;table-layout:fixed!important}#gpLabourMusterModule .janpad-short-summary th:first-child,#gpLabourMusterModule .janpad-short-summary td:first-child{width:185px!important;white-space:nowrap!important;overflow-wrap:normal!important}#gpLabourMusterModule .janpad-short-summary td{text-align:center!important;white-space:nowrap!important;overflow-wrap:normal!important}#gpLabourMusterModule .janpad-short-summary td:first-child{text-align:left!important}#gpLabourMusterModule .janpad-short-summary th:nth-last-child(2),#gpLabourMusterModule .janpad-short-summary td:nth-last-child(2){width:160px!important}#gpLabourMusterModule .janpad-short-summary th:last-child,#gpLabourMusterModule .janpad-short-summary td:last-child{width:100px!important}#gpLabourMusterModule .janpad-short-summary th:nth-last-child(-n+2){background:#15803d!important;color:#fff!important}.low-labour{background:#f3e8ff!important;color:#6b21a8!important;font-weight:900!important}#gpLabourMusterModule .janpad-short-summary td:nth-child(3){background:#cffafe!important;color:#155e75!important}#gpLabourMusterModule .janpad-short-summary tbody tr:last-child td{font-size:22px!important;font-weight:900!important;background:#dbeafe}#gpLabourMusterModule .janpad-short-summary th:nth-child(3){background:#0e7490!important}#gpLabourMusterModule .janpad-short-summary th:nth-child(16),#gpLabourMusterModule .janpad-short-summary td:nth-child(16){width:100px!important}#gpLabourMusterModule .janpad-short-summary th:nth-child(17),#gpLabourMusterModule .janpad-short-summary td:nth-child(17){width:120px!important}#gpLabourMusterModule .janpad-short-summary th:last-child,#gpLabourMusterModule .janpad-short-summary td:last-child{width:120px!important}#gpLabourMusterModule .janpad-short-summary th:nth-last-child(2),#gpLabourMusterModule .janpad-short-summary td:nth-last-child(2){width:180px!important}#gpLabourMusterModule td.low-labour{white-space:nowrap!important;text-align:center!important;font-variant-numeric:tabular-nums}@media print{#gpLabourMusterModule{display:none}}</style><h2 style="margin:0 0 8px">'+title+'</h2>'+janpadTabs+'<p style="text-align:right;font-weight:800;margin:4px 0 10px"><strong>दिनांक: '+esc(date)+'</strong></p>'+''+'<button type="button" id="gpLabourMusterPrint" style="padding:9px 15px;background:#14588c;color:white;border:0;border-radius:7px;font-weight:800">इस मॉड्यूल का प्रिंट / PDF</button><div style="overflow:auto;margin-top:12px">'+table+workTable+'</div>'+shortSummary;
 box.querySelectorAll('.gp-mr-sort').forEach(button=>{
  const index=Number(button.dataset.column);
  button.closest('th').setAttribute('aria-sort',columnSort?.index===index?(columnSort.direction==='asc'?'ascending':'descending'):'none');
  button.onclick=()=>{columnSort={index,direction:columnSort?.index===index&&columnSort.direction==='asc'?'desc':'asc'};draw();};
 });
 box.querySelectorAll('#gpModuleJanpadTabs button').forEach(b=>b.onclick=()=>{moduleJanpad=b.dataset.janpad;draw();});
 const refreshNoticeSectors=()=>{
 const selected=box.querySelector('#gpNoticeJanpad').value;
 const control=box.querySelector('#gpNoticeSector');
 control.innerHTML=summary.map((g,i)=>g.janpad===selected?'<option value="'+i+'">'+esc(g.engineer+' / '+g.sector)+'</option>':'').join('');
 const role=box.querySelector('#gpNoticeRole').value;
 box.querySelector('#gpNoticeAEName').style.display=normJanpad(selected)==='MAIHAR'&&role==='सहायक यंत्री (AE)'?'inline-block':'none';
 control.style.display=role==='उपयंत्री'?'inline-block':'none';
 const gpControl=box.querySelector('#gpNoticeGP');
 gpControl.innerHTML=data.map((x,i)=>normJanpad(x.janpad)===selected?'<option value="'+i+'">'+esc(x.panchayat)+'</option>':'').join('');
 gpControl.style.display=['ग्राम रोजगार सहायक (GRS)','सचिव'].includes(role)?'inline-block':'none';
 };
 box.querySelector('#gpNoticeJanpad').onchange=refreshNoticeSectors;
 box.querySelector('#gpNoticeRole').onchange=refreshNoticeSectors;
 refreshNoticeSectors();
 document.getElementById('gpNoticePrint').onclick=()=>{
 const selected=document.getElementById('gpNoticeJanpad').value;
 const role=document.getElementById('gpNoticeRole').value;
 const janpadHindi={'AMARPATAN':'अमरपाटन','MAIHAR':'मैहर','RAMNAGAR':'रामनगर','MAJHGAWAN':'मझगवां','NAGOD':'नागौद','RAMPUR BAGHELAN':'रामपुर बघेलान','SATNA':'सोहावल','SOHAWAL':'सोहावल','UNCHAHARA':'उचेहरा'}[normJanpad(selected)]||selected;
 const districtHindi=['AMARPATAN','MAIHAR','RAMNAGAR'].includes(normJanpad(selected))?'मैहर':'सतना';
 const officerNames={
 'AMARPATAN':['श्री संदीप साहू','श्री भूपेन्द्र सिंह'],
 'MAIHAR':['श्री नागेन्द्र तिवारी',document.getElementById('gpNoticeAEName').value],
 'RAMNAGAR':['श्री अजय सिंह','श्री भूपेन्द्र सिंह'],
 'MAJHGAWAN':['श्री रामजी सिंह','श्री अनूप सिंह'],
 'NAGOD':['श्रीमती विकसिता साकेत','श्रीमती मधु बागरी'],
 'RAMPUR BAGHELAN':['श्रीमती विभा सिंह','श्री प्रमोद शुक्ला'],
 'SATNA':['श्री संजय गोस्वामी','श्री राजेश पाण्डेय'],
 'SOHAWAL':['श्री संजय गोस्वामी','श्री राजेश पाण्डेय'],
 'UNCHAHARA':['श्रीमती मनीषा कुरील','श्रीमती मधु बागरी']
 };
 const noticeNameWithHonorific=name=>{const value=String(name||'').trim();if(!value)return '____________________';if(/^(श्रीमती|श्री|सुश्री)\s/.test(value))return value;return (/निशा\s*तिवारी/.test(value)?'श्रीमती ':'श्री ')+value;};
 const officerName=officerNames[normJanpad(selected)]?.[role==='सहायक यंत्री (AE)'?1:0];
 const isGP=['ग्राम रोजगार सहायक (GRS)','सचिव'].includes(role);
 const gpRow=isGP?data[Number(document.getElementById('gpNoticeGP').value)]:null;
 const isEngineer=role==='उपयंत्री';
 const g=isEngineer?summary[Number(document.getElementById('gpNoticeSector').value)]:janpadTotals.find(x=>x.janpad===selected);if(!g||g.janpad!==selected)return;
 const gpNoticeEligible=x=>x&&x.labour!==null&&x.labour!==undefined&&String(x.labour).trim()!==''&&Number.isInteger(Number(x.labour))&&Number(x.labour)>=0&&Number(x.labour)<=5;
 const gpDetailRows=(isGP?[gpRow]:data.filter(x=>normJanpad(x.janpad)===selected&&(!isEngineer||(clean(x.engineer)===g.engineer&&clean(x.cluster)===g.sector)))).filter(gpNoticeEligible).sort((a,b)=>Number(a.labour)-Number(b.labour)||String(a.panchayat).localeCompare(String(b.panchayat),'hi'));
 const gpDetailGroups=10;
 const gpDetailBody=Array.from({length:Math.ceil(gpDetailRows.length/gpDetailGroups)},(_,row)=>'<tr>'+Array.from({length:gpDetailGroups},(_,col)=>{const x=gpDetailRows[row*gpDetailGroups+col];return x?'<td><div class="gp-name">'+esc(x.panchayat)+'</div><div class="gp-count">'+fmt(x.labour)+'</div></td>':'<td></td>';}).join('')+'</tr>').join('');
 const gpDetail='<h3>संबंधित ग्राम पंचायतवार विवरण — 0 से 5 श्रमिक वाली GP</h3><table class="notice-gp-detail"><thead><tr>'+Array.from({length:gpDetailGroups},()=>'<th>पंचायत<br>श्रमिक</th>').join('')+'</tr></thead><tbody>'+gpDetailBody+'</tbody></table>';
 const scopeLabel=isEngineer?'आपके प्रभार के सेक्टर '+g.sector:'जनपद '+janpadHindi;
 const scopeWarning='<p style="border:1px solid #15803d;color:#166534;padding:8px;font-weight:bold">'+esc(scopeLabel)+' में '+fmt(g.counts[0])+' ग्राम पंचायतों में शून्य श्रमिक नियोजन ('+zeroPercent(g).toFixed(2)+'%) तथा '+fmt(lowLabourGP(g))+' ग्राम पंचायतों में 1–5 श्रमिक नियोजन है। सतत समीक्षा एवं श्रमिक नियोजन बढ़ाने की जिम्मेदारी संबंधित APO एवं सहायक यंत्री की समान रूप से तथा संबंधित उपयंत्री की अपने प्रभार क्षेत्र में होगी।</p>';
 const w=window.open('','_blank');if(!w){alert('प्रिंट के लिए popup अनुमति दें।');return;}
 let text='<p style="text-align:center;font-weight:bold">कार्यालय अतिरिक्त जिला कार्यक्रम समन्वयक, VB G RAM G<br>जिला सतना, मध्यप्रदेश</p><div style="display:flex;justify-content:space-between;gap:12px"><span>पत्र क्रमांक: __________ /VB G RAM G/MIS सतना</span><span style="white-space:nowrap">दिनांक: ___/10/2026</span></div><p><span style="float:right;font-weight:bold">कारण बताओ नोटिस</span>प्रति,<br>'+(isEngineer?esc(noticeNameWithHonorific(g.engineer)):!isGP&&officerName?esc(noticeNameWithHonorific(officerName)):'____________________')+'<br>'+esc(role)+'<br>जनपद पंचायत: '+esc(janpadHindi)+''+(isGP||isEngineer?'<br>संबंधित ग्राम पंचायत / सेक्टर: '+(isGP?esc(gpRow.panchayat):esc(g.sector)):'')+'</p><p><strong>विषय: शून्य / 5 या उससे कम श्रमिक नियोजन एवं नियमित समीक्षा के संबंध में स्पष्टीकरण।</strong></p><p>VB G RAM G पोर्टल में प्रदर्शित रिपोर्ट दिनांक '+esc(date)+' के अनुसार '+esc(scopeLabel)+' की कुल '+fmt(g.total)+' ग्राम पंचायतों में से '+fmt(g.workingGP)+' ग्राम पंचायतों में श्रमिकों का नियोजन किया गया है, जो '+(g.total?g.workingGP*100/g.total:0).toFixed(2)+'% है। कुल '+fmt(g.total)+' ग्राम पंचायतों में '+fmt(lowLabourGP(g))+' ग्राम पंचायतों में 1 से 5 श्रमिकों का नियोजन है, जो कुल प्रभार की GP का '+(g.total?lowLabourGP(g)*100/g.total:0).toFixed(2)+'% है। श्रमिक संलग्न GP के सापेक्ष यह प्रतिशत '+(lowLabourPercentage(g)==null?'—':lowLabourPercentage(g).toFixed(2)+'%')+' है। शून्य श्रमिक वाली GP '+fmt(g.counts[0])+' हैं ('+zeroPercent(g).toFixed(2)+'%)।</p>'+'<p>उक्त स्थिति के संबंध में श्रमिक नियोजन कम अथवा शून्य रहने के कारण, आपके द्वारा की गई समीक्षा, रोजगार माँग पर की गई कार्रवाई, कार्य एवं मस्टर रोल उपलब्ध कराने के प्रयास तथा सुधार की कार्ययोजना साक्ष्यों सहित दिनांक __________ तक प्रस्तुत करें।</p><p>बार-बार निर्देशित करने के बाद भी आपके कार्य में सुधार नहीं हो रहा है, जो पदीय दायित्वों के विपरीत एवं वरिष्ठ कार्यालय के निर्देशों की अवहेलना प्रतीत हो रही है। स्पष्ट करें कि क्यों न आपके विरुद्ध शासन के लागू नियम-निर्देशों तथा आपकी सेवा स्थिति के अनुसार संविदा शर्तों / सिविल सेवा आचरण नियमों के अंतर्गत कार्रवाई की जाए। कारण बताओ नोटिस का उत्तर समाधानकारक न होने पर आपके विरुद्ध अनुशासनात्मक कार्रवाई हेतु प्रकरण उच्च स्तर पर प्रेषित किया जाएगा, जिसके लिए आप स्वयं जिम्मेदार होंगे। उत्तर एवं अभिलेखों की समीक्षा के आधार पर आपकी भूमिका तथा जिम्मेदारी निर्धारित की जाएगी। उत्तर प्राप्त न होने या असंतोषजनक पाए जाने पर सक्षम अधिकारी द्वारा लागू नियमों के अनुसार आगे की कार्रवाई पर विचार किया जाएगा।</p><p>संलग्न: संबंधित GP की सत्यापित सूची / रिपोर्ट</p><p style="text-align:right;font-weight:bold">अतिरिक्त जिला कार्यक्रम समन्वयक / मुख्य कार्यपालन अधिकारी<br>जिला सतना (म.प्र.)</p><p><strong>प्रतिलिपि:</strong></p><div style="display:flex;justify-content:space-between;gap:12px;margin-bottom:10px"><span>पृष्ठांकन पत्र क्रमांक: __________ /VB G RAM G/MIS सतना</span><span style="white-space:nowrap">दिनांक: ___/10/2026</span></div><p>1. आयुक्त, रीवा संभाग, रीवा की ओर सादर सूचनार्थ।<br>2. '+(['AMARPATAN','MAIHAR','RAMNAGAR'].includes(normJanpad(selected))?'कलेक्टर, जिला मैहर':'कलेक्टर, जिला सतना')+' की ओर सादर सूचनार्थ।<br>3. कार्यपालन यंत्री, ग्रामीण यांत्रिकी सेवा, सतना की ओर सूचनार्थ एवं तकनीकी अमले को प्रगति बढ़ाने हेतु निर्देशित करने के लिए।<br>'+(!isGP&&!isEngineer?'4. मुख्य कार्यपालन अधिकारी, जनपद पंचायत '+esc(janpadHindi)+', जिला '+esc(districtHindi)+' की ओर सूचनार्थ एवं आवश्यक कार्रवाई हेतु।':'')+'</p><p style="text-align:right;font-weight:bold">अतिरिक्त जिला कार्यक्रम समन्वयक / मुख्य कार्यपालन अधिकारी<br>जिला सतना (म.प्र.)</p>';
 if(isGP){
 const noticeStart=text.indexOf('<p>रिपोर्ट दिनांक');
 const noticeEnd=text.indexOf('<p>उक्त स्थिति',noticeStart);
 const localDetails='<p>VB G RAM G पोर्टल में प्रदर्शित रिपोर्ट दिनांक '+esc(date)+' के अनुसार आपकी ग्राम पंचायत <strong>'+esc(gpRow.panchayat)+'</strong>, जनपद '+esc(janpadHindi)+' में <strong>'+fmt(gpRow.labour)+' श्रमिक</strong> संलग्न हैं।</p><p style="border:1px solid #15803d;color:#166534;padding:8px;font-weight:bold">आपकी ग्राम पंचायत में शून्य अथवा 5 या उससे कम श्रमिक नियोजन की स्थिति में रोजगार माँग, कार्य उपलब्धता एवं मस्टर रोल जारी कराने की नियमित समीक्षा कर श्रमिक नियोजन बढ़ाना सुनिश्चित करें।</p>';
 if(noticeStart>=0&&noticeEnd>noticeStart)text=text.slice(0,noticeStart)+localDetails+text.slice(noticeEnd);
 text=text.replace(/उत्तर एवं अभिलेखों की समीक्षा के आधार पर संबंधित अतिरिक्त कार्यक्रम अधिकारी[\s\S]*?APO के समान होगी।/,'उत्तर एवं अभिलेखों की समीक्षा के आधार पर आपकी ग्राम पंचायत में '+esc(role)+' के रूप में आपकी भूमिका एवं जिम्मेदारी निर्धारित की जाएगी।');
 }
 w.document.write('<!doctype html><html lang="hi"><head><meta charset="utf-8"><title>कारण बताओ नोटिस प्रारूप</title><style>@page{size:A4 portrait;margin:15mm}body{font-family:Arial,sans-serif;font-size:16px;line-height:1.65;color:#111}h2{font-size:20px}p{margin:12px 0}table{width:100%;border-collapse:collapse;font-size:14px}th,td{border:1px solid #111;padding:5px;text-align:left}thead{display:table-header-group}tr{break-inside:avoid}.notice-gp-detail{table-layout:fixed;font-size:10px;line-height:1.35}.notice-gp-detail th,.notice-gp-detail td{padding:4px 2px;overflow-wrap:anywhere;vertical-align:top;text-align:center}.notice-gp-detail .gp-name{font-size:10px;line-height:1.4}.notice-gp-detail .gp-count{text-align:center;font-size:15px;font-weight:bold;white-space:nowrap;margin-top:3px}</style></head><body contenteditable="true">'+text+gpDetail+'</body></html>');
 w.document.close();Promise.resolve(w.document.fonts?.ready).then(()=>{w.focus();w.setTimeout(()=>w.print(),500);});
 };
 document.getElementById('gpJanpadSummaryPrint').onclick=()=>{
 const w=window.open('','_blank');if(!w){alert('प्रिंट के लिए popup अनुमति दें।');return;}
 w.document.write('<!doctype html><html lang="hi"><head><meta charset="utf-8"><title>जनपदवार श्रमिक एवं MR कार्य सारांश</title><style>.low-labour{background:#f3e8ff;color:#6b21a8;font-weight:900}tbody tr:last-child td{font-size:19px;font-weight:900}@page{size:A4 landscape;margin:7mm}body{font-family:Arial,sans-serif;color:#111;-webkit-print-color-adjust:exact;print-color-adjust:exact}h2{font-size:18px}table{width:100%;table-layout:fixed;border-collapse:collapse}th,td{border:1.5px solid #111;padding:7px 3px;text-align:center;line-height:1.5}th{font-size:11px;background:#14588c;color:white;overflow-wrap:anywhere}td{font-size:17px;font-weight:900;line-height:1.5;vertical-align:middle;white-space:nowrap}th:first-child,td:first-child{width:27mm;text-align:left;overflow-wrap:anywhere}th:nth-last-child(2),td:nth-last-child(2){width:30mm}thead{display:table-header-group}tr{break-inside:avoid}.janpad-short-summary th:nth-child(16),.janpad-short-summary td:nth-child(16){width:16mm}.janpad-short-summary th:nth-child(17),.janpad-short-summary td:nth-child(17),.janpad-short-summary th:last-child,.janpad-short-summary td:last-child{width:23mm}.janpad-short-summary th:first-child,.janpad-short-summary td:first-child{width:32mm;white-space:normal;overflow-wrap:normal;font-size:12px}.janpad-short-summary td{font-variant-numeric:tabular-nums}*{box-sizing:border-box}html,body{margin:0;padding:0}h2{margin:0 0 2mm;font-size:14pt}body>p{font-size:8pt!important;line-height:1.25!important;padding:2mm!important;margin:2mm 0!important;break-inside:avoid!important}table.janpad-short-summary{min-width:0!important;max-width:100%!important;break-inside:avoid!important}table.janpad-short-summary th{font-size:6.5pt!important;line-height:1.15!important;padding:1.2mm .4mm!important;overflow-wrap:normal!important;word-break:normal!important}table.janpad-short-summary td,table.janpad-short-summary tbody tr:last-child td{font-size:8pt!important;line-height:1.15!important;padding:1.7mm .4mm!important;white-space:nowrap!important}table.janpad-short-summary th:first-child,table.janpad-short-summary td:first-child{width:30mm!important;font-size:7pt!important;white-space:nowrap!important}table.janpad-short-summary th:nth-last-child(2),table.janpad-short-summary td:nth-last-child(2){width:34mm!important;font-size:8pt!important}table.janpad-short-summary th:last-child,table.janpad-short-summary td:last-child{width:20mm!important}table.janpad-short-summary th:nth-child(16),table.janpad-short-summary td:nth-child(16){width:14mm!important}table.janpad-short-summary th:nth-child(17),table.janpad-short-summary td:nth-child(17){width:19mm!important}</style></head><body><h2>जनपदवार श्रमिक एवं MR कार्य सारांश</h2><p style="text-align:right;font-weight:bold">दिनांक: '+esc(date)+'</p>'+summaryTable+labourWarning+'</body></html>');
 w.document.close();Promise.resolve(w.document.fonts?.ready).then(()=>{w.focus();w.setTimeout(()=>w.print(),500);});
 };
 document.getElementById('gpLabourMusterPrint').onclick=()=>{
 const original=box.querySelector('table');
 if(!original){alert('प्रिंट के लिए तालिका उपलब्ध नहीं है।');return;}
 const columns=Array.from(original.tHead.rows[0].cells);
 const labourEnd=18+(hasMissing?1:0);
 const printTables=[];
 const labourColumnsPerPage=Math.ceil((labourEnd-2)/2);
 for(let start=2;start<columns.length;){
  const end=Math.min(start+(start<labourEnd?labourColumnsPerPage:9),start<labourEnd?labourEnd:columns.length);
  const copy=original.cloneNode(true);
  const keep=index=>index<2||(index>=start&&index<end);
  Array.from(copy.querySelectorAll('colgroup col')).forEach((col,index)=>{
   if(!keep(index)){col.remove();return;}
   const identityWidth=index===0?9:index===1?13:null;
   const firstSectionWidth=index===2||index===3?6:66/(end-start-2);
   col.style.width=(identityWidth??(start===2?firstSectionWidth:78/(end-start)))+'%';
  });
  for(const row of copy.rows){
   let index=0;
   for(const cell of Array.from(row.cells)){
    const span=cell.colSpan;
    const visible=Array.from({length:span},(_,offset)=>index+offset).filter(keep).length;
    if(!visible)cell.remove();
    else if(visible!==span)cell.colSpan=visible;
    index+=span;
   }
  }
  copy.tHead.querySelectorAll('th').forEach(header=>{
   for(const property of ['width','min-width','max-width'])header.style.removeProperty(property);
  });
  const section=start<labourEnd?'ग्राम पंचायत एवं श्रमिक विवरण':'कार्य-श्रेणीवार मस्टर रोल जारी / प्रगतिरत कार्य';
  printTables.push('<section class="print-section"><h3>'+section+' · '+(printTables.length+1)+'</h3>'+copy.outerHTML+'</section>');
  start=end;
 }
 const w=window.open('','_blank');
 if(!w){alert('प्रिंट के लिए popup अनुमति दें।');return;}
 w.document.write('<!doctype html><html lang="hi"><head><meta charset="utf-8"><title>'+title+'</title><style>'+
 '@page{size:A4 landscape;margin:5mm}*{box-sizing:border-box}html,body{margin:0;padding:0}body{font-family:Arial,"Noto Sans Devanagari",sans-serif;color:#142c43}.print-controls{padding:10px;background:#eaf2fa;margin-bottom:12px}@media print{.print-controls{display:none}}h3{margin:0 0 2mm;font-size:10pt}.print-section+.print-section{break-before:page}h2{font-size:13pt;line-height:1.1;margin:0 0 2mm;text-align:center}p{font-size:8pt;line-height:1.1;margin:0 0 2mm;text-align:right}table{width:100%!important;max-width:100%!important;table-layout:fixed!important;border-collapse:collapse!important;font-size:7pt!important}th,td{border:.25mm solid #34495e!important;padding:.45mm .55mm!important;line-height:1.18!important;vertical-align:middle!important;overflow-wrap:anywhere!important;white-space:normal!important}th{font-size:8pt!important;font-weight:800!important;text-align:center!important;background:#14588c!important;color:#fff!important}td{font-size:8pt!important;font-weight:700!important;text-align:center!important}tbody td:first-child:not([colspan]){white-space:nowrap!important;overflow-wrap:normal!important;font-size:7pt!important}td:nth-child(2){text-align:left!important}th .gp-mr-sort{display:block;width:100%;white-space:normal!important;overflow-wrap:anywhere!important;word-break:normal!important}thead{display:table-header-group}tr{break-inside:avoid!important;page-break-inside:avoid!important}tbody tr:nth-child(even){background:#edf4fa!important}.gp-mr-sort{font:inherit!important;font-weight:800!important;line-height:inherit!important;padding:0!important;border:0!important;background:transparent!important;color:inherit!important}.gp-mr-sort-arrow{display:none!important}.mr-none{display:inline-block;background:#fee2e2!important;color:#b91c1c!important;font-weight:900!important;padding:0 .5mm!important;border:.2mm solid #ef4444!important}.mr-gap{background:#fff7ed!important;color:#9a3412!important;font-weight:800!important;padding:0 .5mm!important}.mr-ok{color:#15803d!important;font-weight:800!important}.low-labour{background:#f3e8ff!important;color:#6b21a8!important;font-weight:900!important}.pmay-column{background:#6d28d9!important;color:#fff!important}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}'+
 '</style></head><body><div class="print-controls"><button id="printLandscape">Print / PDF</button> A4 लैंडस्केप • कॉलम '+printTables.length+' हिस्सों में</div><h2>'+title+'</h2><p><strong>दिनांक: '+esc(date)+'</strong></p>'+printTables.join('')+'</body></html>');
 w.document.close();
 w.document.getElementById("printLandscape").onclick=()=>w.print();
 Promise.resolve(w.document.fonts?.ready).then(()=>{
  w.requestAnimationFrame(()=>w.requestAnimationFrame(()=>{
   w.focus();
   w.setTimeout(()=>w.print(),300);
  }));
 });
};
}
const old=render;render=function(){const result=old.apply(this,arguments);draw();return result;};draw();

// Load the verified data independently: the legacy page loader sits inside print HTML.
fetch('gp-emuster-data.js?live='+Date.now(),{cache:'no-store'})
 .then(r=>{if(!r.ok)throw new Error('GP data HTTP '+r.status);return r.text();})
 .then(text=>{
  const match=text.match(/^\s*window\.GP_WORK_TYPE_MUSTER_REPORT\s*=\s*([\s\S]*?)\s*;?\s*$/);
  if(!match)throw new Error('Unexpected GP data format');
  const parsed=JSON.parse(match[1]);
  if(!Array.isArray(parsed.rows)||parsed.rows.length!==695||!Array.isArray(parsed.works))throw new Error('Incomplete GP data');
  window.GP_WORK_TYPE_MUSTER_REPORT=parsed;
  draw();
 }).catch(error=>{console.error('GP report load failed',error);if(box){const p=document.createElement('p');p.style.color='#b91c1c';p.textContent='कार्य प्रकार डेटा लोड नहीं हुआ: '+error.message;box.prepend(p);}});

})();


/* SRDM_GP_COLUMN_FIT_20261013 */
(function(){
 const id='srdm-gp-column-fit';
 if(document.getElementById(id))return;
 const style=document.createElement('style');style.id=id;
 style.textContent=`
 @media screen {
 body #gpLabourMusterModule table:not(.janpad-short-summary) col:first-child {width:180px!important}
 body #gpLabourMusterModule table:not(.janpad-short-summary) col:nth-child(2) {width:300px!important}
 body #gpLabourMusterModule table:not(.janpad-short-summary) th:first-child,
 body #gpLabourMusterModule table:not(.janpad-short-summary) td:first-child:not([colspan]) {width:180px!important;min-width:180px!important;max-width:180px!important;white-space:normal!important;overflow-wrap:break-word!important;word-break:normal!important;padding:8px!important;line-height:1.3!important;text-align:left!important}
 body #gpLabourMusterModule table:not(.janpad-short-summary) th:nth-child(2),
 body #gpLabourMusterModule table:not(.janpad-short-summary) td:nth-child(2) {width:300px!important;min-width:300px!important;max-width:300px!important;white-space:normal!important;overflow-wrap:anywhere!important;word-break:normal!important;padding:8px!important;line-height:1.3!important;text-align:left!important}
 }
 `;document.head.appendChild(style);
})();
