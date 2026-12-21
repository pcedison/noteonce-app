const fs=require('node:fs'),assert=require('node:assert/strict'),test=require('node:test')
const guardPath=__dirname+'/topic-guard.js'
const guard=fs.existsSync(guardPath)?fs.readFileSync(guardPath,'utf8'):''
const facts=fs.readFileSync(__dirname+'/facts.js','utf8')
const api=new Function(`
const pad=v=>String(v).padStart(2,'0'),dkey=d=>[d.getFullYear(),pad(d.getMonth()+1),pad(d.getDate())].join('-'),diffDaysKey=(a,b)=>(Date.parse(a)-Date.parse(b))/86400000
const isValidKey=s=>/^\\d{4}-\\d{2}-\\d{2}$/.test(s)&&Number.isFinite(Date.parse(s))
${guard}\n${facts}
return {assess:typeof assessQuery==='function'?assessQuery:null,confirm:typeof confirmQuery==='function'?confirmQuery:null,answer:typeof answerQuerySpec==='function'?answerQuerySpec:null,legacy:localAnswer}`)()
const raw=(intent,topic)=>JSON.stringify({intent,topic})
const day='2026-01-12',now=new Date(day+'T09:00:00')
const buy=(id,text,at,amount,extra={})=>[day,{id,text,detail:{key:String(id),fact:{kind:'buy',at,...(amount===undefined?{}:{amount})},...extra}}]
const visit=(id,text,at)=>[day,{id,text,detail:{key:String(id),fact:{kind:'visit',at}}}]

// Golden labels are declared before implementation. No note names are inputs to the assessor.
const golden=[
 ['upper-period','上個月買燕麥奶一共花了多少錢？',raw('buy','燕麥奶'),'direct','燕麥奶','buy'],
 ['full-qualifier','今天買無糖燕麥奶花多少？',raw('buy','無糖燕麥奶'),'direct','無糖燕麥奶','buy'],
 ['lost-qualifier','今天買無糖燕麥奶花多少？',raw('buy','燕麥奶'),'confirm',null,'buy'],
 ['appointment-frame','下一次牙醫預約是幾點？',raw('visit','牙醫預約'),'confirm',null,'visit'],
 ['appointment-correct-raw-still-ambiguous','下一次牙醫預約是幾點？',raw('visit','牙醫'),'confirm',null,'visit'],
 ['proper-next','下一次手帳預約是幾點？',raw('visit','下一次手帳'),'confirm',null,'visit'],
 ['quoted-next','「下一次手帳」預約是幾點？',raw('visit','下一次手帳'),'direct','下一次手帳','visit'],
 ['notebook','幫我查記事本',raw('text','記事本'),'direct','記事本','text'],
 ['literal-appointment-name','幫我查ABC預約',raw('text','ABC預約'),'direct','ABC預約','text'],
 ['quoted-registration-name','幫我查「ABC掛號」',raw('text','ABC掛號'),'direct','ABC掛號','text'],
 ['true-book-title','幫我查雨傘的記事',raw('text','雨傘的記事'),'confirm',null,'text'],
 ['ordinary-notes-frame','幫我查雨傘的記事',raw('text','雨傘'),'confirm',null,'text'],
 ['quoted-book-title','幫我查「雨傘的記事」',raw('text','雨傘的記事'),'direct','雨傘的記事','text'],
 ['multi-and','奶粉和咖啡花多少',raw('buy','奶粉'),'blocked'],
 ['multi-list','奶粉、咖啡一共多少錢',raw('buy','奶粉'),'blocked'],
 ['wagyu','近30天買和牛花多少',raw('buy','和牛'),'direct','和牛','buy'],
 ['quoted-and-name','買「奶粉和咖啡」花多少',raw('buy','奶粉和咖啡'),'direct','奶粉和咖啡','buy'],
 ['negative','今天沒有買燕麥奶',raw('buy','燕麥奶'),'blocked'],
 ['exclude','今年買奶粉但不含運費',raw('buy','奶粉'),'blocked'],
 ['unsupported-year','明年下一次牙醫預約是幾點',raw('visit','牙醫'),'blocked'],
 ['mixed-date','上月本月雨傘的記事',raw('text','雨傘'),'blocked'],
 ['cash-filter','這個月用現金買咖啡花多少',raw('buy','咖啡'),'blocked'],
 ['shipping-filter','今天買ABC含運費花多少',raw('buy','ABC'),'blocked'],
 ['unpaid-filter','只算未付款的ABC花多少',raw('buy','ABC'),'blocked'],
 ['quantity-ambiguous','ABC買多少',raw('buy','ABC'),'blocked'],
 ['quantity-unit','每次買ABC幾包',raw('buy','ABC'),'blocked'],
 ['past-visit','上次牙醫預約是幾點',raw('visit','牙醫'),'blocked'],
 ['outside-intent-conflict','買ABC花多少',raw('visit','ABC'),'blocked'],
]

