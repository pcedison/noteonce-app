// 存檔要幾毫秒到兩秒。這段時間按下的按鈕先記住，存完照順序補按，不能讓使用者以為沒反應。
// 只補真的還在畫面上、可以按的同一個按鈕。存檔失敗、面板已經換掉或按鈕已經不在，就當作沒按。
// 「復原」的按鈕只有一個，內容會換成別則，所以記住當時那一則的復原，不記按鈕。它最先補，存檔失敗時留到能存的時候再給一次。
const heldTaps=[];let keptUndo=null;
function panelName(b){const s=b.closest('#sheet');return s?s.querySelector('h2,h3')?.textContent||'':null}
function sameButton(b){
 const card=b.closest('.note-card'),data=[...b.attributes].filter(a=>a.name.startsWith('data-')).map(a=>'['+a.name+'="'+CSS.escape(a.value)+'"]').join('');
 // 存檔後清單會重畫，用記事編號找回同一則，不用位置。
 if(card)return()=>listEl.querySelector('.note-card[data-id="'+card.dataset.id+'"] .'+b.classList[0]);
 // 面板重畫後，標題相同的面板裡同代號的按鈕才算數。不比對按鈕文字，因為「大字：開」按完會變成「大字：關」。
 const panel=panelName(b),text=b.textContent,kind=b.classList[0];
 return()=>{
  if(b.isConnected)return b;
  let x=null;
  if(b.id)x=document.getElementById(b.id);
  else if(data)x=document.querySelector(b.localName+data);
  else if(kind){
   // 清單裡沒有代號的按鈕，例如「復原這次」。同類、同文字剛好一個才算數。「已完成 2」的數字會變，而且只有一個，不比對文字。
   const twins=[...document.querySelectorAll(b.localName+'.'+CSS.escape(kind))].filter(y=>kind==='fold104'||y.textContent===text);
   if(twins.length===1)x=twins[0]
  }
  return x&&panelName(x)===panel?x:null
 };
}
// 浮在清單上的「重試」「復原」「保留」按下就消失。連按的第二下會碰到底下的記事，半秒內、同一個位置的不算數。
let lastFloating=null;
document.addEventListener('click',e=>{
 if(!e.isTrusted||!e.detail)return;
 const floating=e.target.closest('#saveStatus button,#toast button,#rollBanner button'),x=lastFloating;
 if(!floating&&x&&e.timeStamp-x.at<500&&Math.hypot(e.clientX-x.x,e.clientY-x.y)<30){e.stopImmediatePropagation();e.preventDefault();return}
 lastFloating=floating&&{at:e.timeStamp,x:e.clientX,y:e.clientY};
},true);
document.addEventListener('click',e=>{
 if(!submitting||restoreBusy||storageState!=='ready'||!e.isTrusted)return;
 e.stopImmediatePropagation();e.preventDefault();
 const b=e.target.closest('button,summary,.note-text,.backdrop');
 if(!b||heldTaps.length>=12)return;
 if(b.id==='toastBtn'){if(toastAction){heldTaps.unshift({undo:toastAction,msg:$('#toastMsg').textContent});toastAction=null;$('#toast').classList.remove('show')}return}
 heldTaps.push({find:sameButton(b),sheet:sheetOpen});
},true);
function replayTaps(){
 if(submitting||!heldTaps.length&&!keptUndo)return;
 // 等存檔的那段程式把畫面更新完再補按。
 setTimeout(()=>{
  if(submitting)return;
  if(!canChange()){keptUndo=heldTaps.find(t=>t.undo)||keptUndo;heldTaps.length=0;return}
  if(keptUndo){const {undo,msg}=keptUndo;keptUndo=null;toast(msg,undo)}
  while(heldTaps.length&&!submitting){
   const tap=heldTaps.shift();
   if(tap.undo){tap.undo.fn();continue}
   // 上一下可能已經換到月曆或打開面板。先更新哪一層能按，被蓋住的就不補。
   updateLayers();
   const b=tap.find();
   if(b&&sheetOpen===tap.sheet&&!b.disabled&&b.getClientRects().length&&!b.closest('[inert]'))b.click();
  }
 },0);
}
