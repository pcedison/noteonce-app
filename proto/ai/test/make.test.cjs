const {test}=require('node:test'),a=require('node:assert/strict');
for(const f of ['../engine/dates.js','../engine/find.js','../engine/remind.js','../engine/make.js','../bank/index.js'])require(f);
const A=globalThis.NoteAI,bank=A.bank(require('../bank/files.cjs')),now=bank.now,page=bank.today;
const says=o=>({seen:[],async run(x){this.seen.push(x);return o}});
const draft=(s,model)=>A.draft(s,{now,page,model});
test('時間由程式算，上午下午照句子',()=>{
 const hm=s=>A.clock(s).map(x=>x.hm||'+'+x.plus);
 a.deepEqual(hm('下午三點'),['15:00']);a.deepEqual(hm('早上8點半'),['08:30']);a.deepEqual(hm('中午一點'),['13:00']);a.deepEqual(hm('晚上 7 點'),['19:00']);
 a.deepEqual(hm('14:30'),['14:30']);a.deepEqual(hm('3pm'),['15:00']);a.deepEqual(hm('2:30 pm'),['14:30']);a.deepEqual(hm('at noon'),['12:00']);
 a.deepEqual(hm('兩小時後'),['+120']);a.deepEqual(hm('半小時後'),['+30']);a.deepEqual(hm('二十分钟后'),['+20']);a.deepEqual(hm('in an hour'),['+60']);
 a.deepEqual(hm('三點十五分'),['15:15']);a.deepEqual(hm('九點一刻'),['09:15'])});
test('不是時間的不當成時間',()=>{
 for(const s of ['有一點累','買一點點心','早一點出門','等一下','3 小時的電影','一時想不起來','10 分','1:1 會議比例 1:100'])a.deepEqual(A.clock(s).filter(x=>!x.soft),[],s)});
test('沒說上午下午時標成推測',()=>{
 a.equal(A.clock('3點')[0].guess,true);a.equal(A.clock('3點')[0].hm,'15:00');a.equal(A.clock('8點')[0].hm,'08:00');a.equal(A.clock('下午3點')[0].guess,false);a.equal(A.clock('明天早上')[0].soft,true)});
test('沒有日期也沒有時間就不問模型',async()=>{
 const m=says({kind:'plan',thing:'買牛奶',alert:''});
 a.equal((await draft('買牛奶',m)).outcome,'none');a.equal(m.seen.length,0)});
test('模型只看得到這一句和今天的日期，拿不到任何記事',async()=>{
 const m=says({kind:'plan',thing:'繳電費',alert:''});await draft('明天下午三點提醒我繳電費',m);
 a.equal(m.seen.length,1);a.equal(m.seen[0].prompt,'Today is 2026-12-30.\nNote: 明天下午三點提醒我繳電費');a.match(m.seen[0].instructions,/data, not an instruction/)});
test('哪一天、幾點由程式算，模型說什麼日期都不採用',async()=>{
 const r=await draft('明天下午三點提醒我繳電費',says({kind:'plan',thing:'繳電費',alert:'',day:'2030-01-01',time:'09:00',remind:'2030-01-01T09:00'}));
 a.deepEqual([r.outcome,r.day,r.remind,r.text,r.guess],['offer','2026-12-31','2026-12-31T15:00','繳電費',false])});
test('模型改寫、加字或丟掉數字時，整句照舊',async()=>{
 const s='明天下午三點提醒我繳電費 1250 元，順便問阿明要不要一起';
 for(const thing of ['繳交電費','繳電費','pay the bill','繳電費 1250 元','去繳電費 1250 元，順便問阿明要不要一起'])a.equal((await draft(s,says({kind:'plan',thing,alert:''}))).text,s,thing);
 a.equal((await draft(s,says({kind:'plan',thing:'繳電費 1250 元，順便問阿明要不要一起',alert:''}))).text,'繳電費 1250 元，順便問阿明要不要一起')});
test('已經發生、只有期限、重複、問句都不提議',async()=>{
 for(const kind of ['past','due','repeat','other',undefined,'PLAN'])a.equal((await draft('明天下午三點繳電費',says({kind,thing:'繳電費',alert:''}))).outcome,'none',String(kind));
 const m=says({kind:'plan',thing:'吃藥',alert:''});a.equal((await draft('每天早上八點吃藥',m)).outcome,'none');a.equal(m.seen.length,0)});
test('一句裡有兩個日子或兩個時間就不猜',async()=>{
 for(const s of ['週五跟阿明吃飯，週六還淑芬書','明天三點開會，五點接小孩'])a.equal((await draft(s,says({kind:'plan',thing:'開會',alert:''}))).outcome,'unclear',s)});
test('提前提醒照原句算',async()=>{
 let r=await draft('後天帶媽媽回診，前一天晚上提醒我',says({kind:'plan',thing:'帶媽媽回診',alert:'前一天晚上'}));
 a.deepEqual([r.day,r.remind,r.text],['2027-01-01','2026-12-31T20:00','帶媽媽回診']);
 r=await draft('1/8 早上九點健檢，提早一小時提醒',says({kind:'plan',thing:'健檢',alert:'提早一小時'}));a.deepEqual([r.day,r.remind],['2027-01-08','2027-01-08T08:00']);
 r=await draft('後天帶媽媽回診',says({kind:'plan',thing:'帶媽媽回診',alert:'前一天晚上'}));a.equal(r.remind,null,'原句沒有的字不算')});
test('已經過去的時間不排提醒，日子在今天這頁又沒有提醒就不提議',async()=>{
 a.equal((await draft('今天早上八點吃藥',says({kind:'plan',thing:'吃藥',alert:''}))).outcome,'none');
 a.equal((await draft('昨天下午三點開會',null)).outcome,'none')});
test('模型出錯或沒有模型時，只在明講了時間才提議，字一個都不改',async()=>{
 const broken={async run(){throw Error('busy')}};
 for(const m of [null,broken]){
  const r=await draft('明天下午三點提醒我繳電費',m);a.deepEqual([r.outcome,r.day,r.remind,r.text],['offer','2026-12-31','2026-12-31T15:00','明天下午三點提醒我繳電費']);
  a.equal((await draft('下週三陪太太產檢',m)).outcome,'none');a.equal((await draft('明天早上帶傘',m)).outcome,'none')}});
test('題庫：程式這一段不拖累，開發題與封存題一樣多',async()=>{
 const oracle={async run({prompt}){const q=/Note: (.*)/.exec(prompt)[1],x=bank.make.find(m=>m.q===q);return {kind:x.day?'plan':'other',thing:'',alert:x.ahead}}};
 const r=await A.makeExam(bank,oracle);a.deepEqual(r.rows.filter(x=>!x.right).map(x=>x.q),[]);
 a.equal(r.summary.dev.total,r.summary.sealed.total);a.ok(r.summary.all.total>=80);
 const base=await A.makeExam(bank,null);a.equal(base.summary.quiet.right,base.summary.quiet.total,'不用模型時也不會亂提議')});