test('refund, promotion and fulfillment predicates cannot be replaced by a topic confirmation',()=>{
 const proof=fs.readFileSync(__dirname+'/../regression/proof/topic-review/round2-prelabels.json','utf8')
 assert.equal(require('node:crypto').createHash('sha256').update(proof).digest('hex'),'1b3b6cd2aea4df3da8288dbc7dae5eb0b750f91d1a122dd35d51d1093baab3ec')
 const cases=JSON.parse(proof).cases
 assert.equal(cases.length,26)
 for(const c of cases){
  const subject=c.question.slice(1,-'花多少錢'.length)
  for(const p of [null,raw('buy',c.topic||'燕麥奶'),raw('buy',subject)]){
   const r=api.assess(c.question,p)
   if(c.mode==='blocked'){
    assert.equal(r.mode,'blocked',c.id+' '+c.question)
    assert.equal(r.spec,undefined,c.id)
    const confirmed=api.confirm(c.question,p,subject)
    assert.equal(confirmed.mode,'blocked',c.id+' confirmation must not authorize a missing predicate')
    assert.equal(api.answer(r.spec,[buy(1,'燕麥奶退款後',day,999)],now).answerComputed,false,c.id)
   }else if(p===null||p===raw('buy',c.topic)){
    assert.equal(r.mode,'direct',c.id)
    assert.equal(r.spec.topic,c.topic,c.id)
   }
  }
 }
 // Literal text search remains direct; a condition in an accounting question
 // cannot silently become a literal product title.
 assert.equal(api.assess('幫我查退款').mode,'direct')
 assert.equal(api.assess('幫我查免運').mode,'direct')
})

