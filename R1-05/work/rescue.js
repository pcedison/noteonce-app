// 兩份內容並存或主庫遺失時的選擇畫面。只描述與詢問，實際寫入由儲存層逐位元核對。
function describeCopy(raw){
 const rows=Object.values(readLibrary(raw).store).flat(),last=rows.map(n=>n.detail?.created).filter(Boolean).sort().at(-1);
 return rows.length+' 則記事'+(last?'，最後寫下 '+when(last):'')
}
function chooseCopy(){
 if(!divergence)return;
 const {raw,copy}=divergence,change=compareImport(readLibrary(copy),readLibrary(raw)).notes;
 panel('要用哪一份記事？','<p>這台裝置上有兩份完整但不同的記事，可能是舊版寫入或還原造成。沒有選的那份會留作復原點，可到「資料與備份」回復。</p><p class="brief">目前畫面　'+describeCopy(raw)+'<br>保護副本　'+describeCopy(copy)+'</p><p>只在目前畫面 '+change.new+' 則，只在保護副本 '+change.removed+' 則，內容或位置不同 '+change.conflict+' 則。</p>'+btn('keepScreen','保留目前畫面')+btn('useCopy','改用保護副本')+'<p id="copyStatus" role="status"></p>');
 $('#xclose').textContent='先不決定';
 async function choose(useCopy){
  const buttons=[$('#keepScreen'),$('#useCopy'),$('#xclose')];buttons.forEach(b=>b.disabled=true);
  if(!(await settleDivergence(useCopy))){
   if($('#copyStatus')){buttons.forEach(b=>b.disabled=false);$('#copyStatus').textContent='沒有完成，兩份都還在。請再試一次。'}
   return
  }
  closeSheet();applyRestored(readLibrary(baseline),baseline);toast(useCopy?'已改用保護副本':'已保留目前畫面')
 }
 listen('keepScreen',()=>choose(false));listen('useCopy',()=>choose(true))
}
async function offerCopy(){
 const state=storageState;
 if(state==='copy'){offerBlank();return}
 if(!['missing','invalid'].includes(state))return;
 let copy=await findCopy(),native=false;
 if(copy===null)try{copy=await nativeCopy();native=true}catch{}
 if(storageState!==state||copy===null)return;
 panel(state==='missing'?'找到一份保護副本':'記事檔無法辨識','<p>'+(state==='missing'?'主要的記事庫不見了。':'主要的記事庫無法讀取，也可能來自較新的版本。原始內容會另外保留，可到「資料與備份」匯出。')+'</p><p class="brief">保護副本　'+describeCopy(copy)+'</p><p>這是最後一次確認存好的完整內容。確認後才會用它重建。</p>'+btn('rebuildCopy','用保護副本重建')+'<p id="copyStatus" role="status"></p>');
 $('#xclose').textContent='先不處理';
 listen('rebuildCopy',async()=>{
  $('#rebuildCopy').disabled=true;
  if(await (native?rebuildFromNative(copy):rebuildFromCopy(copy))){closeSheet();toast('已用保護副本重建');return}
  if($('#copyStatus')){$('#rebuildCopy').disabled=false;$('#copyStatus').textContent='沒有完成，保護副本仍在。請確認空間後再試。'}
 })
}
async function showDamaged(){
 let copies=[];try{copies=await damagedCopy()}catch{}
 if(!copies.length||!sheetOpen||!$('#exportStatus')||$('#damagedBtn'))return;
 const b=document.createElement('button');b.id='damagedBtn';b.className='act soft bkFull';b.textContent='匯出保留的原始內容（'+copies.length+' 份）';$('#exportStatus').before(b);
 b.onclick=async()=>{
  const text=JSON.stringify({app:'noteonce',damaged:copies}),name='noteonce-original-'+dkey(today).replace(/-/g,'')+'.json';
  try{
   if(window.noteOnceFiles)$('#exportStatus').textContent=await window.noteOnceFiles.save(name,text)?'檔案已核對。':'未確認存檔。請在檔案中核對。';
   else{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'application/json'}));a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),10000);$('#exportStatus').textContent='已要求下載。請到下載資料夾確認檔案。'}
  }catch{$('#exportStatus').textContent='無法確認輸出。原始內容仍保留。'}
 }
}
