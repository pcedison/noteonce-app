const fs=require('node:fs'),assert=require('node:assert/strict'),test=require('node:test');
const read=f=>fs.readFileSync(__dirname+'/'+f,'utf8'),page=fs.readFileSync(__dirname+'/../index.html','utf8');
const part=name=>{const i=page.indexOf('function '+name+'(');return page.slice(i,page.indexOf('\n}',i)+2)};
// 日期與重複規則用頁面上真正的那一份，不另外寫一套。
const api=new Function(`const pad=n=>String(n).padStart(2,'0'),dkey=d=>d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
const DAY_MS=86400000,addDays=(d,n)=>{const x=new Date(d);x.setDate(x.getDate()+n);return x},parseKey=k=>{const p=k.split('-');return new Date(+p[0],+p[1]-1,+p[2])};
const fmtMD=d=>(d.getMonth()+1)+'月'+d.getDate()+'日',fmtFull=d=>d.getFullYear()+'年'+fmtMD(d);
let routines=[];
${part('routineMatches')}
${page.match(/^function keyToUTC.*$/m)[0]}\n${page.match(/^function addDaysKey.*$/m)[0]}\n${page.match(/^function diffDaysKey.*$/m)[0]}
${read('history.js')}
${read('facts.js')}
return {history,historyCard:h=>historyCard(h)+historyNotes(h),searchHistory,localAnswer,askHistory,rules:r=>{routines=r}}`)();
const now=new Date(2026,11,27,12);let id=1;
const note=(day,done=true,more={})=>[day,{id:id++,text:'買尿布',done,...more}];
const h=(rows,rules=[])=>api.history(rows,rules,now),text=x=>api.historyCard(x).replace(/<[^>]+>/g,'|').replace(/\|+/g,'|');
test('last time, how often and an estimate come from finished notes',()=>{
 const x=h([note('2026-12-20'),note('2026-12-02'),note('2026-12-11'),note('2026-11-23')]);
 assert.deepEqual([x.last,x.every,x.min,x.max,x.count,x.next],['2026-12-20',9,9,9,4,{day:'2026-12-29',basis:'estimated'}]);
 assert.match(text(x),/上次\|12月20日\|7 天前\|多久一次\|約 9 天\|每次都一樣\|下次\|12月29日\|推估/);
});
test('one very late time does not move the usual gap',()=>{
 const x=h(['2026-07-01','2026-10-01','2026-10-08','2026-10-15','2026-10-23'].map(d=>note(d)));
 assert.deepEqual([x.every,x.min,x.max],[8,7,92]);
 assert.deepEqual(x.next,{day:'2026-10-31',basis:'estimated'});assert.match(text(x),/推估，已過 57 天/);
});
test('too few times never pretend to know the next one',()=>{
 assert.match(text(h([note('2026-12-27')])),/今天\|做過了\|多久一次\|—\|兩次以上才算得出來\|下次\|—\|三次以上才推估/);
 const two=h([note('2026-12-20'),note('2026-12-26')]);assert.equal(two.next,null);assert.match(text(two),/昨天\|多久一次\|約 6 天\|只有兩次，僅供參考/);
});
test('unfinished notes are not counted, and that is said',()=>{
 const x=h([note('2026-12-01'),note('2026-12-10',false),note('2026-12-05')]);
 assert.deepEqual([x.last,x.count,x.unticked],['2026-12-05',2,1]);assert.match(text(x),/另有 1 則沒打勾，沒算進去。/);
});
test('someone who never ticks still gets an answer, marked as such',()=>{
 const x=h([note('2026-12-01',false),note('2026-12-08',false),note('2026-12-15',false)]);
 assert.deepEqual([x.basis,x.every,x.next.day],['written',7,'2026-12-22']);assert.match(text(x),/共 3 次，都還沒打勾，先照記下的日期算。/);
});
test('a planned day beats an estimate',()=>{
 const past=['2026-12-01','2026-12-08','2026-12-15'].map(d=>note(d));
 assert.deepEqual(h([...past,note('2027-01-05',false),note('2026-12-30',false)]).next,{day:'2026-12-30',basis:'planned'});
 assert.match(text(h([...past,note('2026-12-27',false)])),/下次\|今天\|還沒做/);
 assert.match(text(h([...past,note('2027-01-05',false)])),/2027年1月5日\|已經排好/);
});
test('a repeat rule gives its next day, honouring skips and the end date',()=>{
 const rule={id:'r1',text:'買尿布',freq:[1,4]};// 12-27 是星期日，下一次是星期一
 assert.deepEqual(h([],[rule]).next,{day:'2026-12-28',basis:'planned'});
 assert.equal(h([],[{...rule,skips:[{day:'2026-12-28',note:{}}]}]).next.day,'2026-12-31');
 assert.equal(h([],[{...rule,until:'2026-12-27'}]).next,null);assert.equal(text(h([],[{...rule,until:'2026-12-27'}])),'');
 assert.match(text(h([],[rule])),/還沒有做完的紀錄。/);
});
test('private notes stay out and are mentioned',()=>{
 const x=h([note('2026-12-20'),note('2026-12-26',true,{detail:{priv:true}})]);
 assert.deepEqual([x.last,x.count,x.hidden],['2026-12-20',1,1]);assert.match(text(x),/不含私人記事。/);
 assert.equal(text(h([note('2026-12-26',true,{detail:{priv:true}})])),'');
});
test('twice on one day counts once, and only recent gaps are used',()=>{
 assert.match(text(h([note('2026-12-20'),note('2026-12-20'),note('2026-12-10')])),/共 2 次，照做完的記事算。同一天算一次。/);
 const old=[...Array(12)].map((_,i)=>note('2026-01-'+String(i+1).padStart(2,'0')));
 const x=h([...old,...['2026-03-01','2026-04-01','2026-05-01','2026-06-01','2026-07-01','2026-08-01','2026-09-01','2026-10-01','2026-11-01','2026-12-01'].map(d=>note(d))]);
 assert.equal(x.recentOnly,true);assert.equal(x.every,31);
});
test('a confirmed purchase uses its own day; an appointment ahead is the next one',()=>{
 const x=h([note('2026-12-20',false,{detail:{fact:{kind:'buy',at:'2026-12-18'}}}),note('2026-12-01',false,{detail:{fact:{kind:'visit',at:new Date(2027,0,8,9).toISOString()}}})]);
 assert.deepEqual([x.last,x.next.day,x.next.basis],['2026-12-18','2027-01-08','planned']);
});
test('search shows it for a real word only',()=>{
 api.rules([]);const rows=[note('2026-12-20')];
 assert.ok(api.searchHistory(rows,'奶'));assert.ok(api.searchHistory(rows,'milk'));assert.equal(api.searchHistory(rows,'a'),null);assert.equal(api.searchHistory([],'尿布'),null);
});
const all=[['2026-12-20','買尿布',true],['2026-12-11','買尿布 399',true],['2026-12-02','尿布買好了',true],['2026-12-15','換尿布教學',true],['2026-12-03','剪頭髮',true],['2026-11-03','剪頭髮',true]].map(([d,t,done])=>[d,{id:id++,text:t,done}]);
const ask=(q,range=0)=>api.askHistory(q,all,api.localAnswer(q,all,now,range),range);
test('questions about how often find the same thing in different wording',()=>{
 api.rules([]);
 for(const [q,topic,n] of [['多久買一次尿布？','買尿布',3],['買尿布的頻率','買尿布',3],['尿布多久買一次','買尿布',3],['多久補一次尿布','尿布',4],['剪頭髮多久一次','剪頭髮',2],['多久剪一次頭髮','剪頭髮',2],['多久沒剪頭髮了','剪頭髮',2],['我們平均幾天買一次尿布？','買尿布',3],['上次剪頭髮是什麼時候？','剪頭髮',2],['下次什麼時候剪頭髮','剪頭髮',2]]){
  const x=ask(q);assert.equal(x?.topic,topic,q);assert.equal(x.rows.length,n,q);
 }
 assert.equal(ask('多久換一次機油'),null);assert.equal(ask('上次買尿布花多少錢'),null);assert.equal(ask('今天還有哪些待辦'),null);assert.equal(ask('多久'),null);
});
test('the chosen period limits what is counted',()=>{
 // 只算期間內的。日期跟著真的今天走，所以用相對的日子。
 const day=n=>{const d=new Date();d.setDate(d.getDate()-n);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
 const rows=[5,60,120].map(n=>[day(n),{id:n,text:'買尿布',done:true}]),count=(q,range)=>api.askHistory(q,rows,api.localAnswer(q,rows,new Date(),range),range).history.count;
 assert.deepEqual([count('多久買一次尿布',0),count('多久買一次尿布',90),count('多久買一次尿布',30),count('近90天多久買一次尿布',0),count('近90天多久買一次尿布',30)],[3,2,1,2,1]);
 // 確認過的購買看交易日，不看寫在哪一頁。
 const bought=(page,at)=>({page,at}),facts=[bought(0,400),bought(100,3)].map(({page,at},i)=>[day(page),{id:200+i,text:'買尿布',done:false,detail:{fact:{kind:'buy',at:day(at)}}}]);
 const x=api.askHistory('多久買一次尿布',facts,api.localAnswer('多久買一次尿布',facts,new Date(),30),30);assert.deepEqual([x.rows.length,x.history.last],[1,day(3)]);
});
test('a cancelled appointment is never shown as planned or done',()=>{
 const at=new Date(Date.now()+5*864e5).toISOString(),rows=[['2026-12-20',{id:1,text:'預約牙醫',done:false,detail:{key:'k',fact:{kind:'visit',at}}}],['2026-12-27',{id:2,text:'取消預約牙醫',done:false}]];
 const ans=api.localAnswer('下次預約牙醫',rows,new Date());assert.match(ans.label,/取消或改期/);assert.equal(api.askHistory('下次預約牙醫',rows,ans),null);
 const x=h([note('2026-12-01'),note('2026-12-26',true,{text:'取消買尿布'}),note('2026-12-28',false,{text:'Cancel diapers'})]);
 assert.deepEqual([x.last,x.count,x.next,x.changed],['2026-12-01',1,null,2]);assert.match(text(x),/有取消或改期的紀錄，請核對原文。/);
});
test('a question never brings up private notes',()=>{
 const rows=[['2026-12-20',{id:1,text:'看醫生',done:true,detail:{priv:true}}]];
 assert.equal(api.askHistory('多久看一次醫生',rows,api.localAnswer('多久看一次醫生',rows,now)),null);
});