test('guard and verified kernel exist independently of legacy parser',()=>{
 assert.equal(typeof api.assess,'function');assert.equal(typeof api.confirm,'function');assert.equal(typeof api.answer,'function')
})
test('independently sealed aspect and state clauses cannot issue or confirm an accounting spec',()=>{
 const load=(name,sha)=>{
  const content=fs.readFileSync(__dirname+'/../regression/proof/topic-review/'+name,'utf8')
  assert.equal(require('node:crypto').createHash('sha256').update(content).digest('hex'),sha)
  return JSON.parse(content)
 }
 const rows=load('aspect-prelabels.json','04d4dc46f4aa168460d7d6de346323b57de7daebca471b2e36948131d5ebeb86').map(c=>({id:c.id,q:c.q,mode:c.mode,topic:c.topic,intent:c.intent||'buy'}))
 rows.push(...load('aspect-additional-prelabels.json','5801f4e46d1f593e1071fd44a5ee61ea7eb07e8b258066d3d919791dfbf20dbc').cases.map(c=>({id:c.id,q:c.question,mode:c.expected,topic:c.topic,intent:c.intent})))
 assert.equal(rows.length,30)
 for(const c of rows){
  const subject=c.q.startsWith('買')?c.q.slice(1,-'花多少錢'.length):c.topic
  for(const p of [null,raw(c.intent,c.topic),raw(c.intent,subject)]){
   const r=api.assess(c.q,p)
   if(c.mode==='blocked'){
    assert.equal(r.mode,'blocked',c.id+' '+c.q)
    assert.equal(api.confirm(c.q,p,subject).mode,'blocked',c.id)
    assert.equal(api.answer(r.spec,[buy(1,subject,day,777)],now).answerComputed,false,c.id)
   }else if(p===null||p===raw(c.intent,c.topic)){
    assert.equal(r.mode,'direct',c.id)
    assert.equal(r.spec.topic,c.topic,c.id)
   }
  }
 }
})
test('purchase subject grammar reserves aspect, temporal and explicit status constructions without banning individual noun characters',()=>{
 for(const verb of ['吃','喝','用','換','退','送','寄','開']){
  for(const ending of ['完的','過的','了封的','完之後','好以前','出後']){
   const q='買測試商品'+verb+ending+'花多少錢'
   assert.equal(api.assess(q).mode,'blocked',q)
   assert.equal(api.confirm(q,raw('buy','測試商品'),'測試商品'+verb+ending).mode,'blocked',q)
  }
 }
 for(const state of ['已經','尚未','仍未','還沒','還未','還在','仍在','正在']){
  const q='買測試商品'+state+'處理花多少錢'
  assert.equal(api.assess(q).mode,'blocked',q)
 }
 for(const topic of ['在地過貓','好市多','在地豆漿','午後紅茶','後山咖啡','未來可可']){
  const r=api.assess('買'+topic+'花多少錢',raw('buy',topic))
  assert.equal(r.mode,'direct',topic);assert.equal(r.spec.topic,topic)
 }
 // Existing 買過 framing consumes 過 in bare 買過貓; that ambiguity was
 // already blocked before this predicate gate. An explicit name stays literal.
 const named=api.assess('買「過貓」花多少錢',raw('buy','過貓'))
 assert.equal(named.mode,'direct');assert.equal(named.spec.topic,'過貓')
})
test('purchase question focus words are syntax and do not become part of a product name',()=>{
 for(const focus of ['到底','究竟'])for(const prefix of ['買','']){
  const q=prefix+'無糖燕麥奶'+focus+'總共花多少錢',r=api.assess(q,raw('buy','無糖燕麥奶'))
  assert.equal(r.mode,'direct',q);assert.equal(r.spec.topic,'無糖燕麥奶',q)
 }
})
test('golden route labels and complete direct specs',()=>{
 for(const [id,q,p,mode,topic,intent] of golden){
  const r=api.assess(q,p)
  assert.equal(r.mode,mode,id)
  if(mode==='direct'){
   assert.equal(r.source,'model',id);assert.equal(r.spec.topic,topic,id);assert.equal(r.spec.intent,intent,id)
   assert.equal(q.slice(r.spec.span.start,r.spec.span.end),topic,id)
  }else assert.equal(r.spec,undefined,id)
 }
})
test('confirmation preserves both full proper names and shorter frame interpretation',()=>{
 for(const topic of ['雨傘','雨傘的記事']){
  const q='幫我查雨傘的記事',p=raw('text','雨傘的記事'),r=api.confirm(q,p,topic)
  assert.equal(r.mode,'direct');assert.equal(r.spec.source,'confirmed');assert.equal(r.spec.topic,topic)
  assert.equal(r.rawAssessment.topic,'雨傘的記事')
 }
 const next=api.confirm('下一次手帳預約是幾點？',raw('visit','下一次手帳'),'下一次手帳')
 assert.equal(next.mode,'direct');assert.equal(next.spec.topic,'下一次手帳');assert.equal(next.spec.intent,'visit')
})
test('confirmation can restore a missing literal qualifier but cannot invent a new topic',()=>{
 const q='今天買無糖燕麥奶花多少？',p=raw('buy','燕麥奶')
 const r=api.confirm(q,p,'無糖燕麥奶');assert.equal(r.mode,'direct');assert.equal(r.spec.topic,'無糖燕麥奶')
 assert.equal(api.confirm(q,p,'燕麥奶').mode,'blocked')
 assert.equal(api.confirm(q,p,'低脂無糖燕麥奶').mode,'blocked')
 for(const [id,question,plan,mode] of golden.filter(x=>x[3]==='blocked'))assert.equal(api.confirm(question,plan,'ABC').mode,'blocked',id)
})
test('raw closed schema, literal case, and model failure remain separate from safe rules',()=>{
 const q='買ABC花多少'
 for(const p of [raw('buy','abc'),'{',JSON.stringify({intent:'buy',topic:'ABC',confidence:1}),JSON.stringify({intent:'delete',topic:'ABC'}),raw('buy','不存在')]){
  const r=api.assess(q,p)
  assert.equal(r.rawAssessment.status,'invalid');assert.equal(r.mode,'direct');assert.equal(r.source,'rules');assert.equal(r.spec.source,'rules')
 }
 const r=api.assess(q,null);assert.equal(r.rawAssessment.status,'absent');assert.equal(r.source,'rules')
 assert.equal(api.assess('幫我查雨傘的記事',null).mode,'confirm')
})
test('quotes preserve interior and do not waive original date, negative or compound gates',()=>{
 for(const q of ['買「去年底」花多少','買「不要牌」花多少','買「奶粉、咖啡」花多少','上月本月買「ABC」花多少','買「ABC」和「DEF」花多少','買「ABC花多少'])assert.equal(api.assess(q).mode,'blocked',q)
 const q='幫我查「ＡＢＣ預約」',r=api.assess(q,raw('text','ＡＢＣ預約'))
 assert.equal(r.mode,'direct');assert.equal(r.spec.topic,'ＡＢＣ預約');assert.equal(q.slice(r.spec.span.start,r.spec.span.end),'ＡＢＣ預約')
 assert.equal(api.assess('幫我查「現金牛」',raw('text','現金牛')).mode,'direct')
})
test('rules route obeys all unsafe gates with no model',()=>{
 for(const [id,q,,mode] of golden.filter(x=>x[3]==='blocked'&&x[0]!=='outside-intent-conflict'))assert.equal(api.assess(q,null).mode,'blocked',id)
 for(const limit of [-1,1,60,Infinity,'30'])assert.equal(api.assess('買ABC花多少',null,limit).mode,'blocked')
})
test('unrepresented quantities, extra conjunctions and comparisons never become topic-only confirmation',()=>{
 for(const q of ['買30罐奶粉花多少','買兩罐奶粉花多少','奶粉還有咖啡花多少','奶粉跟咖啡花多少','奶粉並且咖啡花多少','買奶粉單筆超過300元花多少','奶粉比起咖啡花多少']){
  for(const p of [null,raw('buy','奶粉')]){
   assert.equal(api.assess(q,p).mode,'blocked',q)
   assert.equal(api.confirm(q,p,'奶粉').mode,'blocked',q)
  }
 }
 assert.equal(api.assess('買「30罐奶粉」花多少',raw('buy','30罐奶粉')).mode,'direct')
})
test('unsupported future dates in notes questions cannot be accepted as a topic frame',()=>{
 for(const q of ['幫我查明天的記事','幫我查週末的記事','幫我查下星期的記事','幫我查每天的記事']){
  assert.equal(api.assess(q,null).mode,'blocked',q)
  assert.equal(api.confirm(q,raw('text','記事'),'記事').mode,'blocked',q)
 }
 assert.equal(api.assess('幫我查「明天」',raw('text','明天')).mode,'direct')
})
test('verified kernel fixes all three current false broadening counterexamples',()=>{
 const rows=[visit(1,'下一次手帳','2026-01-14T06:00:00.000Z'),visit(2,'手帳','2026-01-13T06:00:00.000Z'),[day,{id:3,text:'雨傘的記事'}],[day,{id:4,text:'雨傘'}],visit(5,'ABC預約','2026-01-14T06:00:00.000Z'),visit(6,'ABC掛號','2026-01-13T06:00:00.000Z')]
 for(const [q,p,topic,ids] of [
  ['下一次手帳預約是幾點？',raw('visit','下一次手帳'),'下一次手帳',[1]],
  ['幫我查雨傘的記事',raw('text','雨傘的記事'),'雨傘的記事',[3]],
  ['幫我查ABC預約的記事',raw('text','ABC預約'),'ABC預約',[5]],
 ]){
  const result=api.confirm(q,p,topic);assert.equal(result.mode,'direct')
  const ans=api.answer(result.spec,rows,now)
  assert.deepEqual(ans.valid.map(x=>x[1].id),ids,q);assert.equal(ans.answerComputed,true);assert.equal(ans.source,'confirmed')
  assert.notDeepEqual(api.legacy(q,rows,now,0,p).valid.map(x=>x[1].id),ids,'baseline bug remains reproducible')
 }
})
test('kernel independently applies transaction dates, privacy, duplicate keys and missing amounts',()=>{
 const rows=[buy(1,'無糖燕麥奶','2025-12-11',300),buy(1,'無糖燕麥奶','2025-12-11',300),buy(2,'無糖燕麥奶','2025-12-12',undefined),buy(3,'無糖燕麥奶','2025-12-13',900,{priv:true}),buy(4,'燕麥奶','2025-12-14',700),buy(5,'無糖燕麥奶','2026-01-03',400),['2025-12-15',{id:6,text:'明天買無糖燕麥奶'}]]
 const before=JSON.stringify(rows),r=api.assess('上個月買無糖燕麥奶花多少',raw('buy','無糖燕麥奶'))
 const ans=api.answer(r.spec,rows,now)
 assert.equal(ans.amount,300);assert.equal(ans.missing,1);assert.deepEqual(ans.valid.map(x=>x[1].id),[2,1]);assert.equal(ans.other.length,1)
 assert.equal(JSON.stringify(rows),before)
})
test('selected range cannot be enlarged by question and boundaries include today',()=>{
 const rows=['2025-10-20','2025-12-13','2025-12-14','2026-01-12'].map((d,i)=>buy(i,'和牛',d,10))
 const r=api.assess('近90天買和牛花多少',null,30)
 assert.equal(r.spec.limit,30);assert.equal(api.answer(r.spec,rows,now).amount,20)
 for(const q of ['2025年買和牛花多少','近30天上月買和牛花多少','最近兩週買和牛花多少'])assert.equal(api.assess(q).mode,'blocked')
})
test('issued immutable specs prevent forged or mutated accounting authority',()=>{
 const r=api.assess('買ABC花多少',raw('buy','ABC'))
 assert.ok(Object.isFrozen(r.spec));assert.ok(Object.isFrozen(r.spec.span))
 for(const s of [null,{},JSON.parse(JSON.stringify(r.spec)),{...r.spec,topic:'DEF'}]){
  const a=api.answer(s,[buy(1,'DEF',day,999)],now)
  assert.equal(a.answerComputed,false);assert.equal(a.valid.length,0);assert.equal(a.amount,0)
 }
})
test('kernel re-reads current data and distinguishes no rows, private rows and missing amount',()=>{
 const spec=api.assess('買ABC花多少',null).spec,rows=[buy(1,'ABC',day,50)]
 assert.equal(api.answer(spec,rows,now).amount,50)
 rows[0][1].detail.fact.amount=75;assert.equal(api.answer(spec,rows,now).amount,75)
 rows[0][1].detail.priv=true;assert.equal(api.answer(spec,rows,now).valid.length,0)
 delete rows[0][1].detail.priv;delete rows[0][1].detail.fact.amount
 const ans=api.answer(spec,rows,now);assert.equal(ans.missing,1);assert.match(ans.label,/無可加總金額/);assert.equal(ans.answerComputed,true)
})
test('fixed whole-topic category modes preserve original answers without changing raw topic scores',()=>{
 const rows=[buy(1,'燕麥奶','2025-12-11',300),visit(2,'預約洗牙','2026-01-13T06:00:00.000Z'),[day,{id:3,text:'雨傘'}],[day,{id:4,text:'到貨包裹',detail:{remind:'2026-01-10T12:00:00.000Z'}}]]
 const first=api.assess('上個月買燕麥奶一共花了多少錢？',raw('buy','燕麥奶'))
 assert.equal(first.spec.matcherMode,'literal');assert.equal(api.answer(first.spec,rows,now).amount,300)
 const appointment=api.confirm('下一次牙醫預約是幾點？',raw('visit','牙醫預約'),'牙醫')
 assert.equal(appointment.spec.matcherMode,'category');assert.deepEqual(appointment.spec.matcherTerms,['牙醫','牙科','洗牙'])
 assert.deepEqual(api.answer(appointment.spec,rows,now).valid.map(x=>x[1].id),[2])
 assert.equal(appointment.rawAssessment.topic,'牙醫預約');assert.equal(appointment.spec.topic,'牙醫')
 const note=api.confirm('幫我查雨傘的記事',raw('text','雨傘的記事'),'雨傘')
 assert.equal(note.spec.matcherMode,'literal');assert.deepEqual(api.answer(note.spec,rows,now).valid.map(x=>x[1].id),[3])
 const reminder=api.assess('我最後一次被提醒領貨是何時？',raw('remind','領貨'))
 assert.equal(reminder.spec.matcherMode,'category');assert.deepEqual(api.answer(reminder.spec,rows,now).valid.map(x=>x[1].id),[4])
 assert.match(api.answer(reminder.spec,rows,now).label,/送達及實際完成時間未知/)
})
test('category vocabulary is fixed by complete topic and intent, never by model fields',()=>{
 const groups={buy:['配方奶','配方奶粉','奶粉'],visit:['牙醫','牙科','洗牙'],remind:['領貨','取件','快遞','包裹']}
 for(const [intent,terms] of Object.entries(groups))for(const topic of terms){
  const q=intent==='buy'?`買${topic}花多少`:intent==='visit'?`下次${topic}預約是幾點`:`提醒${topic}是何時`
  const r=api.assess(q,raw(intent,topic)),done=r.mode==='confirm'?api.confirm(q,raw(intent,topic),topic):r
  assert.equal(done.spec.matcherMode,'category',q);assert.deepEqual(done.spec.matcherTerms,terms);assert.ok(Object.isFrozen(done.spec.matcherTerms))
 }
 const text=api.assess('幫我查牙醫',raw('text','牙醫'))
 assert.equal(text.spec.matcherMode,'literal');assert.deepEqual(text.spec.matcherTerms,['牙醫'])
 const malicious=api.assess('買ABC花多少',JSON.stringify({intent:'buy',topic:'ABC',matcherTerms:['奶粉'],matcherMode:'category'}))
 assert.equal(malicious.rawAssessment.status,'invalid');assert.equal(malicious.source,'rules');assert.deepEqual(malicious.spec.matcherTerms,['ABC'])
})
test('prefixes, qualifiers and explicitly quoted category names retain literal terms',()=>{
 const cases=[
  ['下次ABC牙醫預約是幾點','visit','ABC牙醫','ABC牙科'],
  ['買無糖配方奶粉花多少','buy','無糖配方奶粉','無糖奶粉'],
  ['買ABC配方奶花多少','buy','ABC配方奶','ABC奶粉'],
  ['「牙醫」預約是幾點','visit','牙醫','洗牙'],
  ['買「奶粉」花多少','buy','奶粉','配方奶'],
  ['提醒「領貨」是何時','remind','領貨','包裹'],
 ]
 for(const [q,intent,topic,other] of cases){
  const p=raw(intent,topic),a=api.assess(q,p),r=a.mode==='confirm'?api.confirm(q,p,topic):a
  assert.equal(r.mode,'direct',q);assert.equal(r.spec.matcherMode,'literal',q);assert.deepEqual(r.spec.matcherTerms,[topic],q)
  const rows=intent==='buy'?[buy(1,topic,day,10),buy(2,other,day,900)]:intent==='visit'?[visit(1,topic,'2026-01-14T06:00:00.000Z'),visit(2,other,'2026-01-13T06:00:00.000Z')]:[[day,{id:1,text:topic,detail:{remind:'2026-01-10T12:00:00.000Z'}}],[day,{id:2,text:other,detail:{remind:'2026-01-11T12:00:00.000Z'}}]]
  assert.deepEqual(api.answer(r.spec,rows,now).valid.map(x=>x[1].id),[1],q)
 }
})
test('pending literal is rules-only and keeps current read/privacy boundaries',()=>{
 const items=[[day,{id:1,text:'查看進度'}],[day,{id:2,text:'已做',done:true}],[day,{id:3,text:'私人',detail:{priv:true}}],['2026-01-10',{id:4,text:'之前'}]]
 const r=api.assess('今天還有哪些事沒做完？',raw('buy','今天'))
 assert.equal(r.mode,'direct');assert.equal(r.spec.intent,'pending');assert.equal(r.source,'rules')
 const ans=api.answer(r.spec,items,now);assert.equal(ans.pending,true);assert.deepEqual(ans.valid.map(x=>x[1].id),[1])
 items[0][1].done=true;assert.equal(api.answer(r.spec,items,now).valid.length,0)
})

