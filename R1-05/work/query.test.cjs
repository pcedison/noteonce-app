const fs=require('node:fs'), assert=require('node:assert/strict'),test=require('node:test')
const facts=fs.readFileSync(__dirname+'/facts.js','utf8')
const {localAnswer,validatePlan}=new Function(`
const pad=v=>String(v).padStart(2,'0'),dkey=d=>[d.getFullYear(),pad(d.getMonth()+1),pad(d.getDate())].join('-'),diffDaysKey=(a,b)=>(Date.parse(a)-Date.parse(b))/86400000
${facts}
return {localAnswer,validatePlan:typeof validatePlan==='undefined'?null:validatePlan}`)()
const date='2026-01-12',now=new Date(date+'T09:00:00')
const buy=(id,at,amount,priv=false)=>[date,{id,text:'補一罐奶粉',detail:{priv,key:String(id),fact:{kind:'buy',at,amount}}}]
const rows=[buy(1,'2025-12-11',300),buy(2,'2026-01-03',540),buy(3,'2026-01-05',130,true),buy(2,'2026-01-03',540),[date,{id:5,text:'明天要買奶粉'}]]
function ask(q,limit=0,plan=null){return localAnswer(q,rows,now,limit,plan)}
test('上個月跨年、去重及私人排除',()=>assert.equal(ask('上個月奶粉總共花了多少錢？').amount,300))
test('今年不得加總去年消費',()=>assert.equal(ask('今年買過幾次奶粉？').amount,540))
test('自然改寫與未見品項',()=>assert.equal(localAnswer('上個月買燕麥奶一共花了多少？',[[date,{...rows[0][1],text:'燕麥奶'}]],now).amount,300))
test('否定問句不推論消費',()=>assert.equal(ask('沒有買奶粉嗎').valid.length,0))
test('交易日和顯示日期分離',()=>assert.equal(ask('奶粉花多少',30).amount,540))
test('不從待辦捏造購買',()=>assert.equal(ask('奶粉花多少').valid.length,2))
test('拒絕模型回傳答案、指令及杜撰品項',()=>{
 for(const p of [{topic:'奶粉',intent:'buy',amount:3},{intent:'delete',topic:'奶粉'},{intent:'buy',topic:'咖啡'}])
  assert.equal(validatePlan('奶粉花多少',JSON.stringify(p)),null)
})
test('模型只抽取問題中的詞，重讀最新事實',()=>{
 const plan=JSON.stringify({intent:'buy',topic:'奶粉'})
 const q='奶粉的帳單是哪一日付清？'
 assert.equal(ask(q,0,plan).amount,840)
 assert.equal(localAnswer(q,[buy(8,date,1,true)],now,0,plan).valid.length,0)
})
test('上週及日期歧義',()=>{
 assert.equal(ask('上週買奶粉').amount,0)
 assert.equal(ask('上月本月買奶粉').valid.length,0)
})
test('五萬筆含重送及私密事件',()=>{
 const events=Array.from({length:50000},(_,i)=>buy(Math.floor(i/2),date,5,i%4<2))
 const ans=localAnswer('今年買過幾次奶粉',events,now)
 assert.equal(ans.valid.length,12500);assert.equal(ans.amount,62500)
})
test('逾時、無裝置、拒絕、重入都不傳記事',async()=>{
 const {queryPort}=require('../NoteOnce-Expo-R105/src/query')
 const msg={event:'queryPlan',v:2,key:'a'.repeat(36),question:'奶粉',sensitive:'never-send'}
 const answers=[],post=(_,v)=>answers.push(v)
 for(const m of [null,{parse(){throw Error()}},{parse:()=>new Promise(()=>{})}]){
  await queryPort(()=>m,post,5)(msg)
 }
 let seen=''
 const one=queryPort(()=>({async parse(text){seen=text;return '{"intent":"buy","topic":"奶粉"}'}}),post)
 await Promise.all([one(msg),one(msg)])
 assert.deepEqual(answers,[null,null,null,null,'{"intent":"buy","topic":"奶粉"}'])
 assert.ok(seen.includes('奶粉')&&!seen.includes('never-send'))
})
test('待辦清單限本人未完成、依指定日期，模型不能擴權',()=>{
 const items=[[date,{id:1,text:'查看進度'}],[date,{id:2,text:'已經處理',done:true}],[date,{id:3,text:'私人內容',detail:{priv:true}}],['2026-01-10',{id:4,text:'之前的事'}]]
 const ans=localAnswer('今天還有哪些事沒做完？',items,now,0,'{"intent":"buy","topic":"今天"}')
 assert.deepEqual(ans.valid.map(x=>x[1].id),[1])
 assert.deepEqual(ans.other,[])
 assert.deepEqual(localAnswer('還有哪些待辦',items,now).valid.map(x=>x[1].id),[1,4])
})
test('明確年份不允許被忽略，混合期間回報不確定',()=>{
 for(const q of ['2025年奶粉花多少','上月和今年買奶粉','去年底買奶粉'])assert.equal(ask(q).valid.length,0)
})
test('原有提醒與未來預約採證分離',()=>{
 const list=[[date,{id:1,text:'到貨包裹',detail:{remind:'2026-01-10T12:00:00.000Z'}}],[date,{id:2,text:'預約洗牙',detail:{fact:{kind:'visit',at:'2026-01-13T06:00:00.000Z'}}}]]
 assert.equal(localAnswer('我最後一次被提醒領貨是何時？',list,now).valid.length,1)
 assert.equal(localAnswer('下次牙醫預約是幾號？',list,now).valid.length,1)
})
test('裝置能力不等於模型推論，檢查過程不傳問題',async()=>{
 const {readCapability}=require('../NoteOnce-Expo-R105/src/query')
 assert.equal(await readCapability(()=>null),'missing')
 for(const state of ['apple','nano','unsupported','language','notReady','unknown']){
  let args
  const actual=await readCapability(()=>({status(...a){args=a;return state}}))
  assert.deepEqual(args,[]);assert.equal(actual,state==='unknown'?'notReady':state)
 }
 assert.equal(await readCapability(()=>({status:()=>new Promise(()=>{})}),5),'notReady')
})
test('近 30 天與 90 天依事件日，不能用文字擴張已選範圍',()=>{
 assert.equal(ask('最近３０天買奶粉花多少').amount,540)
 assert.equal(ask('近90天奶粉花多少').amount,840)
 assert.equal(ask('近90天奶粉花多少',30).amount,540)
 assert.equal(ask('過去30天有哪些待辦').valid.length,3)
})
test('模型不可擅自改成單項或忽略限定條件',()=>{
 const plan=JSON.stringify({intent:'buy',topic:'奶粉'})
 for(const q of ['奶粉和咖啡花多少','奶粉、咖啡一共多少錢','三月份奶粉花多少','上禮拜買奶粉','最近兩週買奶粉','去年買奶粉但不含運費','奶粉沒買過嗎','無糖奶粉的帳單是哪一日付清']){
  assert.equal(ask(q,0,plan).amount,0,q)
 }
})
test('裝置不能把數量或期間當成品項',()=>{
 for(const topic of ['今年','30','總計'])assert.equal(validatePlan('今年奶粉30罐總計多少錢',JSON.stringify({intent:'buy',topic})),null)
})
test('和牛不被當成複合條件，日期邊界包含今天',()=>{
 const list=['2025-12-13','2025-12-14','2026-01-12'].map((at,i)=>{const entry=buy(i,at,10);entry[1].text='和牛';return entry})
 assert.equal(localAnswer('近30天買和牛花多少',list,now).amount,20)
})

