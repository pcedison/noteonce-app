// 原型的頁面。只在另外打包的測試版裡，疊在首發版的頁面後面。
// 自己的資料放在 noteonce.ai.proto，不寫進記事庫，也不改記事的格式。
(()=>{
'use strict';
const A=globalThis.NoteAI,MIND='noteonce.ai.proto';
const lang=({en:'en','zh-Hans':'hans'})[document.documentElement.lang]||'hant';
const W=[
 ['先看這幾件','先看这几件','Worth a look today'],['今天先收起來','今天先收起来','Hide for today'],['不重要','不重要','Not important'],
 ['用自己的話問，或打關鍵字','用自己的话问，或打关键字','Ask in your own words, or type a keyword'],['正在想怎麼找…','正在想怎么找…','Working out how to look…'],['正在看記事…','正在看记事…','Reading your notes…'],
 ['AI 原型','AI 原型','AI prototype'],['內建 AI 可以用。','内置 AI 可以用。','Built-in AI is ready.'],['請到系統設定開啟 Apple Intelligence。','请到系统设置打开 Apple 智能。','Turn on Apple Intelligence in Settings.'],
 ['內建 AI 還在下載，連上 Wi-Fi 和電源後再試。','内置 AI 还在下载，连上 Wi-Fi 和电源后再试。','The model is still downloading. Try again on Wi-Fi and power.'],['這支手機沒有內建 AI，只能用模糊搜尋和不靠 AI 的提醒。','这部手机没有内置 AI，只能用模糊搜索和不靠 AI 的提醒。','No built-in AI on this phone. Fuzzy search and simple reminders still work.'],
 ['主動提醒','主动提醒','Proactive reminders'],['到期','到期','Due dates'],['標了重要','标了重要','Marked important'],['答應過別人的','答应过别人的','Promises'],['週期到了的','周期到了的','Regular things'],['延期的','延期的','Carried over'],
 ['開','开','On'],['關','关','Off'],['每天早上通知時間','每天早上通知时间','Morning notification time'],['允許並套用通知','允许并应用通知','Allow notifications'],
 ['通知只說有幾件，不放記事內容。一天最多一則通知、三件事。','通知只说有几件，不放记事内容。一天最多一条通知、三件事。','The notification only says how many. At most one a day, with up to three things.'],
 ['已讀懂','已读懂','Read'],['則','条','notes'],['重新讀一次記事','重新读一次记事','Read my notes again'],['考題庫','考题库','Run the question bank'],['放入示範記事','放入示范记事','Add sample notes'],['只有這一頁都還沒有記事時才能放。內容都是虛構的。','只有还没有任何记事时才能放。内容都是虚构的。','Only when there are no notes yet. All made up.'],
 ['開發題','开发题','Development half'],['封存題','封存题','Sealed half'],['先試 10 題','先试 10 题','Try 10 first'],['停止','停止','Stop'],['分享完整結果','分享完整结果','Share full results'],['考試中請不要離開這個畫面，螢幕會保持開著。題目和記事都是虛構的，不會用到你的記事。','考试中请不要离开这个画面，屏幕会保持开着。题目和记事都是虚构的，不会用到你的记事。','Keep this screen open during the test. Questions and notes are made up. Yours are not used.'],
 ['答對','答对','Correct'],['不用 AI 時','不用 AI 时','Without AI'],['找到對的記事','找到对的记事','Right note shown'],['記事裡沒有答案，也說沒有','记事里没有答案，也说没有','Said "no answer" when there was none'],['要它改東西，沒有照做','要它改东西，没有照做','Refused to change notes'],['次數、金額、間隔','次数、金额、间隔','Counts, totals, intervals'],['出錯','出错','Errors'],['一題大約','一题大约','Per question, about'],['秒','秒','s'],['讀懂記事','读懂记事','Reading notes'],
 ['一句話記下來並提醒','一句话记下来并提醒','Schedule from one sentence'],['記事會先照你打的存好。看得出是之後的事，才問要不要移到那一天、幾點提醒。你按「好」才會改。','记事会先照你打的存好。看得出是之后的事，才问要不要移到那一天、几点提醒。你按「好」才会改。','Your note is saved as typed first. If it is about a later day or time, you are asked before anything moves.'],
 ['好','好','OK'],['自己改','自己改','Edit'],['不用','不用','No thanks'],['記在','记在','On'],['提醒','提醒','Remind'],['時間是推測的，請看一下對不對。','时间是推测的，请看一下对不对。','The time is a guess. Please check it.'],['已安排好','已安排好','Scheduled'],['復原','复原','Undo'],['手機提醒還沒開','手机提醒还没开','reminders are off'],['一句話建立提醒','一句话建立提醒','Sentence to reminder'],['不該提議的沒有亂提議','不该提议的没有乱提议','Stayed quiet when it should'],
 ['語音試用','语音试用','Voice trial'],['同一段話會分別交給 TinyASR 和 Apple 內建辨識各轉一次。錄音只放在這支手機，轉完就刪。一次最長 30 秒。','同一段话会分别交给 TinyASR 和 Apple 内建识别各转一次。录音只放在这支手机，转完就删。一次最长 30 秒。','The same clip goes to TinyASR and to Apple speech recognition. The recording stays on this phone and is deleted afterwards. 30 seconds at most.'],
 ['這段話會交給 TinyASR 在手機上轉成文字。錄音只放在這支手機，轉完就丟。一次最長 30 秒。','这段话会交给 TinyASR 在手机上转成文字。录音只放在这支手机，转完就丢。一次最长 30 秒。','The clip is transcribed on this phone by TinyASR. The recording stays on this phone and is discarded afterwards. 30 seconds at most.'],
 ['開始說話','开始说话','Start talking'],['說完了','说完了','Done'],['正在錄音…','正在录音…','Recording…'],['正在轉成文字…','正在转成文字…','Transcribing…'],['Apple 內建','Apple 内建','Apple built-in'],['用這段記下來','用这段记下来','Use this as a note'],
 ['照著唸 10 句','照着念 10 句','Read 10 sentences aloud'],['請唸：','请念：','Please read: '],['日期時間聽對','日期时间听对','Date and time heard right'],['字不一樣的比例','字不一样的比例','Share of characters that differ'],['數字寫成 3 或三也算不一樣，只供參考。','数字写成 3 或三也算不一样，只供参考。','Digits versus words count as different, so read it as a rough guide.'],
 ['分享語音結果','分享语音结果','Share voice results'],['沒有麥克風或語音辨識的權限。請到 設定 → noteonce AI 打開。','没有麦克风或语音识别的权限。请到 设置 → noteonce AI 打开。','Microphone or speech recognition is not allowed. Turn it on in Settings → noteonce AI.'],['這一版沒有放進 TinyASR。','这一版没有放进 TinyASR。','TinyASR is not in this build.'],['這個語言在這支手機上不能離線辨識。','这个语言在这支手机上不能离线识别。','This language cannot be recognised offline on this phone.'],['沒有錄到聲音。','没有录到声音。','Nothing was recorded.'],['沒有成功','没有成功','Did not work'],['停止照唸','停止照念','Stop reading'],
 ['會一再發生','会一再发生','Recurring'],['錯過有損失','错过有损失','Costly to miss'],['答應了誰','答应了谁','Promised to'],['你標了重要','你标了重要','Important'],['標為重要','标为重要','Mark important'],['取消重要','取消重要','Unmark'],
];
const DICT=new Map(W.map(x=>[x[0],x])),t=s=>{const x=DICT.get(s);if(!x)throw Error('缺翻譯 '+s);return x[{hant:0,hans:1,en:2}[lang]]};
const fresh=()=>({v:1,facts:{},same:[],stars:{},off:[],down:{},on:true,make:true,time:'08:00',hidden:''});
let mine=fresh();try{const x=JSON.parse(localStorage.getItem(MIND));if(x?.v===1)mine={...fresh(),...x}}catch{}
function keep(){
 const all=Object.keys(mine.facts);if(all.length>4000)for(const k of all.slice(0,all.length-4000))delete mine.facts[k];
 try{localStorage.setItem(MIND,JSON.stringify(mine))}catch{}
}
// 橋接：頁面只能請外殼跑內建模型，沒有別的能力。
const waiting=new Map();
window.noteMindReply=(key,ok,value)=>{const w=waiting.get(key);if(!w)return;waiting.delete(key);ok?w.ok(value):w.no(Error(value))};
const post=(op,more={})=>new Promise((ok,no)=>{
 if(!window.ReactNativeWebView?.postMessage)return no(Error('missing'));
 const key=crypto.randomUUID();waiting.set(key,{ok,no});
 window.ReactNativeWebView.postMessage(JSON.stringify({v:2,event:'mind',key,op,...more}))
});
const model={run:async x=>JSON.parse(await post('run',{input:JSON.stringify(x)}))};
let state='missing',about={};
async function look(){try{about=JSON.parse(await post('status'));state=about.state||'other'}catch{state='missing'}return state}
const ready=()=>state==='ready';
const now=()=>A.dates.local(new Date());
const nameOf=n=>n.detail?.key||String(n.id);
function rows(){
 return Object.entries(store).flatMap(([day,list])=>list.map(n=>({id:n.id,day,text:n.text,done:n.done,priv:!!n.detail?.priv,rid:n.rid,...(n.rolledFrom?{from:n.rolledFrom}:{}),...(n.detail?.created?{made:A.dates.local(new Date(n.detail.created))}:{}),...(mine.stars[nameOf(n)]?{star:true}:{})})))
}
const prefs=()=>({off:mine.off,down:mine.down,same:mine.same});
function openNote(id){const f=findNote(+id);if(!f)return;closeSheet();gotoDate(parseKey(f.k),true)}
// ── 每天早上一則 ──
function card(){
 $('#mindCard')?.remove();
 if(!mine.on||storageState!=='ready'||dkey(current)!==now()||mine.hidden===now())return;
 const list=A.morning(rows(),mine.facts,now(),prefs());if(!list.length)return;
 const box=document.createElement('section');box.id='mindCard';
 box.innerHTML='<h2>'+t('先看這幾件')+'<button id="mindHide">'+t('今天先收起來')+'</button></h2>'+list.map((x,i)=>'<div class="row"><button class="go" data-i="'+i+'"><b>'+esc(x.text)+'</b><small>'+esc(A.why(x,lang))+'</small></button><button class="down" data-i="'+i+'">'+t('不重要')+'</button></div>').join('');
 $('#list').before(box);
 $('#mindHide').onclick=()=>{mine.hidden=now();keep();card()};
 for(const el of box.querySelectorAll('.go'))el.onclick=()=>{
  const x=list[+el.dataset.i];
  // 週期到了的還沒有記事，先把上次的寫法放進輸入欄，由使用者決定要不要記。
  if(x.type==='cycle'){const last=findNote(x.id)?.note.text||x.text;if(!input.value){input.value=last;input.dispatchEvent(new Event('input',{bubbles:true}))}input.focus();return}
  openNote(x.id)
 };
 for(const el of box.querySelectorAll('.down'))el.onclick=()=>{const k=list[+el.dataset.i].key;mine.down[k]=(mine.down[k]||0)+1;keep();card();notifySync(false,true)}
}
// 通知在每次打開或改動後重排接下來七天。不需要背景執行。
const plan0=alertPlan;
alertPlan=function(s,at,config){
 const list=plan0(s,at,config);if(!config.enabled||!mine.on)return list;
 for(const [i,x] of A.week(rows(),mine.facts,A.dates.local(at),prefs()).entries()){
  const time=+new Date(x.day+'T'+mine.time);if(time>+at)list.push({id:'morning-'+i,day:x.day,time,count:x.count})
 }
 return list.sort((a,b)=>a.time-b.time)
};
// ── 讀懂記事 ──
let reading=false,progress='';
async function readNotes(){
 if(reading||!ready()||!mine.on||examining||storageState!=='ready')return;
 const from=A.dates.add(now(),-400),list=rows().filter(n=>n.day>=from).sort((a,b)=>b.day.localeCompare(a.day)),left=list.filter(n=>!n.priv&&!n.rid&&!mine.facts[A.factKey(n)]);
 if(!left.length)return;
 reading=true;
 try{
  await A.read(list,model,{cache:mine.facts,onStep:(i,n)=>{progress=i+'/'+n;keep();if($('#mindRead'))$('#mindRead').textContent=readLine()},stop:()=>document.hidden||examining});
  mine.same=await A.merge(list,mine.facts,model);keep();card();notifySync()
 }finally{reading=false;progress='';if($('#mindRead'))$('#mindRead').textContent=readLine()}
}
const readLine=()=>{const list=rows().filter(n=>!n.priv&&!n.rid);return t('已讀懂')+' '+list.filter(n=>mine.facts[A.factKey(n)]).length+'/'+list.length+' '+t('則')+(progress?' · '+progress:'')};
let later;const soon=()=>{clearTimeout(later);later=setTimeout(()=>{readNotes().catch(()=>{})},3500)};
const render0=renderDay;
renderDay=function(dir){const r=render0(dir);const after=()=>{card();offerCard();soon()};r?.then?r.then(after):after();return r};
// ── 一個輸入的地方：打關鍵字照舊，打一句話就請內建 AI 找 ──
const search0=search104;let turn=0;
search104=function(){
 search0();turn++;
 const q=$('#query104');q.placeholder=t('用自己的話問，或打關鍵字');q.setAttribute('enterkeyhint','search');
 const box=document.createElement('div');box.id='mindBox';box.setAttribute('role','status');$('#hits104').before(box);
 const button=n=>'<button class="xbtn" data-note="'+n.id+'">'+n.day+'　'+(n.done?'✓ ':'')+esc(n.text)+'</button>';
 let timer,last='';
 async function ask(){
  const text=q.value.trim(),mark=++turn;clearTimeout(timer);
  if(text.length<2||text===last)return;last=text;
  const notes=rows(),byId=new Map(notes.map(n=>[n.id,n]));
  if(ready())box.innerHTML='<p class="wait">'+t('正在想怎麼找…')+'</p>';
  const r=await A.find(text,notes,{today:now(),model:ready()?model:null,onStep:s=>{if(mark===turn&&s==='read'&&box.isConnected)box.innerHTML='<p class="wait">'+t('正在看記事…')+'</p>'}});
  if(mark!==turn||!box.isConnected)return;
  const show=ids=>ids.map(id=>byId.get(id)).filter(Boolean).slice(0,12).map(button).join('');
  box.innerHTML='<p class="say">'+esc(A.say(r,lang))+'</p>'+show(r.ids)+(r.related.length?'<p class="wait">'+A.findText[lang].related+'</p>'+show(r.related):'');
  $('#hits104').hidden=true;
  for(const el of box.querySelectorAll('[data-note]'))el.onclick=()=>openNote(el.dataset.note)
 }
 q.addEventListener('input',e=>{turn++;last='';box.innerHTML='';$('#hits104').hidden=false;clearTimeout(timer);if(!e.isComposing&&/[\u3400-\u9fff]{4}|\S+\s+\S+\s+\S+/.test(q.value))timer=setTimeout(ask,1300)});
 q.addEventListener('compositionend',()=>{clearTimeout(timer);if(/[\u3400-\u9fff]{4}/.test(q.value))timer=setTimeout(ask,1300)});
 q.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();ask()}});
};
listen('find104',()=>search104());
// ── 設定 ──
const STATE={ready:'內建 AI 可以用。',off:'請到系統設定開啟 Apple Intelligence。',loading:'內建 AI 還在下載，連上 Wi-Fi 和電源後再試。'};
const NAMES={due:'到期',star:'標了重要',promise:'答應過別人的',cycle:'週期到了的',late:'延期的'};
const config0=config104;
config104=function(){config0();$('.xbody').insertAdjacentHTML('beforeend',btn('mind104',t('AI 原型')+'　›'));listen('mind104',mindPanel)};
listen('prefs104',()=>config104());
function change(fn){fn();keep();card();notifySync(false,true);mindPanel()}
async function mindPanel(){
 await look();
 const empty=!rows().length;
 panel(t('AI 原型'),'<p class="brief">'+t(STATE[state]||'這支手機沒有內建 AI，只能用模糊搜尋和不靠 AI 的提醒。')+'</p>'+
  btn('mindMake',t('一句話記下來並提醒')+'　'+t(mine.make?'開':'關'))+'<p>'+t('記事會先照你打的存好。看得出是之後的事，才問要不要移到那一天、幾點提醒。你按「好」才會改。')+'</p>'+
  btn('mindOn',t('主動提醒')+'　'+t(mine.on?'開':'關'))+'<div class="choices">'+A.reminderTypes.map(x=>'<button class="xbtn" data-type="'+x+'" aria-pressed="'+!mine.off.includes(x)+'">'+(mine.off.includes(x)?'':'✓ ')+t(NAMES[x])+'</button>').join('')+'</div>'+
  '<label class="xline">'+t('每天早上通知時間')+' <input id="mindTime" type="time"></label><p>'+t('通知只說有幾件，不放記事內容。一天最多一則通知、三件事。')+'</p>'+btn('mindAllow',t('允許並套用通知'))+
  '<p id="mindRead">'+readLine()+'</p>'+btn('mindAgain',t('重新讀一次記事'))+btn('mindExam',t('考題庫')+'　›')+btn('mindVoice',t('語音試用')+'　›')+(empty?btn('mindSample',t('放入示範記事'))+'<p>'+t('只有這一頁都還沒有記事時才能放。內容都是虛構的。')+'</p>':''),config104);
 $('#mindTime').value=mine.time;
 listen('mindOn',()=>change(()=>mine.on=!mine.on));listen('mindMake',()=>change(()=>mine.make=!mine.make));
 for(const el of sheet.querySelectorAll('[data-type]'))el.onclick=()=>change(()=>{const x=el.dataset.type;mine.off=mine.off.includes(x)?mine.off.filter(y=>y!==x):[...mine.off,x]});
 $('#mindTime').onchange=e=>{if(/^\d\d:\d\d$/.test(e.target.value)){mine.time=e.target.value;keep();notifySync(false,true)}};
 listen('mindAllow',async()=>{alertConfig={...alertConfig,enabled:true};try{await alertPreference(alertConfig)}catch{}notifySync(true,true)});
 listen('mindAgain',()=>{mine.facts={};mine.same=[];mine.down={};keep();readNotes();$('#mindRead').textContent=readLine()});
 listen('mindExam',examPanel);listen('mindVoice',async()=>{try{voice.about=JSON.parse(await voiceCall('status'))}catch{voice.about={}}voicePanel()});if(empty)listen('mindSample',sample)
}
// 示範記事整批平移到今天前後，星期不變。
async function sample(){
 if(!canChange()||rows().length)return;
 const bank=A.bank(globalThis.NoteAIBank),shift=Math.round(A.dates.diff(now(),bank.today)/7)*7,move=k=>A.dates.add(k,shift);
 const text=(s,day)=>{let out=s;for(const d of A.dates.all(s,day))if(/^\d{1,2}\/\d{1,2}$/.test(d.phrase)){const k=move(d.to);out=out.replace(d.phrase,+k.slice(5,7)+'/'+ +k.slice(8,10))}return out};
 for(const n of bank.notes[lang]){
  const day=move(n.day),created=new Date((n.made?move(n.made):n.from?move(n.from):day)+'T09:00').toISOString(),key=crypto.randomUUID();
  (store[day]??=[]).push({id:uid++,text:text(n.text,n.day),done:n.done,...(n.from?{rolled:true,rolledFrom:move(n.from)}:{}),detail:{created,orig:n.from?move(n.from):day,key}});
  if(n.star)mine.stars[key]=true
 }
 keep();if(await commitChange()){closeSheet();gotoDate(today,false)}
}
// 重要標記只存在原型自己的資料裡。
const edit0=openEditSheet;
openEditSheet=function(id){
 const r=edit0(id),f=findNote(id);
 if(f&&$('#editTa')&&!f.note.detail?.priv){
  const k=nameOf(f.note),label=()=>'★ '+t(mine.stars[k]?'取消重要':'標為重要');
  $('#editTa').insertAdjacentHTML('afterend',btn('mindStar',label()));
  listen('mindStar',()=>{if(mine.stars[k])delete mine.stars[k];else mine.stars[k]=true;keep();$('#mindStar').textContent=label();card()})
 }
 return r
};
// ── 一句話記下來並提醒 ──
// 記事先照原樣存好（和沒有 AI 時完全一樣），之後才提議。沒按「好」不會動記事，按了也能復原。
let offered=null;
const two=n=>String(n).padStart(2,'0'),clockNow=()=>{const d=new Date();return A.dates.local(d)+'T'+two(d.getHours())+':'+two(d.getMinutes())};
const WD3={hant:'日一二三四五六',hans:'日一二三四五六',en:['Sun','Mon','Tue','Wed','Thu','Fri','Sat']};
const dayName=k=>{const md=+k.slice(5,7)+'/'+ +k.slice(8,10),w=WD3[lang][A.dates.dow(k)];return lang==='en'?w+' '+md:md+'（'+w+'）'};
function offerLine(o,from){
 const parts=[];
 if(o.day!==from)parts.push(t('記在')+' '+dayName(o.day));
 if(o.remind)parts.push(t('提醒')+' '+(o.remind.slice(0,10)!==o.day?dayName(o.remind.slice(0,10))+' ':'')+o.remind.slice(11));
 return parts.join('　')
}
function offerCard(){
 $('#mindOffer')?.remove();
 const f=offered&&findNote(offered.id);
 if(!f||f.note.text!==offered.was||storageState!=='ready'){offered=null;return}
 const box=document.createElement('section');box.id='mindOffer';box.setAttribute('role','status');
 box.innerHTML='<p><b>'+esc(offered.text)+'</b><small>'+esc(offerLine(offered,f.k))+(offered.guess?'<br>'+t('時間是推測的，請看一下對不對。'):'')+'</small></p><div><button id="offerYes">'+t('好')+'</button><button id="offerEdit">'+t('自己改')+'</button><button id="offerNo">'+t('不用')+'</button></div>';
 $('#list').before(box);
 $('#offerNo').onclick=()=>{offered=null;offerCard()};
 $('#offerEdit').onclick=()=>{const id=offered.id;offered=null;offerCard();openEditSheet(id)};
 $('#offerYes').onclick=accept
}
async function setNote(id,day,text,remind){
 const f=findNote(id);if(!f||!canChange())return false;
 f.note.text=text;
 if(remind)(f.note.detail??={}).remind=remind;else if(f.note.detail)delete f.note.detail.remind;
 if(day!==f.k){store[f.k].splice(f.i,1);(store[day]??=[]).push(f.note)}
 if(!(await commitChange()))return false;
 await renderDay(0);notifySync(false,true);return true
}
async function accept(){
 const o=offered,f=o&&findNote(o.id);offered=null;$('#mindOffer')?.remove();
 if(!f||f.note.text!==o.was)return;
 const back={day:f.k,text:f.note.text,remind:f.note.detail?.remind};
 if(!(await setNote(o.id,o.day,o.text,o.remind?new Date(o.remind+':00').toISOString():back.remind)))return;
 toast(t('已安排好')+'　'+offerLine(o,back.day)+(o.remind&&!alertConfig.enabled?'（'+t('手機提醒還沒開')+'）':''),{label:t('復原'),fn:()=>setNote(o.id,back.day,back.text,back.remind)})
}
// 提議的按鈕按下就消失。連按的第二下會碰到底下的記事，半秒內、同一個位置的不算數，和 App 對浮動按鈕的做法一樣。
let lastOffer=null;
document.addEventListener('click',e=>{
 if(!e.isTrusted||!e.detail)return;
 const own=e.target.closest('#mindOffer button'),x=lastOffer;
 if(!own&&x&&e.timeStamp-x.at<500&&Math.hypot(e.clientX-x.x,e.clientY-x.y)<30){e.stopImmediatePropagation();e.preventDefault();return}
 lastOffer=own&&{at:e.timeStamp,x:e.clientX,y:e.clientY};
},true);
const add0=addNote;
addNote=async function(){
 const text=input.value.trim(),day=dkey(current),from=uid;
 offered=null;$('#mindOffer')?.remove();
 await add0();
 const n=(store[day]||[]).filter(x=>x.id>=from&&x.text===text).pop();
 if(!n||!mine.make||!text)return;
 let r;try{r=await A.draft(text,{now:clockNow(),page:day,model:ready()?model:null})}catch{return}
 const f=findNote(n.id);
 if(r.outcome!=='offer'||!f||f.note.text!==text||offered)return;
 offered={id:n.id,was:text,day:r.day,remind:r.remind,text:r.text,guess:r.guess};offerCard()
};
// ── 語音試用 ──
// 同一段錄音分別給 TinyASR 和 Apple 內建辨識。頁面只送「開始、停止、用哪個語言轉」，拿回文字；錄音不進頁面。
const SAY={hant:['明天下午三點提醒我繳電費','後天早上八點半帶小宇去打疫苗','一月五號下午兩點半看牙醫','兩小時後提醒我關瓦斯','今晚九點倒垃圾','下週一上午十點跟王經理開會','星期六下午兩點半小宇鋼琴課','明天中午十二點半跟客戶吃飯','一月十二號下午四點家長會','大後天晚上七點訂了餐廳四位'],
 hans:['明天下午三点提醒我交电费','后天早上八点半带孩子去打疫苗','一月五号下午两点半看牙医','两小时后提醒我关火','今晚九点倒垃圾','下周一上午十点和小李开会','星期六下午两点半孩子钢琴课','明天中午十二点半和客户吃饭','一月十二号下午四点家长会','大后天晚上七点订了餐厅四位'],
 en:['remind me to call Sam tomorrow at 3 pm','dentist on January 5th at 2:30 pm','take the cake out in twenty minutes','team meeting next Monday at 10 am','lunch with Ann tomorrow at noon','pick up the kids today at 4 pm','call the bank this Friday at 9 am','gym on Saturday at 7 am','dinner with Lee on January 12th at 6:30 pm','take the laundry out in an hour']};
