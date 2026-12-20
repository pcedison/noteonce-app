function validFact(f){
 if(!f||typeof f!=='object'||Array.isArray(f)||Object.keys(f).some(k=>!['kind','at','amount'].includes(k)))return false;
 if(f.kind==='buy')return isValidKey(f.at)&&(!('amount' in f)||Number.isSafeInteger(f.amount)&&f.amount>=0&&f.amount<=999999999);
 return f.kind==='visit'&&!('amount' in f)&&typeof f.at==='string'&&Number.isFinite(Date.parse(f.at))&&new Date(f.at).toISOString()===f.at
}
function localTime(v){const d=new Date(v);return dkey(d)+'T'+pad(d.getHours())+':'+pad(d.getMinutes())}
function factEditor(f){
 const x=f.note.detail?.fact;
 $('#editWarn').insertAdjacentHTML('beforebegin','<details id="facts"><summary>事件資料 · '+(x?(x.kind==='buy'?'已購':'已預約'):'選填')+'</summary><label>事件 <select id="kind"><option value="">不列入核算</option><option value="buy">已購買</option><option value="visit">已預約</option></select></label><div id="buy"><label>交易日 <input id="buyDay" type="date"></label><label>新台幣（可留空）<input id="amount" inputmode="numeric" type="text"></label></div><label id="visit">預約時間 <input id="visitAt" type="datetime-local"></label><small>只核算本人確認的單一事件。改字後請重新確認，取消預約請改為不列入。</small></details>');
 $('#kind').value=x?.kind||'';$('#buyDay').value=x?.kind==='buy'?x.at:f.k;$('#amount').value=x?.amount??'';$('#visitAt').value=x?.kind==='visit'?localTime(x.at):'';
 function draw(){$('#buy').hidden=$('#kind').value!=='buy';$('#visit').hidden=$('#kind').value!=='visit'}
 $('#kind').onchange=draw;draw();
 if(x)$('#editTa').addEventListener('input',()=>{if($('#editTa').value.trim()!==f.note.text){$('#kind').value='';draw();$('#facts').open=true;$('#editWarn').textContent='原文已改，舊事件已取消選取。請重新確認。'}})
}
function saveFact(n){
 const kind=$('#kind').value;
 if(!kind){if(n.detail)delete n.detail.fact;return true}
 let fact={kind,at:$('#buyDay').value};
 if(kind==='buy'){
  const v=$('#amount').value.trim();
  if(v)fact.amount=/^\d+$/.test(v)?Number(v):NaN;
  if(fact.at>dkey(today))return false
 }else{
  if(!$('#visitAt').value)return false;
  fact.at=new Date($('#visitAt').value).toISOString()
 }
 if(!validFact(fact))return false;
 (n.detail??={}).key??=crypto.randomUUID();n.detail.fact=fact;return true
}
function norm(s){return s.normalize('NFKC').toLowerCase().replace(/配方奶粉?/g,'奶粉').replace(/領貨|取件|快遞/g,'包裹').replace(/牙醫|牙科|洗牙/g,'牙科').replace(/[\s，。、！？?！,.]/g,'')}
function localAnswer(question,entries,now,limit=0){
 const q=norm(question),day=dkey(now),month=q.includes('上月')||q.includes('上個月')?dkey(new Date(now.getFullYear(),now.getMonth()-1,1)).slice(0,7):/這個月|這月|本月/.test(q)?day.slice(0,7):null;
 const type=/預約|掛號|牙科/.test(q)?'visit':/提醒|何時響|送達|包裹/.test(q)?'remind':/買|購|補|多少|花|金額|總計/.test(q)?'buy':'text';
 const topic=q.replace(/我最後一次|最後一次|這個月|上個月|本月|上月|這月|什麼時候|哪一天|哪天|何時|幾號|幾點|有沒有|上一次|上次|下次|最近|之前|總共|多少錢|多少|提醒|送達|購買|預約|買過|買了|花了|金額|總計|被|我|去|拿|是|的|補|買|花|錢|請問|時間|紀錄|記錄|嗎|在/g,'');
 const valid=[],other=[],keys=new Set();let amount=0,missing=0;
 for(const [date,n] of entries){
  if(n.detail?.priv||!topic||!norm(n.text).includes(topic))continue;
  const m=n.detail||{},f=m.fact;
  const at=type==='buy'&&f?.kind==='buy'?f.at:type==='visit'&&f?.kind==='visit'?f.at:type==='remind'?m.remind:type==='text'?date:null;
  const d=at?.length>10?dkey(new Date(at)):at||date;
  if(limit&&(diffDaysKey(day,d)>=limit||d>day)||month&&d.slice(0,7)!==month)continue;
  if(!at||type==='visit'&&Date.parse(at)<+now||type!=='visit'&&type!=='text'&&d>day||type==='remind'&&Date.parse(at)>+now){other.push([date,n]);continue}
  const key=m.key||n.id;if(keys.has(key))continue;keys.add(key);
  if(type==='buy'){if(f.amount==null)missing++;else amount+=f.amount}
  valid.push([date,n,at])
 }
 if(type==='visit'&&other.some(([,n])=>/取消|改期|作廢/.test(n.text))){other.push(...valid.splice(0));return {label:'有取消或改期紀錄，請先核對原文。',valid,other,amount,missing}}
 valid.sort((a,b)=>a[2].localeCompare(b[2])*(type==='visit'?1:-1));
 const first=valid[0],m=first?.[1].detail||{},stamp=s=>s?localTime(s).replace('T',' '):'未知';
 let label=type==='text'?'本機關鍵字 · '+valid.length+' 筆':!first?({buy:'目前找不到已確認的購買紀錄。',visit:'沒有已確認的未來預約。',remind:'查無可核對的提醒時間。送達未知。'})[type]:
 type==='buy'?(month||'全部')+' · 已購 '+valid.length+' 筆，最近 '+first[2]+'\n'+(missing===valid.length?'無可加總金額':'NT$'+amount.toLocaleString('en-US'))+' · 缺額 '+missing+' 筆未計入':
 type==='visit'?'下次預約 '+stamp(first[2])+'，僅依本人紀錄。':
 '寫下 '+stamp(m.created)+'\n排定 '+stamp(m.remind)+'\n勾選 '+stamp(m.doneAt)+'\n送達及實際完成時間未知。';
 if(!topic)label='請提供要查的品項或關鍵字。';
 if(other.length)label+='\n另有 '+other.length+' 筆未採用，請核對原文。';
 return {label,valid,other,amount,missing}
}
