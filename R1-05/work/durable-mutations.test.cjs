const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),test=require('node:test'),{webcrypto}=require('node:crypto')
const source=fs.readFileSync(__dirname+'/base.html','utf8')
const storage=source.slice(source.indexOf("const LS_KEY = "),source.indexOf('/* ---- 重複記事 ---- */'))
const change=source.slice(source.indexOf('function canChange('),source.indexOf('function materializeRoutines('))
const clone=x=>structuredClone(x),tick=()=>new Promise(ok=>setImmediate(ok))

// localStorage memory is deliberately NOT flushed by getItem/setItem. Only IDB
// transaction completion persists the journal; crash creates a new JS/LS process.
function disk(){return {ls:new Map(),idb:new Map()}}
function environment(d){
 const memory=new Map(d.ls),elements=new Map(),timers=new Map();let nextTimer=0,chain=Promise.resolve(),failStrict=0,holdStrict=0,release=null,heldSignal=null,failReadAfterCommit=false
 const element=id=>{if(!elements.has(id))elements.set(id,{value:'',selectionStart:0,selectionEnd:0,selectionDirection:'none',handlers:{},addEventListener(e,fn){this.handlers[e]=fn},classList:{toggle(){},add(){},remove(){}},setSelectionRange(){},focus(){}});return elements.get(id)}
 const db={close(){},transaction(name,mode='readonly',options){
  const write=mode==='readwrite',strict=options?.durability==='strict',requests=[];let map,aborted=false,active=false,pumping=false,settled=false,end
  const tx={objectStore:()=>table,abort(){aborted=true;pump()}}
  const done=new Promise(ok=>end=ok)
  function finish(){if(settled)return;settled=true;if(!aborted&&write){d.idb=map;if(failReadAfterCommit&&map.has('!mutation.committed')&&!map.has('!restore.pending')){failReadAfterCommit=false;context.failReadOnce=true}}try{(aborted?tx.onabort:tx.oncomplete)?.()}finally{end()}}
  function pump(){if(!active||pumping||settled)return;pumping=true;setImmediate(()=>{
   pumping=false;if(aborted)return finish()
   const op=requests.shift()
   if(op){try{op.req.result=op.fn();op.req.onsuccess?.({target:op.req})}catch(e){tx.error=e;aborted=true}pump();return}
   if(write&&strict&&failStrict>0&&--failStrict===0){aborted=true;return finish()}
   if(write&&strict&&holdStrict>0&&--holdStrict===0){release=()=>{release=null;finish()};heldSignal?.resolve();return}
   finish()
  })}
  const request=fn=>{const req={};requests.push({req,fn});pump();return req}
  const table={get:key=>request(()=>clone(map.get(key))),getAll:()=>request(()=>[...map.entries()].sort(([a],[b])=>String(a).localeCompare(String(b))).map(([,v])=>clone(v))),getAllKeys:()=>request(()=>[...map.keys()]),put:(value,key)=>request(()=>{map.set(key,clone(value));return key}),delete:key=>request(()=>map.delete(key)),clear:()=>request(()=>map.clear())}
  chain=chain.then(()=>{map=clone(d.idb);active=true;pump();return done});return tx
 }}
 const context=vm.createContext({console,TextEncoder,Uint8Array,DOMException,crypto:webcrypto,Date,Map,Set,Promise,JSON,Number,Object,Array,String,Error,structuredClone,
  localStorage:{getItem:key=>{if(context.failReadOnce){context.failReadOnce=false;throw Error('read')}return memory.get(key)??null},setItem:(key,value)=>{if(context.failLS)throw Error('quota');memory.set(key,String(value))},removeItem:key=>memory.delete(key)},
  indexedDB:{open(){const req={};setImmediate(()=>{req.result=db;req.onsuccess?.()});return req}},navigator:{},window:{crypto:webcrypto},document:{body:{dataset:{}},getElementById:element},$:element,
  setTimeout:(fn,delay)=>{const id=++nextTimer;timers.set(id,fn);return id},clearTimeout:id=>timers.delete(id),
  uid:1,store:{},routines:[],themePref:null,noteTheme:'green',hintShown:true,lastRollAsk:null,today:new Date('2026-12-21T00:00:00Z'),current:new Date('2026-12-21T00:00:00Z'),sheetOpen:false,inZoom:false,inMonth:false,
  dkey:d=>d.toISOString().slice(0,10),isValidKey:s=>/^\d{4}-\d{2}-\d{2}$/.test(s),validFrequency:()=>true,validateDetails(){},checkRepeats(){},normalizeNoteTheme:s=>s||'green',sameDay:(a,b)=>+a===+b,
  renderDate(){},renderDay(){},setTheme(){},setNoteTheme(){},checkRollover(){},toast(){},closeSheet(){context.sheetOpen=false},matchMedia:()=>({matches:false}),issue:s=>{throw Error(s)},BackupIssue:class extends Error{},injectFailure:false,injectSave:false,
 })
 vm.runInContext(storage+'\n'+change+'\n'+source.slice(source.indexOf("$('#retrySave').addEventListener('click'"),source.indexOf("$('#searchBtn').addEventListener('click'")),context)
 const run=code=>vm.runInContext(code,context)
 return {run,memory,context,retry:()=>element('#retrySave').handlers.click(),failRead(){failReadAfterCommit=true},async idle(){await chain;await tick()},fail(n=1){failStrict=n},hold(n=1){holdStrict=n;heldSignal=Promise.withResolvers()},async held(){
  if(!release){
   assert.ok(heldSignal,'a held strict transaction was requested')
   let timeout
   try{await Promise.race([heldSignal.promise,new Promise((_,reject)=>{timeout=setTimeout(()=>reject(Error('strict transaction did not reach held completion')),5000)})])}
   finally{clearTimeout(timeout)}
  }
  assert.ok(release,'strict transaction reached held completion')
 },async released(){await this.held();release()},async add(text='fiction'){
  context.newText=text;await run(`(async()=>{const old=baseline,next=withNote(dkey(today),newText),proposed=JSON.stringify(next);const receipt={before:await digest(old),after:await digest(proposed),day:dkey(today),text:newText,id:uid};if(uid===1&&old===initialRaw(dkey(today)))receipt.seedDay=dkey(today);await writeAdd(receipt,old,proposed);adopt(next,proposed);pendingAdd=null;scheduleCleanup(proposed)})()`)
 }}
}
async function fresh(){const d=disk(),h=environment(d);assert.equal(await h.run('boot()'),true);d.ls=new Map(h.memory);return {d,h}}
async function cold(d){const h=environment(d);assert.equal(await h.run('boot()'),true);return h}

