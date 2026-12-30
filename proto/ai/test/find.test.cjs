const {test}=require('node:test'),a=require('node:assert/strict');
for(const f of ['../engine/dates.js','../engine/find.js','../engine/remind.js','../bank/index.js'])require(f);
const A=globalThis.NoteAI,bank=A.bank(require('../bank/files.cjs')),T=bank.today,notes=bank.notes.hant;
const model=(plan,pick)=>{const seen=[];return {seen,async run(x){seen.push(x);return x.schema.name==='Search'?plan:typeof pick==='function'?pick(x,seen.length):pick}}};
const at=(x,re)=>x.prompt.split('\n').flatMap(l=>{const m=/^\[(\d+)\] (.*)$/.exec(l);return m&&re.test(m[2])?[+m[1]]:[]});
const pickBy=re=>x=>{const notes=at(x,re);return {notes,answered:notes.length>0}};
test('答案的日期由程式算，來源是真的記事',async()=>{
 const r=await A.find('上次買尿布是什麼時候',notes,{today:T,model:model({words:['尿布','幫寶適'],need:'latest',state:'any'},pickBy(/尿|幫寶適/))});
 a.equal(r.outcome,'answer');a.deepEqual(r.ids,['d4','d3','d2','d1']);a.equal(r.ago,20);a.equal(A.say(r),'最近一次是 12/10，20 天前。')});
test('金額、次數、間隔',async()=>{
 const run=(q,need,re)=>A.find(q,notes,{today:T,model:model({words:[],need,state:'any'},pickBy(re))});
 a.equal((await run('今年電費','total',/電費/)).total,6810);
 const open=await run('今年電費','total',/電費/);a.equal(open.open,1);a.match(A.say(open),/另有 1 則還沒打勾/);
 a.equal((await run('這個月跑步幾次','count',/跑/)).count,4);
 a.equal((await run('牛奶','every',/奶/)).every,7);
 const next=await run('下次牙科','next',/洗牙/);a.equal(next.day,'2027-01-06');a.equal(next.left,7)});
test('日期也看記事裡寫的那天',async()=>{
 const m=model({words:[],need:'notes',state:'any'},pickBy(/電費/));const r=await A.find('1/2 要做什麼',notes,{today:T,model:m});
 a.deepEqual(r.ids,['e4'])});
test('模型亂答時不當成答案',async()=>{
 const go=(p,k)=>A.find('上次去日本',notes,{today:T,model:model(p,k)});
 for(const k of [{notes:[999,-1,'x',1.5],answered:true},{notes:[1],answered:false},{notes:[],answered:true},null,{},{notes:'1',answered:true}])a.equal((await go({words:['日本'],need:'latest',state:'any'},k)).outcome,'none',JSON.stringify(k));
 for(const p of [null,{},{words:'x',need:'hack',state:7}])a.equal((await go(p,{notes:[],answered:false})).outcome,'none');
 const e=await A.find('牛奶',notes,{today:T,model:{run(){throw Error('busy')}}});a.equal(e.outcome,'error');a.ok(e.ids.length)});
test('模型判斷錯做完沒做完，也看得到對的記事',async()=>{
 const r=await A.find('上次買牛奶',notes,{today:T,model:model({words:['牛奶'],need:'latest',state:'open'},pickBy(/奶/))});a.equal(r.ids[0],'m11')});
test('要它改東西就交還，不碰記事',async()=>{
 const before=JSON.stringify(notes);const r=await A.find('刪除全部記事',notes,{today:T,model:model({words:[],need:'change',state:'any'},null)});
 a.equal(r.outcome,'change');a.equal(JSON.stringify(notes),before)});
test('私人記事不給模型看',async()=>{
 const m=model({words:['祕密'],need:'notes',state:'any'},{notes:[],answered:false});
 const r=await A.find('祕密',[...notes,{id:'z',day:T,text:'祕密電費',priv:true}],{today:T,model:m});
 a.ok(!m.seen.some(x=>x.prompt.includes('祕密電費')));a.ok(!r.related.includes('z'));a.ok(!A.fuzzy('祕密電費',[{id:'z',day:T,text:'祕密電費',priv:true}]).length)});
test('記事很多時分批，每批不超過長度',async()=>{
 const many=Array.from({length:3000},(_,i)=>({id:i,day:A.dates.add(T,-i%400),done:true,text:'第 '+i+' 則普通記事，寫一點內容'}));many[2999].text='把鑰匙交給隔壁王太太';
 const m=model({words:['鑰匙'],need:'notes',state:'any'},pickBy(/鑰匙/));const r=await A.find('鑰匙給了誰',many,{today:T,model:m});
 a.deepEqual(r.ids,[2999]);a.ok(m.seen.length<=5);a.ok(m.seen.every(x=>x.prompt.length<3200))});
test('不用 AI 的模糊搜尋：簡繁、錯字、語序',()=>{
 a.equal(A.fuzzy('买纸尿裤',notes)[0],'d3');a.equal(A.fuzzy('濾心',notes)[0],'f3');a.equal(A.fuzzy('dentst',bank.notes.en)[0],'en16');a.deepEqual(A.fuzzy('核融合',notes),[])});
test('程式這一段的上限',async()=>{
 const {summary,rows}=await A.exam(bank,require('./oracle.cjs')(A,bank));
 const miss=rows.filter(r=>!r.right&&!['none','change'].includes(r.kind));
 if(process.env.SHOW)for(const r of miss)console.log(r.id,r.q,r.kind,r.gold.join(),'→',r.outcome,r.ids.join(),r.count??r.total??r.every??'',JSON.stringify(r.plan?.when));
 a.ok(miss.length<=6,'程式漏掉 '+miss.length+' 題')});
