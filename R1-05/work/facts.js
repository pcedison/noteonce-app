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
// A model may suggest a literal topic and intent, never an answer, amount,
// date, note id or mutation. Time and evidence are always computed locally.
function validatePlan(question,raw){
 if(typeof raw!=='string'||raw.length>512)return null
 try{
  const p=JSON.parse(raw),q=norm(question)
  if(!p||Object.keys(p).sort().join()!=='intent,topic'||!['buy','visit','remind','text'].includes(p.intent))return null
  if(typeof p.topic!=='string'||p.topic.length>64||!question.includes(p.topic))return null
  const topic=norm(p.topic)
  if(!topic||!q.includes(topic)||topic.length<2||!/^[\p{L}\p{N}]+$/u.test(topic))return null
  if(/不是|沒有|沒買|取消|作廢|不曾|未買|不要/.test(q))return null
  if(/^(?:\d+|今年|去年|上月|本月|這個月|上個月|本週|上週|今天|昨天|前天|總計|金額|多少錢|多少|花費|消費|購買|時間|帳單)$/.test(topic))return null
  return {intent:p.intent,topic}
 }catch{return null}
}
function localAnswer(question,entries,now,limit=0,raw=null){
 let q=norm(question)
 const day=dkey(now),y=now.getFullYear(),m0=now.getMonth()
 const stop=label=>({label,valid:[],other:[],amount:0,missing:0})
 if(![0,30,90].includes(limit))return stop('請重新選擇查詢範圍。')
 const windows=q.match(/(?:最近|近|過去)(?:30|90)天/g)||[]
 if(windows.length>1)return stop('一次只查一個期間。')
 if(windows.length){
  limit=Math.min(limit||90,Number(windows[0].match(/\d+/)[0]))
  q=q.replace(windows[0],'')
 }
 if(/以及|還有另一|分別|加起來各|或是|不含|扣掉|扣除|不算/.test(q)||/[、+＋&＆]/.test(question))
  return stop('請一次查一個主題，複合條件請核對原文。')
 const dates=q.match(/上個月|上月|這個月|這月|本月|今年|去年|昨天|今天|前天|上週|本週|這週|上星期|這星期/g)||[]
 if(dates.length>1||windows.length&&dates.length||/[零一二兩三四五六七八九十百半]+個?(?:月|年|天|週|星期)|禮拜|最近\d|本季|月初|月底|年初|年底|前幾|這幾|\d+[年月日天週]|上上|前年|上季|本季|去年底|去年初|下月|下個月|下週|明年|近幾|過去|上個禮拜|\d{4}[-/]/.test(q))
  return stop('請選一個時間範圍，例如本月、上月、今年或去年。')
 if(/沒有(?!有)|沒買|沒去|不曾|未買|不是|別算|不要|排除|除了|尚未/.test(q.replace(/有沒有|沒有完成/g,'')))
  return stop('否定或排除條件需要核對原文，請改用關鍵字搜尋。')
 const when=dates[0]||'',month=/月/.test(when)?dkey(new Date(y,m0-(when[0]==='上'?1:0),1)).slice(0,7):/年/.test(when)?String(y-(when==='去年'?1:0)):null
 const delta=({今天:0,昨天:1,前天:2})[when]
 const week=/週|星期/.test(when)?(now.getDay()+6)%7+(when[0]==='上'?7:0):null
 const pending=/^(?:幫我|整理|列出|查詢|查看|我|還有|有|哪些|什麼|幾件|事|事情|一直|的|項目|記事)*(?:待辦|沒做完|未完成|沒完成|沒有完成)(?:事項|項目|的|記事|事情|事|有哪些|清單|嗎|呢)*$/.test(q.replace(when,''))
 const plan=validatePlan(question,raw)
 const intent=/預約|掛號/.test(q)?'visit':/提醒|何時響|送達/.test(q)?'remind':/買|購|補|多少錢|花了|金額|總計|支出|消費|開銷/.test(q)?'buy':null
 const type=pending?'pending':intent||plan?.intent||(/牙科/.test(q)?'visit':/包裹/.test(q)?'remind':/多少|花/.test(q)?'buy':'text')
 const literal=q.replace(when,'').replace(/^(請問)?下一次(?=.*(?:預約|掛號))/,'$1下次').replace(/的記事$/,'').replace(/我最後一次|最後一次|第幾次|多少次|幾次|什麼時候|哪一天|哪天|何時|幾號|幾點|有沒有|上一次|上次|下次|最近|之前|總共|一共|多少錢|多少|提醒|送達|購買|預約|掛號|買過|買了|花了|花費|金額|總計|支出|開銷|消費|請問|幫我查|幫我找|被|我|去|拿|是|的|補|買|錢|時間|紀錄|記錄|嗎|在/g,'').replace(/花$/,'')
 // Never drop a product qualifier (e.g. 無糖) to fit a shorter model topic.
 const remainder=plan?literal.replace(plan.topic,'').replace(/帳單|哪一日|付清|支付|付款|結帳|怎麼|寫了什麼|寫了|什麼|有關|相關|查一下|一下|幫忙|找出|關於|查詢|查|有|在|何日|哪裡|記了|付了|付|了/g,''):literal
 const topic=plan&&(!intent||plan.intent===intent)&&!remainder?plan.topic:literal
 const valid=[],other=[],keys=new Set();let amount=0,missing=0;
 for(const [date,n] of entries){
  if(n.detail?.priv||(pending?n.done:!topic||!norm(n.text).includes(topic)))continue;
  const m=n.detail||{},f=m.fact;
  const at=type==='buy'&&f?.kind==='buy'?f.at:type==='visit'&&f?.kind==='visit'?f.at:type==='remind'?m.remind:(type==='text'||pending)?date:null;
  const d=at?.length>10?dkey(new Date(at)):at||date;
  const age=diffDaysKey(day,d)
  if(limit&&(age>=limit||age<0)||month&&!d.startsWith(month)||delta!=null&&age!==delta||week!=null&&(age>week||age<=week-7))continue;
  if(!at||type==='visit'&&Date.parse(at)<+now||type!=='visit'&&type!=='text'&&!pending&&d>day||type==='remind'&&Date.parse(at)>+now){other.push([date,n]);continue}
  const key=m.key||n.id;if(keys.has(key))continue;keys.add(key);
  if(type==='buy'){if(f.amount==null)missing++;else amount+=f.amount}
  valid.push([date,n,at])
 }
 if(type==='visit'&&other.some(([,n])=>/取消|改期|作廢/.test(n.text))){other.push(...valid.splice(0));return {label:'有取消或改期紀錄，請先核對原文。',valid,other,amount,missing}}
 valid.sort((a,b)=>a[2].localeCompare(b[2])*(type==='visit'?1:-1));
 const first=valid[0],m=first?.[1].detail||{},stamp=s=>s?localTime(s).replace('T',' '):'未知';
 let label=type==='text'?'本機關鍵字 · '+valid.length+' 筆':!first?({buy:'目前找不到已確認的購買紀錄。',visit:'沒有已確認的未來預約。',remind:'查無可核對的提醒時間。送達未知。'})[type]:
 type==='buy'?(when||'全部')+' · 已購 '+valid.length+' 筆，最近 '+first[2]+'\n'+(missing===valid.length?'無可加總金額':'NT$'+amount.toLocaleString('en-US'))+' · 缺額 '+missing+' 筆未計入':
 type==='visit'?'下次預約 '+stamp(first[2])+'，僅依本人紀錄。':
 '寫下 '+stamp(m.created)+'\n排定 '+stamp(m.remind)+'\n勾選 '+stamp(m.doneAt)+'\n送達及實際完成時間未知。';
 if(limit)label='近 '+limit+' 天 · '+label;
 if(pending)label=(when||'全部日期')+' · 未完成 '+valid.length+' 筆（排除私人）';
 else if(!topic)label='請提供要查的品項或關鍵字。';
 if(other.length)label+='\n另有 '+other.length+' 筆未採用，請核對原文。';
 return {label,valid,other,amount,missing,pending}
}
// Consume only a spec issued by the question-only guard. No topic/intent re-extraction.
function answerQuerySpec(spec,entries,now){
 const stop=label=>({label,valid:[],other:[],amount:0,missing:0,pending:false,answerComputed:false,source:'none'})
 const p=typeof querySpecDetails==='function'?querySpecDetails(spec):null
 if(!p||!(now instanceof Date)||!Number.isFinite(+now)||!Array.isArray(entries))return stop('請重新確認查詢。')
 const type=p.intent,pending=type==='pending',when=p.period,limit=p.limit
 const day=dkey(now),y=now.getFullYear(),m0=now.getMonth()
 const month=/月/.test(when)?dkey(new Date(y,m0-(when[0]==='上'?1:0),1)).slice(0,7):/年/.test(when)?String(y-(when==='去年'?1:0)):null
 const delta=({今天:0,昨天:1,前天:2})[when],week=/週|星期/.test(when)?(now.getDay()+6)%7+(when[0]==='上'?7:0):null
 // Only whole unquoted category words receive the guard's fixed, audited aliases.
 // Qualified/brand/quoted subjects retain a single complete literal term.
 const literal=s=>s.normalize('NFKC').toLowerCase(),terms=p.matcherTerms.map(literal)
 const valid=[],other=[],keys=new Set();let amount=0,missing=0
 for(const row of entries){
  if(!Array.isArray(row)||row.length<2)continue
  const [date,n]=row
  if(!n||typeof n.text!=='string'||n.detail?.priv||(pending?n.done:!terms.length||!terms.some(t=>literal(n.text).includes(t))))continue
  const m=n.detail||{},f=m.fact
  const at=type==='buy'&&f?.kind==='buy'&&validFact(f)?f.at:type==='visit'&&f?.kind==='visit'&&validFact(f)?f.at:type==='remind'&&typeof m.remind==='string'&&Number.isFinite(Date.parse(m.remind))?m.remind:(type==='text'||pending)?date:null
  const d=at?.length>10?dkey(new Date(at)):at||date
  if(typeof d!=='string'||!Number.isFinite(Date.parse(d)))continue
  const age=diffDaysKey(day,d)
  if(limit&&(age>=limit||age<0)||month&&!d.startsWith(month)||delta!=null&&age!==delta||week!=null&&(age>week||age<=week-7))continue
  if(!at||type==='visit'&&Date.parse(at)<+now||type!=='visit'&&type!=='text'&&!pending&&d>day||type==='remind'&&Date.parse(at)>+now){other.push([date,n]);continue}
  const key=m.key||n.id;if(keys.has(key))continue;keys.add(key)
  if(type==='buy'){if(f.amount==null)missing++;else amount+=f.amount}
  valid.push([date,n,at])
 }
 if(type==='visit'&&other.some(([,n])=>/取消|改期|作廢/.test(n.text))){
  other.push(...valid.splice(0));return {label:'有取消或改期紀錄，請先核對原文。',valid,other,amount,missing,pending,answerComputed:true,source:p.source}
 }
 valid.sort((a,b)=>a[2].localeCompare(b[2])*(type==='visit'?1:-1))
 const first=valid[0],m=first?.[1].detail||{},stamp=s=>s?localTime(s).replace('T',' '):'未知'
 let label=type==='text'?'本機關鍵字 · '+valid.length+' 筆':!first?({buy:'目前找不到已確認的購買紀錄。',visit:'沒有已確認的未來預約。',remind:'查無可核對的提醒時間。送達未知。'})[type]:
 type==='buy'?(when||'全部')+' · 已購 '+valid.length+' 筆，最近 '+first[2]+'\n'+(missing===valid.length?'無可加總金額':'NT$'+amount.toLocaleString('en-US'))+' · 缺額 '+missing+' 筆未計入':
 type==='visit'?'下次預約 '+stamp(first[2])+'，僅依本人紀錄。':
 '寫下 '+stamp(m.created)+'\n排定 '+stamp(m.remind)+'\n勾選 '+stamp(m.doneAt)+'\n送達及實際完成時間未知。'
 if(limit)label='近 '+limit+' 天 · '+label
 if(pending)label=(when||'全部日期')+' · 未完成 '+valid.length+' 筆（排除私人）'
 if(other.length)label+='\n另有 '+other.length+' 筆未採用，請核對原文。'
 return {label,valid,other,amount,missing,pending,answerComputed:true,source:p.source}
}
