const alertKey=LS_KEY+'.notifications';
let alertStatus='off',alertTimer,alertConfig={enabled:false,evening:false,time:'21:00'};
function validAlertConfig(x){
 return x&&typeof x.enabled==='boolean'&&typeof x.evening==='boolean'&&typeof x.time==='string'&&/^([01]\d|2[0-3]):[0-5]\d$/.test(x.time)
}
// Keep settings separate from backup and note journals. Resolve only on commit.
function alertPreference(value){
 return new Promise((resolve,reject)=>{
  const open=indexedDB.open(alertKey,1);
  open.onupgradeneeded=()=>open.result.createObjectStore('settings');
  let blocked=false;
  open.onerror=open.onblocked=()=>{blocked=true;reject(Error('storage'))};
  open.onsuccess=()=>{
   const db=open.result;
   if(blocked){db.close();return}
   try{
    const tx=db.transaction('settings',value?'readwrite':'readonly',value?{durability:'strict'}:undefined);
    const table=tx.objectStore('settings');
    const request=value?table.put(value,'local'):table.get('local');
    tx.oncomplete=()=>resolve(request.result);
    tx.onabort=()=>reject(Error('storage'))
   }catch(e){reject(e)}finally{db.close()}
  }
 })
}
async function loadAlertConfig(){
 if(!window.ReactNativeWebView)return;
 try{
  let saved=await alertPreference();
  if(saved===undefined){
   saved=JSON.parse(localStorage.getItem(alertKey));
   if(saved===null)return;
   if(!validAlertConfig(saved))throw Error('invalid');
   await alertPreference(saved)
  }
  if(!validAlertConfig(saved))throw Error('invalid');
  alertConfig=saved;
  if(!saved.enabled)notifySync(false,true)
 }catch{alertStatus='error'}
}
function alertPlan(state,now,config){
 const items=[],day=dkey(now);
 if(!config.enabled)return items;
 for(const [k,rows] of Object.entries(state.store))for(const n of rows){
  const time=Date.parse(n.detail?.remind);
  if(!n.done&&!n.detail?.priv&&time>+now)items.push({id:'one-'+n.id,day:k,time})
 }
 const time=+new Date(day+'T'+config.time);
 if(config.evening&&time>+now&&state.store[day]?.some(n=>!n.done&&!n.detail?.priv))items.push({id:'evening',day,time});
 return items.sort((a,b)=>a.time-b.time)
}
// Coalesce refreshes without losing an explicit permission request or cancellation.
let requestPermission=false,forceRefresh=false
function notifySync(ask=false,force=false){
 requestPermission=alertConfig.enabled&&(requestPermission||ask)
 forceRefresh=forceRefresh||force
 clearTimeout(alertTimer)
 alertTimer=setTimeout(()=>{
  if(!window.ReactNativeWebView||(!alertConfig.enabled&&!forceRefresh))return
  let list=[]
  if(alertConfig.enabled){
   if(storageState!=='ready'){requestPermission=false;return}
   if(submitting||restoreBusy){notifySync();return}
   try{list=alertPlan(checkedCurrent(),new Date(),alertConfig)}
   catch{requestPermission=false;window.r105AlertResult('error');return}
  }
  const message={v:2,event:'alerts',enabled:alertConfig.enabled,ask:requestPermission,items:list.slice(0,48)}
  requestPermission=false
  forceRefresh=false
  window.ReactNativeWebView.postMessage(JSON.stringify(message))
 },120)
}
function reminders(){
 panel('本機提醒','<p class="brief" id="alertStatus" role="status"></p><div id="alertLate" hidden><p>手機可能讓提醒晚到，最多約一小時。想要準時，請在系統設定允許「鬧鐘和提醒」。</p>'+btn('exact105','讓提醒準時')+'</div><p>單筆在編輯時填時間。私人或已完成不排程。只顯示一般提示，不傳記事原文。最多安排最近 48 則。手機的勿擾或省電設定可能影響提醒。</p><label class="xline">今日晚間整理 <input id="evening" type="checkbox"></label><label class="xline">時間 <input id="nightTime" type="time"></label><p>只為今天尚有非私人待辦時安排。隔日請開啟記事以更新。</p>'+btn('enable105','允許並套用')+btn('disable105','關閉並取消提醒')+btn('openSettings','開啟系統設定'),config104);
 const ready=!!window.ReactNativeWebView;
 $('#evening').checked=alertConfig.evening;$('#nightTime').value=alertConfig.time;spellTime('#nightTime');
 $('#enable105').disabled=$('#disable105').disabled=!ready;
 async function change(enabled){
  if(!$('#nightTime').value&&enabled)return;
  const x={enabled,evening:$('#evening').checked,time:$('#nightTime').value||'21:00'};
  const on=$('#enable105'),off=$('#disable105'),status=$('#alertStatus');
  on.disabled=off.disabled=true;
  try{await alertPreference(x)}
  catch{status.textContent='設定未存，請檢查可用空間。';return}
  finally{on.disabled=off.disabled=false}
  try{localStorage.setItem(alertKey,JSON.stringify(x))}catch{}
  alertConfig=x;window.r105AlertResult('waiting');notifySync(enabled,true);
  // 記事下方會寫提醒有沒有開，要馬上跟著換。
  if(canChange())renderDay(0)
 }
 listen('enable105',()=>change(true));listen('disable105',()=>change(false));
 listen('openSettings',()=>window.ReactNativeWebView?.postMessage(JSON.stringify({v:2,event:'settings'})));
 listen('exact105',()=>window.ReactNativeWebView?.postMessage(JSON.stringify({v:2,event:'exact'})));
 window.r105AlertResult(ready?alertStatus:'desktop')
}
window.r105AlertResult=state=>{
 // 手機不允許通知時不會響，記事下方也要照實寫。
 const turned=(alertStatus==='denied')!==(state==='denied');
 alertStatus=state;
 if(turned&&canChange())renderDay(0);
 if($('#openSettings'))$('#openSettings').hidden=state!=='denied';
 if($('#alertLate'))$('#alertLate').hidden=state!=='late';
 if($('#alertStatus'))$('#alertStatus').textContent=({desktop:'電腦版只記下時間，不會發出提醒。',waiting:'正在核對…',ready:'已啟用',late:'已啟用',denied:'手機沒有允許通知，記事仍會保存。請到系統設定開啟通知，回來後會自動套用。',off:'目前關閉',error:'系統未確認，請檢查通知設定並重新套用。'})[state]||'尚未核對'
};
window.openR105Day=k=>{
 if(k==='today')k=dkey(new Date());
 if(!isValidKey(k)||storageState!=='ready'||submitting||restoreBusy||sheetOpen||inZoom||inMonth||composing)return;
 rememberDraft();gotoDate(parseKey(k),true)
};
window.r105Back=()=>{
 if(restoreBusy||submitting)return;
 if(sheetOpen||inMonth||inZoom)window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));
 else if(document.activeElement===input)input.blur();
 else if(dkey(current)!==dkey(today))gotoDate(today,true);
 else if(!input.value&&!drafts.size)window.ReactNativeWebView?.postMessage(JSON.stringify({v:2,event:'exitHome'}));
 else {
  // 草稿會跨程序保留，這裡要能直接走到每一份，不能只叫人去找。
  panel('草稿還沒送出','<p>草稿會留在原日期。可以先處理，或直接離開。</p>'+draftDays().map(day=>'<button class="xbtn" data-draft="'+day+'">'+day+'</button>').join('')+btn('leaveNow','離開'));
  for(const el of sheet.querySelectorAll('[data-draft]'))el.onclick=()=>{closeSheet();gotoDate(parseKey(el.dataset.draft),true)};
  listen('leaveNow',()=>{closeSheet();window.ReactNativeWebView?.postMessage(JSON.stringify({v:2,event:'exitHome'}))})
 }
};
document.addEventListener('visibilitychange',()=>{if(!document.hidden)notifySync()});