// Held-out D matrix: deliberately different subjects, not a claim of model accuracy.
const heldout=[
 ['direct','今年買黑豆漿總共花多少',raw('buy','黑豆漿'),'黑豆漿'],
 ['confirm','本月買低咖啡因紅茶花多少',raw('buy','紅茶')],
 ['confirm','幫我查小島的記事',raw('text','小島的記事')],
 ['direct','幫我查「小島的記事」',raw('text','小島的記事'),'小島的記事'],
 ['direct','「明亮掛號」預約是幾點',raw('visit','明亮掛號'),'明亮掛號'],
 ['blocked','上月買黑豆漿只計刷卡花多少',raw('buy','黑豆漿')],
 ['blocked','近90天和今年買黑豆漿花多少',raw('buy','黑豆漿')],
 ['blocked','沒有買黑豆漿嗎',raw('buy','黑豆漿')],
 ['blocked','黑豆漿與豆花一共花多少',raw('buy','黑豆漿')],
 ['blocked','買黑豆漿平均每罐多少',raw('buy','黑豆漿')],
]
test('held-out route matrix distinguishes eligible confirmation from intentional blocking',()=>{
 const matrix={direct:0,confirm:0,blocked:0}
 for(const [mode,q,p,topic] of heldout){const r=api.assess(q,p);assert.equal(r.mode,mode,q);matrix[r.mode]++;if(topic)assert.equal(r.spec.topic,topic)}
 assert.deepEqual(matrix,{direct:3,confirm:2,blocked:5})
})

