const {test}=require('node:test'),a=require('node:assert/strict');
for(const f of ['../engine/dates.js','../engine/find.js','../engine/remind.js','../bank/index.js'])require(f);
const A=globalThis.NoteAI,bank=A.bank(require('../bank/files.cjs')),T=bank.today,notes=bank.notes.hant;
// 代替模型把記事讀成事實，用來驗程式的計算與排序。
const THINGS=[[/鮮奶/,'鮮奶',1],[/牛奶/,'牛奶',1],[/幫寶適/,'幫寶適',1],[/尿/,'尿布',1],[/髮/,'剪頭髮',1],[/濾心/,'濾心',1],[/電費/,'電費',1,1],[/水費/,'水費',1,1],[/手機|電信/,'手機費',1,1],[/加油/,'加油',1],[/退貨/,'鞋子',0,1],[/報名/,'游泳班',0,1],[/圖書館預約/,'書',0,1],[/護照/,'護照',0,1],[/洗牙|回診|心臟/,'看診',0,1],[/訂高鐵/,'車票',0,1]];
const WHO=[[/阿明/,'阿明'],[/淑芬說好/,'淑芬'],[/欠大哥/,'大哥']];
const reader={async run({prompt,schema}){
 if(schema.name==='Groups'){const at=x=>+(new RegExp('\\[(\\d+)\\] '+x+'$','m').exec(prompt)?.[1]||0);return {groups:[[at('牛奶'),at('鮮奶')],[at('尿布'),at('幫寶適')],[99,100]]}}
 return {items:[...prompt.matchAll(/^\[(\d+)\] (.*)$/gm)].map(([,n,t])=>{const x=THINGS.find(x=>x[0].test(t)),w=WHO.find(x=>x[0].test(t));return {n:+n,thing:x?.[1]||t.slice(0,4),who:w?.[1]||'',again:!!x?.[2],loss:!!x?.[3]}})}
}};
const ready=(async()=>{const {cache,failed}=await A.read(notes,reader);a.equal(failed,0);return {cache,same:await A.merge(notes,cache,reader)}})();
test('同一樣東西不同寫法會併在一起，亂給的編號不理',async()=>{
 const {cache,same}=await ready;a.equal(same.length,2);
 const g=A.clusters(notes,cache,same).find(g=>g.names.includes('牛奶'));a.equal(g.notes.length,11);a.ok(g.names.includes('鮮奶'))});
test('每天早上一則：最多三件，順序照已定的規則',async()=>{
 const {cache,same}=await ready,m=A.morning(notes,cache,T,{same});
 a.deepEqual(m.map(x=>[x.type,x.id]),[['due','o5'],['due','e4'],['star','o6']]);
 a.deepEqual(m.map(x=>A.why(x)),['再 1 天到期（12/31）','再 3 天到期（1/2）','你標了重要'])});
test('每種提醒都算得出來',async()=>{
 const {cache,same}=await ready,all=A.items(notes,cache,T,{same}),of=t=>all.filter(x=>x.type===t);
 a.deepEqual(of('promise').map(x=>x.who).sort(),['大哥','淑芬','阿明'].sort());
 const milk=of('cycle').find(x=>x.text==='牛奶');a.equal(A.why(milk),'通常每週日，上次 12/20');
 const diaper=of('cycle').find(x=>/尿布|幫寶適/.test(x.text));a.equal(diaper.every,21);a.equal(diaper.next,'2026-12-31');
 const old=of('late').find(x=>x.id==='o1');a.equal(A.why(old),'放了 23 天，還要做嗎？');
 a.ok(all.findIndex(x=>x.type==='due')<all.findIndex(x=>x.type==='promise'));
 a.ok(all.findIndex(x=>x.type==='promise')<all.findIndex(x=>x.type==='cycle'));
 a.ok(all.findIndex(x=>x.type==='cycle')<all.findIndex(x=>x.type==='late'))});
test('日子往後走，提醒跟著變',async()=>{
 const {cache,same}=await ready,on=d=>A.morning(notes,cache,d,{same}).map(x=>x.id+':'+A.why(x));
 a.ok(on('2027-01-02').includes('e4:今天到期'));a.ok(on('2027-01-04').includes('e4:過期 2 天'));
 a.ok(on('2027-01-05').some(x=>x==='s2:今天到期'));
 const w=A.week(notes,cache,T,{same});a.equal(w.length,7);a.ok(w.every(x=>x.count<=3))});
test('一鍵關掉某一類，不重要的往後排',async()=>{
 const {cache,same}=await ready;
 a.ok(A.morning(notes,cache,T,{same,off:['due']}).every(x=>x.type!=='due'));
 a.equal(A.morning(notes,cache,T,{same,off:A.reminderTypes}).length,0);
 const first=A.morning(notes,cache,T,{same})[0];a.ok(!A.morning(notes,cache,T,{same,down:{[first.key]:1}}).some(x=>x.key===first.key))});
test('已經買了、已經記了就不再提；停很久的不提',()=>{
 const make=(days,open)=>[...days.map((day,i)=>({id:i,day,done:true,text:'買米'})),...(open?[{id:99,day:open,done:false,text:'買米'}]:[])];
 const cache=Object.fromEntries(make([],'x').concat(make(['2026-10-01','2026-10-31','2026-11-30','2026-12-30'])).map(n=>[A.factKey(n),{thing:'米',who:'',again:true,loss:false}]));
 const has=(list,d)=>A.items(list,cache,d).some(x=>x.type==='cycle');
 a.ok(has(make(['2026-10-01','2026-10-31','2026-11-30']),'2026-12-30'));
 a.ok(!has(make(['2026-10-01','2026-10-31','2026-11-30'],'2026-12-29'),'2026-12-30'));
 a.ok(!has(make(['2026-10-01','2026-10-31','2026-11-30','2026-12-30']),'2026-12-30'));
 a.ok(!has(make(['2026-10-01','2026-10-31','2026-11-30']),'2027-03-01'));
 a.ok(!has(make(['2026-10-01','2026-10-05','2026-12-20']),'2026-12-30'),'間隔不穩定')});
test('私人記事和固定重複的記事不讀也不提',async()=>{
 const seen=[],m={async run(x){seen.push(x.prompt);return {items:[]}}},x=[{id:1,day:'2026-12-01',done:false,text:'祕密',priv:true},{id:2,day:'2026-12-01',done:false,text:'吃藥',rid:3}];
 await A.read(x,m);a.equal(seen.length,0);a.equal(A.items(x,{},T).length,0)});
test('模型寫的人名不在記事裡就不採用，壞掉的回覆不影響其他記事',async()=>{
 let n=0;const m={async run(){if(!n++)throw Error('busy');return {items:[{n:1,thing:'傘',who:'王先生',again:'yes',loss:1},{n:1,thing:'重複'},{n:9,thing:'x'}]}}};
 const x=Array.from({length:7},(_,i)=>({id:i,day:T,done:false,text:'還傘給小美'+i}));const {cache,failed}=await A.read(x,m);
 a.equal(failed,1);a.deepEqual(Object.values(cache),[{thing:'傘',who:'',again:false,loss:false}])});
test('到期日的標準答案由程式算出來都對',async()=>{
 const r=await A.readingExam(bank,reader);const bad=r.rows.filter(x=>!x.due).map(x=>x.text);a.deepEqual(bad,[])});
