const test=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {copyStore}=require('../src/copies'),{disk}=require('./copy-disk.cjs');
const sha=s=>require('node:crypto').createHash('sha256').update(s).digest('hex');
function setup(t){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'copies-')),faults={},replies=[];
 t.after(()=>fs.rmSync(root,{recursive:true}));
 const make=()=>copyStore({...disk(root,faults),send:js=>replies.push(JSON.parse(js.match(/^window\.noteOnceCopyReply\?\.\((.*)\);true;$/)[1]))});
 let port=make(),id=0;
 const ask=async message=>{await port.handle({v:2,id:++id,...message});const r=replies.pop();a.equal(r.id,id);return r};
 const list=async()=>(await ask({copy:'list'})).items;
 async function save(text,replaces,keep=false,block=49152){
  const bytes=Buffer.from(text);
  let r=await ask({copy:'begin',hash:sha(text),size:bytes.length,replaces,keep});
  for(let i=0;r.state==='ok'&&i*block<bytes.length;i++)r=await ask({copy:'data',index:i,data:bytes.subarray(i*block,(i+1)*block).toString('base64'),last:(i+1)*block>=bytes.length});
  return r.state
 }
 async function read(item){
  let out='';
  for(let index=0;;index++){const r=await ask({copy:'read',name:item.name,index});if(r.state!=='ok')return r.state;out+=r.data;if(r.last)return Buffer.from(out,'base64').toString()}
 }
 const folder=path.join(root,'noteonce-copies');
 return {raw:m=>port.handle(m),ask,list,save,read,faults,replies,folder,files:()=>fs.existsSync(folder)?fs.readdirSync(folder).sort():[],restart(){port.dispose();port=make()}}
}
test('a verified copy replaces the previous one and the last two remain',async t=>{
 const s=setup(t);a.deepEqual(await s.list(),[]);
 a.equal(await s.save('第一版',null),'saved');a.equal(await s.save('第二版',sha('第一版')),'saved');a.equal(await s.save('第三版',sha('第二版')),'saved');
 s.restart();const items=await s.list();
 a.deepEqual(items.map(x=>x.hash),[sha('第三版'),sha('第二版')]);a.equal(await s.read(items[0]),'第三版');a.equal(s.files().length,2);
});
test('only the unreadable generation is kept aside, older ones go',async t=>{
 // 讀不出來的副本另起一代留著。更早的代要清掉，刪掉的記事才不會一直留在手機裡。
 const s=setup(t);await s.save('一',null);await s.save('二',sha('一'));
 a.equal(await s.save('三',sha('二'),true),'saved');a.equal(s.files().length,3,'the previous generation stays');
 a.equal(await s.save('四',sha('三'),true),'saved');a.deepEqual((await s.list()).map(x=>x.hash),[sha('四'),sha('三')]);
 a.equal(await s.save('五',sha('四')),'saved');a.deepEqual((await s.list()).map(x=>x.hash),[sha('五'),sha('四'),sha('三')]);
});
test('large content crosses many blocks byte for byte',async t=>{
 const s=setup(t),text='葉🌿'.repeat(60000);
 a.equal(await s.save(text,null),'saved');a.equal(await s.read((await s.list())[0]),text);
});
test('a stale or unknown expectation never overwrites',async t=>{
 const s=setup(t);await s.save('原本',null);const before=s.files();
 for(const stale of [null,sha('別份')])a.equal(await s.save('另一份',stale),'conflict');
 a.deepEqual(s.files(),before);
});
test('a version that moved during the transfer is noticed at the last block',async t=>{
 const s=setup(t);await s.save('原本',null);const text=Buffer.from('六個位元組');
 a.equal((await s.ask({copy:'begin',hash:sha(text),size:text.length,replaces:sha('原本'),keep:false})).state,'ok');
 // Another host instance finishes first.
 const other=copyStore({...disk(path.dirname(s.folder)),send(){}}),next=Buffer.from('先完成');
 await other.handle({v:2,id:1,copy:'begin',hash:sha(next),size:next.length,replaces:sha('原本'),keep:false});
 await other.handle({v:2,id:2,copy:'data',index:0,data:next.toString('base64'),last:true});
 const before=s.files();
 a.equal((await s.ask({copy:'data',index:0,data:text.toString('base64'),last:true})).state,'conflict');
 a.deepEqual(s.files(),before);
});
test('blocks sent without waiting for replies are still handled in order',async t=>{
 const s=setup(t),text='葉🌿'.repeat(60000),bytes=Buffer.from(text),block=49152,all=[];
 const messages=[{copy:'begin',hash:sha(text),size:bytes.length,replaces:null,keep:false}];
 for(let i=0;i*block<bytes.length;i++)messages.push({copy:'data',index:i,data:bytes.subarray(i*block,(i+1)*block).toString('base64'),last:(i+1)*block>=bytes.length});
 const port=copyStore({...disk(path.dirname(s.folder)),send:js=>all.push(JSON.parse(js.match(/\((.*)\);true;$/)[1]))});
 await Promise.all(messages.map((m,i)=>port.handle({v:2,id:i+1,...m})));
 a.deepEqual(all.map(r=>r.id),messages.map((_,i)=>i+1));a.equal(all.at(-1).state,'saved');a.equal(await s.read((await s.list())[0]),text);
 // A refused start must not let the following blocks write anything.
 all.length=0;const before=s.files();await Promise.all(messages.map((m,i)=>port.handle({v:2,id:i+1,...m})));
 a.equal(all[0].state,'conflict');a.ok(all.slice(1).every(r=>r.state==='error'));a.deepEqual(s.files(),before);
});
test('a torn write leaves the previous copy and is never offered',async t=>{
 const s=setup(t);await s.save('完整內容',null);
 s.faults.torn=5;a.equal(await s.save('寫到一半就沒有空間',sha('完整內容')),'error');delete s.faults.torn;
 a.deepEqual((await s.list()).map(x=>x.hash),[sha('完整內容')]);
 // A killed process cannot clean up after itself.
 fs.writeFileSync(path.join(s.folder,'copy-0000-0000000009-'+sha('中斷')+'-600.json'),'中');
 const r=await s.ask({copy:'list'});a.deepEqual(r.items.map(x=>x.hash),[sha('完整內容')]);a.equal(r.damaged,1);
 a.equal(await s.save('之後',sha('完整內容')),'saved');a.deepEqual((await s.list()).map(x=>x.hash),[sha('之後'),sha('完整內容')]);a.equal(s.files().length,2);
});
test('a kept copy survives every later version',async t=>{
 const s=setup(t);await s.save('讀不出來的舊副本',null);
 a.equal(await s.save('新庫',sha('讀不出來的舊副本'),true),'saved');
 let last='新庫';for(const next of ['新庫2','新庫3','新庫4']){a.equal(await s.save(next,sha(last)),'saved');last=next}
 a.deepEqual((await s.list()).map(x=>x.hash),[sha('新庫4'),sha('新庫3'),sha('讀不出來的舊副本')]);
});
test('the page cannot name a path, skip a block, or exceed the limit',async t=>{
 const s=setup(t);await s.save('內容',null);fs.writeFileSync(path.join(s.folder,'other.json'),'x');
 for(const name of ['../noteonce-copies/other.json','other.json','',null])a.equal((await s.ask({copy:'read',name,index:0})).state,'error');
 a.equal((await s.ask({copy:'data',index:0,data:'AAAA',last:true})).state,'error');
 a.equal((await s.ask({copy:'begin',hash:sha('x'),size:16*1024*1024+1,replaces:sha('內容'),keep:false})).state,'limit');
 await s.ask({copy:'begin',hash:sha('x'),size:6,replaces:sha('內容'),keep:false});a.equal((await s.ask({copy:'data',index:1,data:'AAAA',last:false})).state,'error');
 await s.ask({copy:'begin',hash:sha('x'),size:6,replaces:sha('內容'),keep:false});a.equal((await s.ask({copy:'data',index:0,data:'AAAA',last:true})).state,'error','a short transfer is not a copy');
 a.deepEqual((await s.list()).map(x=>x.hash),[sha('內容')]);
});
test('an unreadable folder is reported, never mistaken for an empty one',async t=>{
 const s=setup(t);await s.save('內容',null);s.faults.list=true;const r=await s.ask({copy:'list'});a.equal(r.state,'error');a.equal(r.items,undefined);
});
test('nothing is sent after the host is gone',async t=>{
 const s=setup(t);s.restart();const n=s.replies.length;
 const old=copyStore({...disk(s.folder),send:()=>a.fail()});old.dispose();await old.handle({v:2,copy:'list',id:1});a.equal(s.replies.length,n);
});
test('one content has one spelling, and a request needs a real number',async t=>{
 // 'QR==' 與 'QQ==' 解出來都是 A。只收標準寫法，讀回逐字比對才有意義。
 const s=setup(t),begin=()=>s.ask({copy:'begin',hash:sha('A'),size:1,replaces:null,keep:false});
 for(const data of ['QR==','====','QQ==\n','QQ=','Q Q=']){a.equal((await begin()).state,'ok');a.equal((await s.ask({copy:'data',index:0,data,last:true})).state,'error',data)}
 a.deepEqual(s.files(),[]);await begin();a.equal((await s.ask({copy:'data',index:0,data:'QQ==',last:true})).state,'saved');
 for(const id of [0,-1])await s.raw({v:2,id,copy:'list'});a.equal(s.replies.length,0);
});