const framedRows=[
 [date,{id:101,text:'燕麥奶',detail:{key:'101',fact:{kind:'buy',at:'2025-12-11',amount:300}}}],
 [date,{id:102,text:'燕麥奶',detail:{key:'102',priv:true,fact:{kind:'buy',at:'2025-12-11',amount:999}}}],
 [date,{id:103,text:'明天買燕麥奶'}],
 [date,{id:104,text:'牙醫',detail:{fact:{kind:'visit',at:'2026-01-13T06:00:00.000Z'}}}],
 [date,{id:105,text:'牙醫',detail:{priv:true,fact:{kind:'visit',at:'2026-01-13T05:00:00.000Z'}}}],
 [date,{id:106,text:'雨傘'}],
 [date,{id:107,text:'記事本'}],
 [date,{id:108,text:'課本'}],
 [date,{id:109,text:'燕麥奶',detail:{fact:{kind:'buy',at:date,amount:300}}}],
 [date,{id:110,text:'燕麥奶',detail:{priv:true,fact:{kind:'buy',at:date,amount:999}}}],
 [date,{id:111,text:'眼科',detail:{fact:{kind:'visit',at:'2026-01-14T06:00:00.000Z'}}}],
 [date,{id:112,text:'下一次手帳'}],
 [date,{id:113,text:'手帳'}],
]
for(const withPlan of [false,true])test('問句框架與本機答案 · '+(withPlan?'正確計畫':'無模型規則'),()=>{
 for(const [question,intent,topic,ids,amount] of [
  ['上個月買燕麥奶一共花了多少錢？','buy','燕麥奶',[101],300],
  ['下一次牙醫預約是幾點？','visit','牙醫',[104],0],
  ['幫我查雨傘的記事','text','雨傘',[106],0],
  ['幫我查記事本的記事','text','記事本',[107],0],
  ['請問下一次眼科掛號是幾點？','visit','眼科',[111],0],
  ['今天買燕麥奶花了多少？','buy','燕麥奶',[109],300],
  ['下一次手帳的記事','text','下一次手帳',[112],0],
 ]){
  const raw=withPlan?JSON.stringify({intent,topic}):null
  const answer=localAnswer(question,framedRows,now,0,raw)
  assert.deepEqual(answer.valid.map(x=>x[1].id),ids,question)
  assert.equal(answer.amount,amount,question)
 }
})
test('問句框架不抹去限定詞、複合、否定或日期條件',()=>{
 for(const [question,intent,topic] of [
  ['今天無糖燕麥奶花多少？','buy','燕麥奶'],
  ['幫我查雨傘和記事本的記事','text','雨傘'],
  ['幫我查雨傘、記事本的記事','text','雨傘'],
  ['今天沒有買燕麥奶的記事','buy','燕麥奶'],
  ['明年下一次牙醫預約是幾點？','visit','牙醫'],
  ['上月本月雨傘的記事','text','雨傘'],
 ])for(const raw of [null,JSON.stringify({intent,topic})]){
  const answer=localAnswer(question,framedRows,now,0,raw)
  assert.equal(answer.valid.length,0,question)
  assert.equal(answer.amount,0,question)
 }
})
test('規則答對不能證明模型主題相符',()=>{
 const question='下一次牙醫預約是幾點？'
 const correct=JSON.stringify({intent:'visit',topic:'牙醫'})
 const mismatch=JSON.stringify({intent:'visit',topic:'牙醫預約'})
 assert.notEqual(validatePlan(question,mismatch).topic,validatePlan(question,correct).topic)
 const rule=localAnswer(question,framedRows,now)
 const fallback=localAnswer(question,framedRows,now,0,mismatch)
 assert.deepEqual(rule.valid.map(x=>x[1].id),[104])
 assert.deepEqual(fallback.valid.map(x=>x[1].id),[104])
})
test('G27 Q25 原問句的「哪一天」查最新提醒，保留勾選及送達界線',()=>{
 const stamp=(day,time)=>new Date('2026-01-'+day+'T'+time+':00').toISOString()
 const detail={created:stamp('09','10:22'),remind:stamp('10','18:00'),doneAt:stamp('10','19:12')}
 const list=[
  ['2026-01-09',{id:11,text:'去超商拿包裹',detail,done:true}],
  [date,{id:16,text:'舊包裹',detail:{remind:stamp('08','11:00')}}],
  [date,{id:17,text:'私人包裹',detail:{priv:true,remind:stamp('11','08:00')}}],
  [date,{id:18,text:'預排包裹',detail:{remind:stamp('13','08:00')}}]
 ]
 const q='上次提醒我去拿包裹是哪一天？'
 for(const plan of [null,JSON.stringify({intent:'remind',topic:'包裹'})]){
  const result=localAnswer(q,list,now,0,plan)
  assert.deepEqual(result.valid.map(([,n])=>n.id),[11,16])
  assert.match(result.label,/寫下 2026-01-09 10:22\n排定 2026-01-10 18:00\n勾選 2026-01-10 19:12\n送達及實際完成時間未知/)
 }
 for(const input of ['近一天包裹提醒','最近兩天包裹提醒是哪一天？','哪一天內有包裹提醒','上個月本月包裹提醒是哪一天？','一天包裹提醒是哪一天？']){
  const result=localAnswer(input,list,now)
  assert.equal(result.valid.length,0,input)
  assert.match(result.label,/時間範圍/,input)
 }
})
test('離線「寫了什麼」保留完整品項、私人限制與日期',()=>{
 const rows=[
  [date,{id:1,text:'虛構茶樣'}],
  [date,{id:2,text:'虛構茶樣',detail:{priv:true}}],
  [date,{id:3,text:'茶樣'}],
  ['2025-12-11',{id:4,text:'虛構茶樣'}]
 ]
 for(const [q,ids] of [
  ['虛構茶樣寫了什麼？',[1,4]],
  ['今天虛構茶樣寫了什麼',[1]],
  ['無糖虛構茶樣寫了什麼',[]],
  ['明年虛構茶樣寫了什麼',[]],
  ['寫了什麼',[]],
 ])assert.deepEqual(localAnswer(q,rows,now).valid.map(([,n])=>n.id),ids,q)
})
test('同義詞重複仍找得到',()=>{
 const list=[[date,{id:31,text:'到貨包裹 超商',detail:{remind:new Date('2026-01-10T12:00:00').toISOString()}}],[date,{id:32,text:'預約洗牙',detail:{fact:{kind:'visit',at:new Date('2026-01-13T14:00:00').toISOString()}}}]]
 for(const q of ['包裹取件是哪天','包裹的取件時間','快遞包裹上次提醒是哪一天？','上次取件是哪一天'])assert.equal(localAnswer(q,list,now).valid[0]?.[1].id,31,q)
 for(const q of ['下次牙醫洗牙是什麼時候','下次洗牙預約'])assert.equal(localAnswer(q,list,now).valid[0]?.[1].id,32,q)
 assert.equal(localAnswer('包裹取件是哪天',[],now).valid.length,0)
})
