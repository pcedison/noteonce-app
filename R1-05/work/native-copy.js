// App 內副本。主庫與日誌都在網頁儲存裡，系統清掉時會一起消失，開機便分不出「第一次使用」和「資料不見了」。
// 每次確認存好後，由宿主把同一份完整內容另存到 App 自己的檔案區。主庫永遠優先，副本只在使用者同意後使用。
// 等待只為了併入同一次操作。iOS 一進背景就暫停網頁，不能把送出留到那時才開始。
const COPY_BLOCK=49152,COPY_WAIT=10;
let copyId=Date.now(),copyTurn=Promise.resolve(),copyQueued=false,copyTimer,copyHead,copyState='waiting',startBlank=false,copyOffer=false;
const copyWaiting=new Map(),hosted=()=>!!window.ReactNativeWebView;
window.noteOnceCopyReply=r=>{copyWaiting.get(r?.id)?.(r)};
function askCopies(message,limit=10000){
 return new Promise((resolve,reject)=>{
  const id=++copyId,timer=setTimeout(()=>finish(),limit);
  function finish(r){
   clearTimeout(timer);copyWaiting.delete(id);
   if(['ok','saved'].includes(r?.state))resolve(r);else reject(Error(r?.state||'timeout'))
  }
  copyWaiting.set(id,finish);
  try{window.ReactNativeWebView.postMessage(JSON.stringify({v:2,...message,id}))}catch{finish()}
 })
}
// 內容不符回傳 null。宿主沒有回應則丟出，兩者不能混為一談。
async function readCopy({name,hash,size}){
 const bytes=new Uint8Array(size);
 let at=0,last=false;
 for(let index=0;!last;index++){
  const r=await askCopies({copy:'read',name,index});let part;
  try{part=atob(r.data)}catch{return null}
  if(!part.length||at+part.length>size)return null;
  for(let i=0;i<part.length;i++)bytes[at++]=part.charCodeAt(i);
  last=r.last
 }
 try{
  const raw=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);
  if(at!==size||await digest(raw)!==hash)return null;
  readLibrary(raw);return raw
 }catch{return null}
}
// null 只代表宿主確認沒有任何副本。有檔案卻讀不出完整內容時丟出，不能當成沒有。
async function nativeCopy(){
 if(!hosted())return null;
 const {items,damaged}=await askCopies({copy:'list'});
 for(const item of items){const raw=await readCopy(item);if(raw!==null)return raw}
 if(items.length||damaged)throw Error('unreadable');
 return null
}
// 網頁儲存完全空白時才會走到這裡。確認沒有副本，或使用者明確選擇，才能當成第一次使用。
async function lostLibrary(){
 if(!hosted()||startBlank)return null;
 try{if(await nativeCopy()===null)return null;copyOffer=true;return 'missing'}catch{return 'copy'}
}
async function knownHashes(){
 await openJournal();
 const known=new Set();
 for(const x of (await slotOperation(false,table=>table.getAll())).result)
  for(const hash of x.phase?[x.oldHash,x.newHash,x.targetHash,...x.roots||[]]:[x.before,x.after])if(hash)known.add(hash);
 return known
}
async function sendCopy(raw,hash,replaces,keep){
 // 一次交齊，不逐段等回覆。網頁隨後就算被系統暫停，宿主手上已有全部內容。
 const bytes=new TextEncoder().encode(raw),limit=10000+bytes.length/50;
 const replies=[askCopies({copy:'begin',hash,size:bytes.length,replaces,keep},limit)];
 for(let index=0,start=0;start<bytes.length;index++,start+=COPY_BLOCK){
  let part='';
  for(let i=start;i<Math.min(start+COPY_BLOCK,bytes.length);i+=8192)part+=String.fromCharCode(...bytes.subarray(i,Math.min(i+8192,start+COPY_BLOCK)));
  replies.push(askCopies({copy:'data',index,data:btoa(part),last:start+COPY_BLOCK>=bytes.length},limit))
 }
 await Promise.all(replies)
}
// 前一份還在傳時只排一次，輪到時才讀最新內容，連續變更因此自然合併。
function pushNow(){
 clearTimeout(copyTimer);
 if(copyQueued)return;
 copyQueued=true;
 copyTurn=copyTurn.then(()=>{copyQueued=false;return pushCopy()})
}
function copySync(){
 if(!hosted())return;
 clearTimeout(copyTimer);copyTimer=setTimeout(pushNow,COPY_WAIT)
}
async function pushCopy(){
 // 未確認的變更不進副本。重試成功後會再觸發一次。
 if(!hosted()||storageState!=='ready'||divergence||pendingMutation||baseline==null)return;
 if(submitting||restoreBusy||pendingAdd)return copySync();
 try{
  const raw=baseline,hash=await digest(raw);
  let keep=false;
  if(copyHead===undefined){
   const top=(await askCopies({copy:'list'})).items[0];
   // 只有這個庫自己的歷史版本可以被取代。其他內容一律由使用者決定。
   if(top&&top.hash!==hash&&!(await knownHashes()).has(top.hash)){
    const copy=await readCopy(top);
    if(copy!==null)return askWhichCopy(raw,copy);
    keep=true
   }
   copyHead=top?.hash??null
  }
  if(copyHead!==hash){await sendCopy(raw,hash,copyHead,keep);copyHead=hash}
  noteCopy('saved')
 }catch(e){copyHead=undefined;noteCopy(e.message==='limit'?'limit':'error')}
}
async function askWhichCopy(raw,copy){
 const records=JSON.stringify((await slotOperation(false,table=>table.getAll())).result);
 // 不打斷正在輸入或開著的面板，稍後再問。
 if(sheetOpen||composing||submitting||restoreBusy||pendingAdd||pendingMutation||storageState!=='ready'||baseline!==raw)return copySync();
 divergence={raw,copy,records};noteCopy('waiting');showStorage()
}
function noteCopy(state){
 copyState=state;
 const el=$('#copyNote');
 if(el)el.textContent=({waiting:'App 內副本：正在確認。',saved:'App 內另存一份相同內容，已核對一致。',limit:'內容超過 16 MiB，App 內副本沒有更新。請定期匯出備份。',error:'App 內副本還沒更新，記事本身不受影響。之後會再試。'})[state]
}
function showCopyNote(){
 if(!hosted()||!$('#exportStatus')||$('#copyNote'))return;
 const p=document.createElement('p');p.id='copyNote';p.className='bkFacts';$('#exportStatus').before(p);noteCopy(copyState)
}
// 日誌也已不見或無法核對，因此連同檢查點一起重建。原本留下的內容先另存。
// seen 是記事完好、只有日誌對不上的情況：說明時看到的那份記事與紀錄。說明開著的時候任何一個變了，就不寫，回去重新核對。
// 這時以目前的記事為底，不需要另存。舊的摘要留著，App 內的副本才認得出是同一份。
async function rebuildFromNative(copy,seen=null){
 const relinking=!!seen;
 const state=storageState,live=localStorage.getItem(LS_KEY);
 if(!(relinking?['journal']:['missing','invalid']).includes(state))return false;
 if(relinking||state==='invalid'?live===null:live!==null)return boot();
 try{
  readLibrary(copy);
  await openJournal();
  await exclusiveRestore(async()=>{
  const hash=await digest(copy),rows=JSON.stringify((await slotOperation(false,table=>table.getAll())).result);
  if(relinking&&(live!==seen.raw||rows!==seen.rows))throw Error('changed');
  const roots=relinking?[...new Set([hash,await digest(live),...await knownHashes()])]:[hash];
  if(live!==null&&!relinking)await damagedCopy(live);
  if(rows!=='[]')await damagedCopy(rows);
  await slotOperation(true,(table,pending,abort)=>{
   table.getAll().onsuccess=e=>{
    try{
     if(JSON.stringify(e.target.result)!==rows||localStorage.getItem(LS_KEY)!==live)throw Error('changed');
     table.clear();
     table.put({kind:'mutation',phase:'committed',before:copy,proposed:copy,oldHash:hash,newHash:hash,roots,initial:false,days:[]},MUTATION_KEY).onsuccess=()=>{
      try{localStorage.setItem(LS_KEY,copy);if(localStorage.getItem(LS_KEY)!==copy)throw Error('write')}catch(err){abort(err)}
     }
    }catch(err){abort(err)}
   }
  })
  })
 }catch(err){
  // 內容已經變成別的，不能蓋回去。只收回自己剛寫的。
  try{if(localStorage.getItem(LS_KEY)===copy&&live!==copy){if(live===null)localStorage.removeItem(LS_KEY);else localStorage.setItem(LS_KEY,live)}}catch{}
  if(relinking&&err?.message==='changed'){dropJournal();return boot()}
  dropJournal();return false
 }
 return boot()
}
function offerBlank(){
 panel('還不能確認 App 內副本','<p>這裡目前沒有記事，也讀不到 App 內的副本檔，所以無法判斷是第一次使用，還是原本的記事不見了。</p><p>若以前寫過記事，請先再試一次。從空白開始不會刪除副本檔。</p>'+btn('copyAgain','再試一次')+btn('copyBlank','從空白開始'));
 $('#xclose').textContent='先不處理';
 listen('copyAgain',()=>{closeSheet();$('#retrySave').click()});
 listen('copyBlank',()=>{closeSheet();startBlank=true;boot()})
}
document.addEventListener('visibilitychange',()=>{if(hosted()&&(document.hidden||copyState==='error'))pushNow()});
