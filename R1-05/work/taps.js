// 存檔要幾毫秒到兩秒。這段時間按下的按鈕先記住，存完照順序補按，不能讓使用者以為沒反應。
// 只補真的還在畫面上、可以按的同一個按鈕。存檔失敗、面板已經換掉或按鈕已經不在，就當作沒按。
// 「復原」的按鈕只有一個，內容會換成別則，所以記住當時那一則的復原，不記按鈕。
const heldTaps=[];
const buttonText=b=>b.textContent.replace('✓','').trim();
function panelName(b){const s=b.closest('#sheet');return s?s.querySelector('h2,h3')?.textContent||'':null}
function sameButton(b){
 const card=b.closest('.note-card'),data=[...b.attributes].filter(a=>a.name.startsWith('data-')).map(a=>'['+a.name+'="'+CSS.escape(a.value)+'"]').join('');
 // 存檔後清單會重畫，用記事編號找回同一則，不用位置。
 if(card)return()=>listEl.querySelector('.note-card[data-id="'+card.dataset.id+'"] .'+b.classList[0]);
 // 面板重畫後，同一個面板裡同名的按鈕才算數。不同的詢問畫面可能共用代號。
 const text=buttonText(b),panel=panelName(b);
 return()=>{if(b.isConnected)return b;const x=b.id?document.getElementById(b.id):data?document.querySelector(b.localName+data):null;return x&&buttonText(x)===text&&panelName(x)===panel?x:null};
}
document.addEventListener('click',e=>{
 if(!submitting||restoreBusy||storageState!=='ready'||!e.isTrusted)return;
 e.stopImmediatePropagation();e.preventDefault();
 const b=e.target.closest('button,summary,.note-text');
 if(!b||heldTaps.length>=6)return;
 if(b.id==='toastBtn'){if(toastAction){heldTaps.push({run:toastAction.fn});toastAction=null;$('#toast').classList.remove('show')}return}
 heldTaps.push({find:sameButton(b),sheet:sheetOpen});
},true);
function replayTaps(){
 if(!heldTaps.length||submitting)return;
 // 等存檔的那段程式把畫面更新完再補按。
 setTimeout(()=>{
  while(heldTaps.length&&!submitting){
   if(!canChange()){heldTaps.length=0;return}
   const tap=heldTaps.shift();
   if(tap.run){tap.run();continue}
   const b=tap.find();
   if(b&&sheetOpen===tap.sheet&&!b.disabled&&b.getClientRects().length&&!b.closest('[inert]'))b.click();
  }
 },0);
}