test('acknowledged add then generic done survives crash with stale LS disk and no restorepoint',async()=>{
 const {d,h}=await fresh();await h.add('confirmed add');assert.equal(h.run('previousAvailable'),false)
 assert.equal(await h.run("store[dkey(today)][0].done=true;commitChange()"),true);await h.idle()
 const reopened=await cold(d)
 assert.equal(reopened.run('(store[dkey(today)]||[]).length'),1)
 assert.equal(reopened.run('store[dkey(today)][0].done'),true)
})
test('generic acknowledgement remains busy until strict journal commit completes',async()=>{
 const {d,h}=await fresh();await h.add();h.hold(2)
 let finished=false;const result=Promise.resolve(h.run("store[dkey(today)][0].done=true;commitChange()")).then(v=>{finished=true;return v})
 await h.held()
 assert.equal(d.idb.has('!restore.pending'),true,'prepare committed; the full checkpoint transaction is still held')
 assert.equal(finished,false);assert.equal(h.run('submitting'),true)
 assert.equal(h.run('store[dkey(today)][0].done'),false,'renderers see only acknowledged state while committing')
 await h.released();assert.equal(await result,true);assert.equal(h.run('submitting'),false)
 assert.equal(h.run('store[dkey(today)][0].done'),true)
})
test('full checkpoint preserves edit, order, routine, skip, delete and preferences after stale-LS crash',async()=>{
 const changes=["store[dkey(today)][0].text='edited'","store[dkey(today)].reverse()","routines.push({id:'r8',text:'routine',freq:'daily'})","routines.push({id:'r8',text:'routine',freq:'daily',skips:[{day:dkey(today),position:0,note:{id:8,text:'skip',done:false,rid:'r8'}}]});uid=9","store[dkey(today)].splice(0,1)","themePref='dark';noteTheme='paper'","extras.prefs={large:true,memory:false}"]
 for(const code of changes){const {d,h}=await fresh();await h.add('first');await h.add('second');assert.equal(await h.run(code+';commitChange()'),true);const expected=h.run('baseline'),c=await cold(d);assert.equal(c.run('baseline'),expected,code)}
})
test('prepare/commit transaction failures retain previous data and a single full retry proposal',async()=>{
 for(const transaction of [1,2]){
  const {d,h}=await fresh();await h.add();const before=h.run('baseline');h.fail(transaction)
  assert.equal(await h.run("store[dkey(today)][0].text='edited';commitChange()"),false)
  assert.equal(h.run('baseline'),before);assert.equal(h.run('pendingMutation.before'),before)
  assert.equal(h.run('canChange()'),false,'retry proposal cannot be overwritten by another action')
  const afterCold=await cold(d);assert.equal(afterCold.run('baseline'),before)
  assert.equal(await h.run('boot()'),true)
  assert.equal(h.run('canChange()'),false,'boot does not discard an unresolved retry proposal')
  assert.equal(await h.run('adopt(readLibrary(pendingMutation.proposed),baseline);commitChange()'),true)
  const c=await cold(d);assert.equal(c.run('store[dkey(today)].length'),1);assert.equal(c.run('store[dkey(today)][0].text'),'edited')
 }
})
test('LS write failure rolls back the prepared journal without losing the acknowledged Add',async()=>{
 const {d,h}=await fresh();await h.add();const before=h.run('baseline');h.context.failLS=true
 assert.equal(await h.run("store[dkey(today)][0].done=true;commitChange()"),false)
 assert.equal(h.run('baseline'),before);assert.equal((await cold(d)).run('baseline'),before)
})
test('retry reconciles an already durable commit once and restores operable UI',async()=>{
 const {d,h}=await fresh();await h.add();h.failRead()
 assert.equal(await h.run('store[dkey(today)][0].done=true;commitChange()'),false)
 assert.equal(h.run('!!pendingMutation'),true);assert.equal(h.run('input.readOnly'),true)
 await h.retry()
 assert.equal(h.run('pendingMutation'),null);assert.equal(h.run('store[dkey(today)][0].done'),true)
 assert.equal(h.run('input.readOnly'),false)
 assert.equal((await cold(d)).run('store[dkey(today)].length'),1)
})
test('crash between strict pending and strict committed returns the previous complete library',async()=>{
 const {d,h}=await fresh();await h.add();const before=h.run('baseline');h.hold(2)
 void h.run("store[dkey(today)][0].done=true;commitChange()")
 await h.held()
 const crashed=disk();crashed.ls=clone(d.ls);crashed.idb=clone(d.idb)
 const c=await cold(crashed);assert.equal(c.run('baseline'),before);assert.equal(c.run('store[dkey(today)][0].done'),false)
 await h.released()
})
test('post-import mutation and exact undo preserve original COMMIT.before and checkpoint ancestry',async()=>{
 const {d,h}=await fresh();await h.add('original');const original=h.run('baseline')
 async function replace(proposed){h.context.targetRaw=proposed;await h.run(`(async()=>{const plan={before:baseline,proposed:targetRaw,data:readLibrary(targetRaw)};const data=await replaceVerified(plan);adopt(data,targetRaw)})()`)}
 const incoming=JSON.parse(original);incoming.store['2026-12-21'][0].text='imported';const imported=JSON.stringify(incoming)
 await replace(imported);assert.equal(h.run('previousAvailable'),true)
 assert.equal(await h.run('store[dkey(today)][0].done=true;commitChange()'),true)
 assert.equal(await h.run('(async()=> (await getRestoreSlot(COMMIT_KEY)).before)()'),original)
 assert.equal((await cold(d)).run('store[dkey(today)][0].done'),true)
 await replace(original);assert.equal((await cold(d)).run('baseline'),original)
 assert.equal(await h.run("noteTheme='paper';commitChange()"),true);assert.equal((await cold(d)).run('noteTheme'),'paper')
})
test('unrelated valid libraries and missing unknown existing libraries are never replaced with defaults',async()=>{
 const {d,h}=await fresh();await h.add();await h.run('store[dkey(today)][0].done=true;commitChange()')
 const foreign=JSON.parse(h.run('initialRaw(dkey(today))'));foreign.uid=42
 d.ls.set(h.run('LS_KEY'),JSON.stringify(foreign));const c=await cold(d);assert.equal(c.run('uid'),42)
 const old=disk(),oldRaw={...foreign,store:{'2026-12-21':[{id:1,text:'existing',done:false}]}}
 old.ls.set(h.run('LS_KEY'),JSON.stringify(oldRaw));const older=environment(old);assert.equal(await older.run('boot()'),true)
 assert.equal(await older.run("noteTheme='paper';commitChange()"),true);old.ls.clear()
 const missing=environment(old);assert.equal(await missing.run('boot()'),false);assert.equal(missing.run('storageState'),'missing');assert.equal(missing.memory.size,0)
})
test('stale tabs cannot replace a later checkpoint or acknowledge an Add on an obsolete branch',async()=>{
 const {d,h}=await fresh();await h.add();const stale=environment(d);assert.equal(await stale.run('boot()'),true)
 assert.equal(await h.run('store[dkey(today)][0].done=true;commitChange()'),true)
 assert.equal(await stale.run("store[dkey(today)][0].text='stale';commitChange()"),false)
 assert.equal((await cold(d)).run('store[dkey(today)][0].done'),true)
 await assert.rejects(stale.add('stale add'))
 assert.equal((await cold(d)).run('store[dkey(today)].length'),1)
})
async function replaceAt(h,text){
 h.context.importText=text
 return h.run(`(async()=>{const data=structuredClone(snapshot());data.store[dkey(today)][0].text=importText;const proposed=JSON.stringify(data);const next=await replaceVerified({before:baseline,proposed,data});if(next)adopt(next,proposed);return next})()`)
}
test('an import head rejects stale generic mutations and stale Add acknowledgements',async()=>{
 for(const operation of ['generic','add']){
  const {d,h}=await fresh();await h.add('original');const stale=environment(d);await stale.run('boot()')
  await replaceAt(h,'imported')
  if(operation==='generic')assert.equal(await stale.run("store[dkey(today)][0].text='stale';commitChange()"),false)
  else await assert.rejects(stale.add('stale add'))
  assert.equal((await cold(d)).run('store[dkey(today)][0].text'),'imported')
 }
})
test('stale import previews cannot clear a later acknowledged Add or generic checkpoint',async()=>{
 for(const operation of ['generic','add']){
  const {d,h}=await fresh();await h.add('original');const stale=environment(d);await stale.run('boot()')
  if(operation==='generic')await h.run("store[dkey(today)][0].text='new edit';commitChange()")
  else await h.add('new add')
  await assert.rejects(replaceAt(stale,'stale import'))
  const c=await cold(d);assert.equal(c.run('baseline'),h.run('baseline'))
 }
})
test('prepare CAS metadata is never nested into committed imports or undo snapshots',async()=>{
 const {h}=await fresh();await h.add()
 for(let i=0;i<8;i++){
  await replaceAt(h,'import '+i)
  assert.equal(await h.run('(async()=>Object.hasOwn(await getRestoreSlot(COMMIT_KEY),"expectedJournal"))()'),false)
 }
})
test('stale absent-library initialization checks the durable head before touching LS',async()=>{
 const d=disk(),stale=environment(d)
 await stale.run('(async()=>{await openJournal();adopt(readLibrary(initialRaw(dkey(today))),null);storageState="ready"})()')
 const owner=environment(d);assert.equal(await owner.run('boot()'),true);await owner.add('acknowledged elsewhere')
 assert.equal(await stale.run('persist()'),false)
 assert.equal(stale.memory.has(stale.run('LS_KEY')),false)
 assert.equal((await cold(d)).run('store[dkey(today)][0].text'),'acknowledged elsewhere')
})
// writeAdd 在 strict 交易提交前就寫入主庫。交易中止或程序在提交前終止時，主庫會比日誌多一筆。
async function addAhead(){
 const {d,h}=await fresh();await h.add('confirmed');h.fail(1)
 await assert.rejects(h.add('unconfirmed'));await h.idle()
 const c=disk();c.ls=new Map(h.memory);c.idb=clone(d.idb)
 return c
}
test('an Add that reached LS without its strict receipt stays writable after a cold boot',async()=>{
 const c=await addAhead(),raw=c.ls.values().next().value,x=environment(c)
 assert.equal(await x.run('boot()'),true)
 assert.equal(x.run('baseline'),raw,'the main library is never rewritten')
 assert.equal(await x.run('store[dkey(today)][0].done=true;commitChange()'),true)
 await x.add('next')
 const y=await cold(c)
 assert.deepEqual(clone(y.run('store[dkey(today)].map(n=>[n.text,n.done])')),[['confirmed',true],['unconfirmed',false],['next',false]])
})
test('the repaired receipt itself survives a second crash that loses the LS write',async()=>{
 const c=await addAhead(),older=new Map(c.ls),x=environment(c)
 assert.equal(await x.run('boot()'),true);await x.idle()
 const previous=JSON.parse(older.values().next().value);previous.store['2026-12-21'].pop();previous.uid--
 c.ls.set(x.run('LS_KEY'),JSON.stringify(previous))
 assert.equal((await cold(c)).run('baseline'),x.run('baseline'))
})
test('content that is not exactly one Add ahead is never claimed by the journal',async()=>{
 for(const alter of [v=>{v.store['2026-12-21'][0].text='changed elsewhere'},v=>{v.store['2026-12-21'].at(-1).done=true},v=>{v.noteTheme='paper'}]){
  const c=await addAhead(),key=c.ls.keys().next().value,value=JSON.parse(c.ls.get(key));alter(value)
  const raw=JSON.stringify(value);c.ls.set(key,raw)
  const count=c.idb.size,x=environment(c)
  assert.equal(await x.run('boot()'),true);assert.equal(x.run('baseline'),raw);assert.equal(c.idb.size,count)
  assert.equal(await x.run('store[dkey(today)][0].done=true;commitChange()'),false)
  assert.equal(x.memory.get(key),raw,'an unproven library is left untouched')
 }
})
// 隨機崩潰模型。IDB 只保留已完成的 strict 交易；LS 可能停在本程序寫過的任一版，也可能領先日誌。
// 每次冷開都要同時成立：內容等於最後確認版（或進行中的那一筆），而且仍可寫入。
function random(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const modelAdd=text=>`(async()=>{const old=baseline,detail={created:'2026-12-21T00:00:00.000Z',orig:dkey(today),key:crypto.randomUUID()},next=withNote(dkey(today),'${text}',snapshot(),detail),proposed=JSON.stringify(next);inflight=proposed;
 const receipt={before:await digest(old),after:await digest(proposed),day:dkey(today),text:'${text}',id:uid,detail};if(uid===1&&old===initialRaw(dkey(today)))receipt.seedDay=dkey(today);
 submitting=true;try{await writeAdd(receipt,old,proposed);adopt(next,proposed);pendingAdd=null;return true}catch(e){if(pendingAdd)storageState='unknown';else if(e.message==='changed')storageState='changed';return false}finally{submitting=false}})()`
const modelChange=code=>`(async()=>{${code};const p=JSON.stringify(snapshot());inflight=p;return p===baseline||commitChange()})()`
const modelReplace=source=>`(async()=>{${source};inflight=proposed;try{const data=await exclusiveRestore(()=>replaceVerified({before:baseline,proposed,data:readLibrary(proposed)}));if(!data)return false;adopt(data,proposed);return true}catch{return false}})()`
const modelOperations=[
 n=>['add',modelAdd('n'+n)],n=>['add',modelAdd('n'+n)],n=>['add',modelAdd('n'+n)],
 ()=>['done',modelChange("{const r=store[dkey(today)]?.[0];if(r)r.done=!r.done}")],
 n=>['edit',modelChange(`{const r=store[dkey(today)]?.at(-1);if(r)r.text='e${n}'}`)],
 ()=>['delete',modelChange("store[dkey(today)]?.shift()")],
 ()=>['theme',modelChange("noteTheme=noteTheme==='paper'?'green':'paper'")],
 ()=>['move',modelChange("{const n=store[dkey(today)]?.shift();if(n)(store['2026-12-25']??=[]).push(n)}")],
 n=>['routine',modelChange(`{const n=store[dkey(today)]?.[0];if(n&&!n.rid){routines.push({id:'r${n}',text:n.text,freq:'daily'});n.rid='r${n}'}}`)],
 ()=>['import',modelReplace("const d=structuredClone(snapshot());(d.store['2026-12-22']??=[]).push({id:d.uid,text:'import',done:false});d.uid++;const proposed=JSON.stringify(d)")],
 ()=>['undo',modelReplace("const s=await getRestoreSlot(COMMIT_KEY);if(!s)return true;const proposed=s.before")],
]
test('random crashes keep the acknowledged library and never leave it read-only',async()=>{
 for(let seed=1;seed<=160;seed++){
  const r=random(seed),log=['seed '+seed];let {d,h}=await fresh(),history,acknowledged
  const watch=()=>{const key=h.run('LS_KEY'),set=h.memory.set.bind(h.memory);history=[h.memory.get(key)??null];h.memory.set=(k,v)=>{if(k===key&&history.at(-1)!==v)history.push(v);return set(k,v)}}
  const settle=async()=>{
   const now=h.run('baseline');assert.ok(now===acknowledged||now===h.context.inflight,'content: '+log.join(' | '))
   assert.equal(await h.run(modelChange("noteTheme=noteTheme==='paper'?'green':'paper'")),true,'read-only: '+log.join(' | '))
   acknowledged=h.run('baseline')
  }
  acknowledged=h.run('baseline');watch()
  for(let step=0;step<12;step++){
   const [name,code]=modelOperations[Math.floor(r()*modelOperations.length)](step),fault=r()
   h.context.inflight=null
   if(fault<.15)h.fail(1+Math.floor(r()*2));else if(fault<.2)h.context.failLS=true
   const crash=r()<.35?Math.floor(r()*70):-1
   let done=false,result
   const running=Promise.resolve(h.run(code)).then(v=>{done=true;result=v})
   if(crash<0)await running;else for(let i=0;i<crash&&!done;i++)await tick()
   if(done&&result===true){acknowledged=h.run('baseline');h.context.inflight=null}
   if(crash>=0){
    const next=disk(),saved=history[r()<.4?history.length-1:Math.floor(r()*history.length)],inflight=h.context.inflight
    log.push(name+' crash@'+crash);next.idb=clone(d.idb);if(saved!==null)next.ls.set(h.run('LS_KEY'),saved)
    await running;d=next;h=environment(d);h.context.inflight=inflight
    assert.equal(await h.run('boot()'),true,'blocked: '+log.join(' | '));await settle();watch();continue
   }
   h.fail(0);h.context.failLS=false;log.push(name+(result===true?'':' failed'))
   if(result!==true){
    h.run('pendingMutation=null')
    if(h.run("storageState!=='ready'||!!pendingAdd"))assert.equal(await h.run('boot()'),true,'blocked: '+log.join(' | '))
    await settle()
   }
  }
 }
})
test('a library from a version without a journal is protected from its first boot',async()=>{
 const d=disk(),old={v:1,uid:3,store:{'2026-12-21':[{id:1,text:'existing',done:false},{id:2,text:'second',done:true}]},routines:[],themePref:null,noteTheme:'green',hintShown:true,lastRollAsk:null}
 const probe=environment(d),key=probe.run('LS_KEY'),raw=JSON.stringify(old);d.ls.set(key,raw)
 const h=await cold(d);assert.equal(h.memory.get(key),raw,'the library itself is untouched');await h.add('only an Add')
 const head=h.run('baseline');d.ls.clear();const x=environment(d);assert.equal(await x.run('boot()'),false);assert.equal(x.run('storageState'),'missing')
 assert.equal(await x.run('findCopy()'),head)
})
// 主庫與日誌末端都有效卻無法銜接，例如降版寫入後再升級。
async function diverged(){
 const {d,h}=await fresh();await h.add('protected');await h.run('store[dkey(today)][0].done=true;commitChange()');await h.add('protected later')
 const key=h.run('LS_KEY'),copy=h.run('baseline'),value=JSON.parse(copy)
 value.store={'2026-12-20':[{id:7,text:'written by another version',done:false}]};value.uid=8
 const raw=JSON.stringify(value);d.ls=new Map([[key,raw]]);return {d,key,raw,copy}
}
test('two unrelated valid libraries stay readable and untouched until the owner chooses',async()=>{
 const {d,key,raw,copy}=await diverged(),before=clone(d.idb),x=await cold(d)
 assert.equal(x.run('baseline'),raw);assert.equal(x.run('divergence.copy'),copy,'Adds after the checkpoint are replayed')
 assert.equal(await x.run("noteTheme='paper';commitChange()"),false);await assert.rejects(replaceAt2(x))
 assert.equal(x.memory.get(key),raw);assert.deepEqual(clone(d.idb),before)
})
async function replaceAt2(h){return h.run("(async()=>{const data=structuredClone(readLibrary(baseline));data.noteTheme='paper';const r=await replaceVerified({before:baseline,proposed:JSON.stringify(data),data});if(!r)throw Error('blocked')})()")}
for(const useCopy of [false,true])test('choosing '+(useCopy?'the protected copy':'the screen')+' is writable, reversible and survives a stale LS',async()=>{
 const {d,key,raw,copy}=await diverged(),x=await cold(d),chosen=useCopy?copy:raw,other=useCopy?raw:copy
 assert.equal(await x.run(`settleDivergence(${useCopy})`),true);assert.equal(x.memory.get(key),chosen)
 assert.equal(await x.run('(async()=>(await getRestoreSlot(COMMIT_KEY)).before)()'),other)
 const y=await cold(d);assert.equal(y.run('baseline'),chosen);assert.equal(y.run('divergence'),null)
 assert.equal(await y.run("noteTheme='paper';commitChange()"),true)
})
test('an interrupted choice never loses either library',async()=>{
 for(const useCopy of [false,true])for(const flushed of [false,true])for(let steps=0;steps<60;steps+=3){
  const {d,key,raw,copy}=await diverged(),x=environment(d);await x.run('boot()')
  let done=false;const running=x.run(`settleDivergence(${useCopy})`).then(()=>done=true)
  for(let i=0;i<steps&&!done;i++)await tick()
  const next=disk();next.idb=clone(d.idb);next.ls.set(key,flushed?x.memory.get(key):raw);await running
  const y=await cold(next),now=y.run('baseline'),kept=[now,y.run('divergence&&divergence.copy'),await y.run('(async()=>(await getRestoreSlot(COMMIT_KEY))?.before)()')]
  assert.ok(kept.includes(raw)&&kept.includes(copy),`lost a library: copy=${useCopy} flushed=${flushed} step=${steps}`)
 }
})
test('a failed choice leaves both libraries to choose from again',async()=>{
 for(const n of [1,2]){
  const {d,raw,copy}=await diverged(),x=await cold(d);x.fail(n);assert.equal(await x.run('settleDivergence(true)'),false)
  const y=await cold(d);assert.equal(y.run('baseline'),raw);assert.equal(y.run('divergence.copy'),copy)
 }
})
test('a missing or unreadable library is rebuilt only on request, and unreadable bytes are kept first',async()=>{
 for(const live of [null,'{"v":2']){
  const seeded=disk(),old={v:1,uid:2,store:{'2026-12-21':[{id:1,text:'existing',done:false}]},routines:[],themePref:null,noteTheme:'green',hintShown:true,lastRollAsk:null}
  const h=environment(seeded),key=h.run('LS_KEY');seeded.ls.set(key,JSON.stringify(old));const o=await cold(seeded)
  assert.equal(await o.run('store[dkey(today)][0].done=true;commitChange()'),true);await o.add('after');const head=o.run('baseline')
  if(live===null)seeded.ls.clear();else seeded.ls.set(key,live)
  const x=environment(seeded);assert.equal(await x.run('boot()'),false);assert.equal(x.memory.get(key)??null,live,'nothing is replaced on its own')
  const kept=[];x.context.damagedCopy=async v=>{kept.push(v)}
  assert.equal(await x.run('(async()=>rebuildFromCopy(await findCopy()))()'),true)
  assert.equal(x.run('baseline'),head);assert.deepEqual(kept,live===null?[]:[live])
  assert.equal(await x.run("noteTheme='paper';commitChange()"),true)
 }
})
