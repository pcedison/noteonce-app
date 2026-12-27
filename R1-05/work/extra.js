sheet.addEventListener('keydown',e=>{
 if(e.key!=='Tab'||!sheetOpen)return;
 const els=[...sheet.querySelectorAll('input,button,textarea,select,[tabindex="0"]')].filter(n=>!n.disabled&&n.getClientRects().length);
 if(els.length&&(e.shiftKey&&(e.target===els[0]||e.target===sheet)||!e.shiftKey&&e.target===els.at(-1))){e.preventDefault();(e.shiftKey?els.at(-1):els[0]).focus()}
});
for(const [id,label] of Object.entries({prevWeek:'上一週',nextWeek:'下一週',more104:'更多操作',prefs104:'設定',find104:'搜尋',addBtn:'送出記事',noteInput:'輸入記事',home104:'noteonce'}))document.getElementById(id)?.setAttribute('aria-label',label);

// Months count stored rows only. Previewing a year must never materialize routines.
listen('mLabel',()=>{
 if(!inMonth||submitting||restoreBusy)return;
 let year=mY;
 panel('選擇月份','<div class="year-nav">'+btn('yearPrev','上一年')+'<strong id="yearCaption" aria-live="polite"></strong>'+btn('yearNext','下一年')+'</div><div class="ygrid" id="yearMonths"></div>');
 function draw(){
  const counts=Array(12).fill(0);
  for(const [key,rows] of Object.entries(store)){
   if(key.startsWith(year+'-'))counts[Number(key.slice(5,7))-1]+=rows.length;
  }
  $('#yearCaption').textContent=year+' 年';
  $('#yearPrev').disabled=year<=1000;
  $('#yearNext').disabled=year>=9999;
  $('#yearMonths').innerHTML=counts.map((n,i)=>{
   const selected=year===mY&&i===mM;
   return '<button class="ycell'+(selected?' sel':'')+'" aria-pressed="'+selected+'" data-month-choice="'+(i+1)+'">'+(i+1)+'月<small>'+n+' 筆</small></button>';
  }).join('');
 }
 listen('yearPrev',()=>{year--;draw()});
 listen('yearNext',()=>{year++;draw()});
 listen('yearMonths',e=>{
  const cell=e.target.closest('[data-month-choice]');
  if(!cell)return;
  mY=year;mM=Number(cell.dataset.monthChoice)-1;
  renderMonth();closeSheet();
 });
 draw();
});
// experiment only: how many UTF-16 units one origin can keep, for one byte and two byte text.
setTimeout(()=>{const box=document.createElement('div');box.style.cssText='position:fixed;left:0;bottom:0;width:6px;height:6px;overflow:hidden;font-size:1px;pointer-events:none;z-index:9999';document.body.append(box);
 const out=[];for(const [name,c] of [['ascii','a'],['cjk','\u5c3f'],['mixed','a\u5c3f']]){let lo=0,hi=16<<20;const t=performance.now();
  while(hi-lo>4096){const mid=(lo+hi)>>1;try{localStorage.setItem('room.probe',c.repeat(Math.ceil(mid/c.length)).slice(0,mid));lo=mid}catch{hi=mid}}
  localStorage.removeItem('room.probe');out.push(name+'='+lo+' ms='+Math.round(performance.now()-t))}
 const used=Object.keys(localStorage).reduce((n,k)=>n+k.length+localStorage.getItem(k).length,0);box.textContent='roomlog '+out.join(' ; ')+' ; used='+used},4000);