test('independent unseen fee and purpose predicates cannot become confirmable topics',()=>{
 for(const [q,p,topic] of [
  ['本月買茶葉含服務費總共花多少錢？',raw('buy','茶葉'),'茶葉'],
  ['今年買花束只統計婚禮用的花多少？',raw('buy','花束'),'花束'],
 ])for(const plan of [p,null]){
  assert.equal(api.assess(q,plan).mode,'blocked',q)
  assert.equal(api.confirm(q,plan,topic).mode,'blocked',q)
 }
 assert.equal(api.assess('買「含服務費茶」花多少',raw('buy','含服務費茶')).mode,'direct')
})
test('independent unseen natural clause separator is syntax rather than part of a topic',()=>{
 const q='我買了低脂優格，一共花多少錢？'
 for(const plan of [raw('buy','低脂優格'),null]){
  const r=api.assess(q,plan)
  assert.equal(r.mode,'direct');assert.equal(r.spec.topic,'低脂優格')
  const a=api.answer(r.spec,[buy(1,'低脂優格',day,125)],now)
  assert.equal(a.amount,125);assert.deepEqual(a.valid.map(x=>x[1].id),[1])
 }
})
test('selection exclusion purpose and composite predicates are not purchased names',()=>{
 for(const [q,topic] of [
  ['本月買咖啡僅看外帶花多少','咖啡'],
  ['今年買零食除去運送費花多少','零食'],
  ['本月買蠟燭限生日用花多少','蠟燭'],
  ['本月買麵包不計包裝成本花多少','麵包'],
  ['這月買水果連果籃花多少','水果'],
 ])for(const p of [raw('buy',topic),null]){
  assert.equal(api.assess(q,p).mode,'blocked',q)
  assert.equal(api.confirm(q,p,topic).mode,'blocked',q)
 }
 for(const topic of ['家用濾網','含鈣豆漿'])assert.equal(api.assess('買'+topic+'花費多少',raw('buy',topic)).mode,'direct')
 assert.equal(api.assess('買「網路連線卡」花多少',raw('buy','網路連線卡')).mode,'direct')
})
test('polite text framing is consumed without becoming part of a confirmed name',()=>{
 const q='請幫我查電暖器的記事',p=raw('text','電暖器'),r=api.confirm(q,p,'電暖器')
 assert.equal(r.mode,'direct');assert.equal(r.spec.topic,'電暖器')
})
test('existing explicit written-content questions retain their text-only read contract',()=>{
 for(const q of ['虛構測試寫了什麼','電暖器有什麼內容'])for(const plan of [null,raw('text',q.startsWith('虛構')?'虛構測試':'電暖器')]){
  const r=api.assess(q,plan)
  assert.equal(r.mode,'direct');assert.equal(r.spec.intent,'text')
  assert.equal(r.spec.topic,q.startsWith('虛構')?'虛構測試':'電暖器')
 }
})
test('a supported date after the first-person prefix remains a real period constraint',()=>{
 const q='我昨天買的洋蔥一共花多少？'
 for(const plan of [null,raw('buy','洋蔥')]){
  const r=api.assess(q,plan)
  assert.equal(r.mode,'direct');assert.equal(r.spec.topic,'洋蔥');assert.equal(r.spec.period,'昨天')
  const a=api.answer(r.spec,[buy(1,'洋蔥','2026-01-11',35),buy(2,'洋蔥','2026-01-12',999)],now)
  assert.equal(a.amount,35);assert.deepEqual(a.valid.map(x=>x[1].id),[1])
 }
})
test('purchase-history time questions retain original confirmed-event lookup',()=>{
 for(const [q,topic] of [['我什麼時候買過無糖奶粉？','無糖奶粉'],['上次補配方奶是哪天？','配方奶']])for(const plan of [null,raw('buy',topic)]){
  const r=api.assess(q,plan)
  assert.equal(r.mode,'direct');assert.equal(r.spec.intent,'buy');assert.equal(r.spec.topic,topic)
 }
})
test('a bare keyword is literal text and never grants model-inferred purchase accounting',()=>{
 for(const q of ['鞋帶','奶粉','ABC預約']){
  const r=api.assess(q,null)
  assert.equal(r.mode,'direct');assert.equal(r.spec.intent,'text');assert.equal(r.spec.topic,q);assert.equal(r.spec.matcherMode,'literal')
  const a=api.answer(r.spec,[buy(1,q,day,999)],now)
  assert.equal(a.amount,0);assert.match(a.label,/本機關鍵字/);assert.doesNotMatch(a.label,/NT\$/)
 }
 assert.equal(api.assess('奶粉',raw('buy','奶粉')).mode,'blocked')
})