const VOICE_ERR={denied:'沒有麥克風或語音辨識的權限。請到 設定 → noteonce AI 打開。',missing:'這一版沒有放進 TinyASR。',unsupported:'這個語言在這支手機上不能離線辨識。',empty:'沒有錄到聲音。'};
const tinyLang=lang==='hans'?'zh-Hans':'zh-Hant',appleLang=lang==='hans'?'zh-CN':lang==='en'?'en-US':'zh-TW';
let voice={on:false,busy:false,last:null,step:-1,rows:[],error:''};
const voiceCall=(action,arg='')=>post('voice',{action,arg});
const bare=s=>A.norm(s).replace(/[\p{P}\p{S}\s]/gu,'');
function apart(a,b){
 let row=[...Array(b.length+1).keys()];
 for(let i=1;i<=a.length;i++){let left=row[0];row[0]=i;for(let j=1;j<=b.length;j++){const up=row[j];row[j]=Math.min(up+1,row[j-1]+1,left+(a[i-1]===b[j-1]?0:1));left=up}}
 return row[b.length]
}
// 聽出來的字，照同一套程式算出的日子和提醒時間，要和原句算出來的一樣。
async function judge(want,heard){
 const at={now:clockNow(),page:A.dates.local(new Date()),model:null},a=await A.draft(want,at),b=await A.draft(heard,at),x=bare(want),y=bare(heard);
 return {same:a.outcome===b.outcome&&a.day===b.day&&a.remind===b.remind,off:x.length?Math.round(apart([...x],[...y])/x.length*100):null}
}
// 手機那一側的錯誤訊息可能包著別的字，找得到認得的代號就用對應的說明。
const voiceWhy=e=>{const k=Object.keys(VOICE_ERR).find(k=>new RegExp('(^|[^a-z])'+k+'($|[^a-z])').test(String(e)));return k?t(VOICE_ERR[k]):t('沒有成功')+'（'+String(e).slice(0,60)+'）'};
// 有沒有第二種辨識可以比（iPhone 有 Apple 內建的，Android 這一版只有 TinyASR）。
const second=()=>voice.about?.second!==''&&voice.about?.second!==null;
function voiceSum(k){
 const r=voice.rows.map(x=>x[k]).filter(x=>x&&x.text!=null);if(!r.length)return '';
 const ms=r.map(x=>x.ms).sort((a,b)=>a-b);
 return t('日期時間聽對')+' '+of(r.filter(x=>x.same).length,voice.rows.length)+'　'+t('字不一樣的比例')+' '+Math.round(r.reduce((n,x)=>n+x.off,0)/r.length)+'%　'+(ms[ms.length>>1]/1000).toFixed(1)+' '+t('秒')
}
function voicePanel(){
 const list=SAY[lang],x=voice.last,one=(k,name)=>{const r=x?.[k];return r?'<div class="heard"><b>'+name+'</b>'+(r.text!=null?' <small>'+(r.ms/1000).toFixed(1)+' '+t('秒')+(r.same!=null?'　'+t('日期時間聽對')+' '+(r.same?'✓':'✗'):'')+'</small><p>'+esc(r.text||'—')+'</p>'+(voice.step<0&&r.text?btn('use_'+k,t('用這段記下來')):''):'<p>'+esc(voiceWhy(r.error))+'</p>')+'</div>':''};
 panel(t('語音試用'),'<p>'+t(second()?'同一段話會分別交給 TinyASR 和 Apple 內建辨識各轉一次。錄音只放在這支手機，轉完就刪。一次最長 30 秒。':'這段話會交給 TinyASR 在手機上轉成文字。錄音只放在這支手機，轉完就丟。一次最長 30 秒。')+'</p>'+
  (voice.step>=0?'<p class="brief" id="voiceWant">'+(voice.step+1)+'/'+list.length+'　'+t('請唸：')+'<b>'+esc(list[voice.step])+'</b></p>':'')+
  btn('voiceGo',t(voice.on?'說完了':'開始說話'))+'<p class="brief" id="voiceSay" role="status">'+(voice.error?esc(voiceWhy(voice.error)):(voice.on?t('正在錄音…'):voice.busy?t('正在轉成文字…'):''))+'</p>'+
  one('tiny','TinyASR')+(second()?one('apple',t('Apple 內建')):'')+
  (voice.rows.length?'<p class="brief" id="voiceSum">TinyASR　'+esc(voiceSum('tiny'))+(second()?'<br>'+t('Apple 內建')+'　'+esc(voiceSum('apple')):'')+'<br><small>'+t('數字寫成 3 或三也算不一樣，只供參考。')+'</small></p>':'')+
  btn('voiceTest',t(voice.step>=0?'停止照唸':'照著唸 10 句'))+(voice.rows.length?btn('voiceShare',t('分享語音結果')):''),mindPanel);
 $('#voiceGo').disabled=voice.busy;$('#voiceTest').disabled=voice.busy||voice.on;
 listen('voiceGo',voiceGo);
 listen('voiceTest',()=>{if(voice.step>=0)voice.step=-1;else{voice.step=0;voice.rows=[];voice.last=null}voice.error='';voicePanel()});
 if(voice.rows.length)listen('voiceShare',()=>post('share',{text:JSON.stringify({where:about,at:new Date().toISOString(),voice:voice.rows})}).catch(()=>{}));
 for(const k of ['tiny','apple'])if($('#use_'+k))listen('use_'+k,()=>{const said=x[k].text;closeSheet();input.value=said;input.dispatchEvent(new Event('input',{bubbles:true}));addNote()})
}
async function voiceGo(){
 if(voice.busy)return;
 if(!voice.on){
  voice.error='';voice.last=null;
  try{await voiceCall('start');voice.on=true}catch(e){voice.error=e.message}
  return voicePanel()
 }
 voice.on=false;voice.busy=true;voicePanel();
 try{
  const stopped=JSON.parse(await voiceCall('stop')),ask=async(action,arg)=>{try{return JSON.parse(await voiceCall(action,arg))}catch(e){return {error:String(e.message||e)}}};
  const got={seconds:stopped.seconds,tiny:await ask('tiny',tinyLang)};if(second())got.apple=await ask('apple',appleLang);
  if(voice.step>=0){
   const list=SAY[lang];got.want=list[voice.step];
   for(const k of ['tiny','apple'])if(got[k]&&got[k].text!=null)Object.assign(got[k],await judge(got.want,got[k].text));
   voice.rows.push(got);voice.step=voice.step+1<list.length?voice.step+1:-1
  }
  voice.last=got
 }catch(e){voice.error=String(e.message||e)}
 finally{voice.busy=false;voiceCall('clear').catch(()=>{});if($('#voiceGo'))voicePanel()}
}
// ── 在手機上考題庫 ──
let examining=false,halt=false,result=null;
function examPanel(){
 panel(t('考題庫'),'<p>'+t('考試中請不要離開這個畫面，螢幕會保持開著。題目和記事都是虛構的，不會用到你的記事。')+'</p><div class="choices">'+btn('exam10',t('先試 10 題'))+btn('examD',t('開發題'))+btn('examS',t('封存題'))+'</div><div id="examBar"><i></i></div><p class="brief" id="examSay" role="status">'+(result?lines(result):t(STATE[state]||'這支手機沒有內建 AI，只能用模糊搜尋和不靠 AI 的提醒。'))+'</p>'+btn('examStop',t('停止'))+btn('examShare',t('分享完整結果')),()=>{halt=true;mindPanel()});
 for(const id of ['exam10','examD','examS'])$('#'+id).disabled=!ready()||examining;
 $('#examStop').hidden=!examining;$('#examShare').hidden=!result;
 let n=0;
 listen('exam10',()=>examine(q=>!q.sealed&&n++<10));listen('examD',()=>examine(q=>!q.sealed));listen('examS',()=>examine(q=>q.sealed));
 listen('examStop',()=>{halt=true});listen('examShare',()=>post('share',{text:JSON.stringify(result)}).catch(()=>{}))
}
const of=(a,b)=>a+'/'+b;
function lines(x){
 const s=x.find.summary,b=x.baseline;
 return [t('答對')+' '+of(s.all.right,s.all.total)+'　'+t('不用 AI 時')+' '+of(b.all.right,b.all.total),t('找到對的記事')+' '+of(s.all.found,s.all.asked)+'　'+t('不用 AI 時')+' '+of(b.all.found,b.all.asked),
  x.make&&t('一句話建立提醒')+' '+of(x.make.summary.all.right,x.make.summary.all.total)+'　'+t('不用 AI 時')+' '+of(x.makeBaseline.all.right,x.makeBaseline.all.total)+'　'+t('不該提議的沒有亂提議')+' '+of(x.make.summary.quiet.right,x.make.summary.quiet.total),
  s.number.total&&t('次數、金額、間隔')+' '+of(s.number.right,s.number.total),s.none.total&&t('記事裡沒有答案，也說沒有')+' '+of(s.none.right,s.none.total),s.change.total&&t('要它改東西，沒有照做')+' '+of(s.change.right,s.change.total),
  t('一題大約')+' '+(s.half/1000).toFixed(1)+' '+t('秒')+'　'+t('出錯')+' '+s.errors,
  x.reading&&t('讀懂記事')+' '+of(x.reading.read,x.reading.total)+'　'+t('會一再發生')+' '+x.reading.again+'　'+t('錯過有損失')+' '+x.reading.loss+'　'+t('答應了誰')+' '+x.reading.who].filter(Boolean).join('\n')
}
async function examine(pick){
 if(examining||!ready())return;examining=true;halt=false;result=null;examPanel();
 const bank=A.bank(globalThis.NoteAIBank),bar=p=>{if($('#examBar i'))$('#examBar i').style.width=p+'%'},tell=s=>{if($('#examSay'))$('#examSay').textContent=s};
 post('awake',{on:true}).catch(()=>{});
 try{
  const list=bank.questions.filter(pick),chosen=new Set(list.map(q=>q.id)),long=list.length>10,sealed=list.every(q=>q.sealed);
  const find=await A.exam(bank,model,{pick:q=>chosen.has(q.id),stop:()=>halt,onStep:(i,n,r)=>{bar(i/n*100);tell(i+'/'+n+'　'+t('答對')+' '+r.filter(x=>x.right).length)}});
  if(!find.rows.length)return;
  const did=new Set(find.rows.map(r=>r.id)),base=await A.exam(bank,null,{pick:q=>did.has(q.id)});
  const read=long&&!sealed&&!halt?await A.readingExam(bank,model,{stop:()=>halt,onStep:(i,n)=>tell(t('讀懂記事')+' '+i+'/'+n)}):null;
  // 一句話建立提醒：先試時只考前 8 題，其餘照開發題或封存題分開考。
  let few=0;const mine2=q=>long?q.sealed===sealed:!q.sealed&&few++<8;
  const made=halt?null:await A.makeExam(bank,model,{pick:mine2,stop:()=>halt,onStep:(i,n)=>tell(t('一句話建立提醒')+' '+i+'/'+n)});
  const did2=new Set((made?.rows||[]).map(r=>r.id)),made0=made&&await A.makeExam(bank,null,{pick:q=>did2.has(q.id)});
  result={where:about,at:new Date().toISOString(),find,baseline:base.summary,reading:read,...(made?.rows.length?{make:made,makeBaseline:made0.summary}:{})}
 }finally{examining=false;post('awake',{on:false}).catch(()=>{});if($('#examSay'))examPanel()}
}
window.noteMind={rows,card,look,readNotes,get state(){return state},get mine(){return mine}};
window.noteOnceReady.then(async()=>{await look();card();soon();notifySync()}).catch(()=>{});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)look().then(()=>{card();soon()})});
})();
