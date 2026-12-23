from chrome_common import *
core=sys.argv[1];seeds=int(sys.argv[2]);steps=int(sys.argv[3]);start=int(sys.argv[4]) if len(sys.argv)>4 else 1
JS=r"""async([seed,steps])=>{
 let a=seed>>>0;const r=()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
 const pick=x=>x[Math.floor(r()*x.length)],log=[],sleep=ms=>new Promise(k=>setTimeout(k,ms));
 const idle=async()=>{for(let i=0;i<400;i++){await sleep(0);if(!submitting&&!restoreBusy)return}throw Error('never idle')};
 const q=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
 const close=async()=>{for(let i=0;i<4&&sheetOpen;i++){closeSheet();await sleep(0)}};
 const ops={
  add:async()=>{input.value='n'+Math.floor(r()*1e6);input.dispatchEvent(new Event('input'));q('#addBtn').click()},
  toggle:async()=>{pick(all('.check'))?.click()},
  go:async()=>{gotoDate(addDays(today,Math.floor(r()*13)-6),false)},
  edit:async()=>{const n=pick(peek(current));if(!n)return;openEditSheet(n.id);q('#editTa').value='改'+Math.floor(r()*999);q('#editTa').dispatchEvent(new Event('input'));q('#editSave').click()},
  freq:async()=>{const n=pick(peek(current));if(!n)return;openEditSheet(n.id);q('#freqOpen').click();const c=pick(['none','daily','week']);log.push(c);
    if(c==='none')q('#freqNone').click();else if(c==='daily')q('#freqDaily').click();else{const w=all('[data-week]');pick(w).click();pick(w).click()}
    if(q('#freqApply').disabled){q('#freqCancel').click()}else q('#freqApply').click();q('#editSave').click()},
  day:async()=>{const n=pick(peek(current));if(!n)return;openEditSheet(n.id);q('#editDay').value=dkey(addDays(today,Math.floor(r()*13)-6));q('#editSave').click()},
  move:async()=>{const n=pick(peek(current));if(!n)return;moveNote(n.id,addDays(today,Math.floor(r()*13)-6))},
  del:async()=>{const n=pick(peek(current));if(!n)return;deleteNote(n.id)},
  undo:async()=>{if(toastAction)q('#toastBtn').click()},
  unskip:async()=>{pick(all('.undoSkip'))?.click()},
  fact:async()=>{const n=pick(peek(current));if(!n)return;openEditSheet(n.id);q('#kind').value=pick(['','buy','visit']);q('#buyDay').value=dkey(addDays(today,-1));q('#amount').value=pick(['','100','x']);q('#visitAt').value='2026-12-20T10:00';q('#editSave').click()},
  remind:async()=>{const n=pick(peek(current));if(!n)return;openEditSheet(n.id);q('#rem104').value=pick(['2026-12-19T10:00','','2026-12-01T10:00']);q('#rem104').oninput();q('#private104').checked=r()<.5;q('#editSave').click()},
  batch:async()=>{organize(false);const b=all('.pick104 input');if(!b.length)return;b.forEach(c=>{c.checked=r()<.5});b[0].onchange();const act=pick(['up','down','mark','move','remove']);log.push(act);q('#'+act).click();await sleep(0);q('#yes104')?.click()},
  roll:async()=>{organize(true);const b=all('.pick104 input');if(!b.length)return;b.forEach(c=>{c.checked=r()<.6});b[0].onchange();const act=pick(['rollGo','park104']);log.push(act);q('#'+act).click()},
  drag:async()=>{const c=pick(all('#list .note-card'));if(!c)return;startDrag(c,10,10,1);const list=q('#list');list.insertBefore(c,pick([...list.children])||null);dragCtx.moved=true;endDrag(null,false)},
  zoom:async()=>{await enterZoom();exitZoom(addDays(today,Math.floor(r()*7)-3))},
  tomorrow:async()=>{today.setTime(+addDays(today,1));renderDay(0)},
  noop:async()=>{}
 };
 const names=Object.keys(ops).filter(x=>x!=='noop');
 for(let i=0;i<steps;i++){
  const name=pick(names.concat(['add','freq','move','toggle','go','undo','undo']));log.push(name);
  try{await ops[name]();await idle();await idle()}catch(e){return {seed,i,why:'throw '+e.message,log:log.slice(-14)}}
  const inv=()=>{
   if(storageState!=='ready')return 'state '+storageState+' '+q('#saveMessage').textContent;
   if(pendingMutation)return 'pendingMutation';if(pendingAdd)return 'pendingAdd';
   if(baseline!==localStorage.getItem(LS_KEY))return 'baseline!=LS';
   if(JSON.stringify(snapshot())!==baseline)return 'memory diverged from saved library';
   try{if(JSON.stringify(asLibrary(parseBackup(JSON.stringify(buildExport(readLibrary(baseline),new Date().toISOString())))))!==baseline)return 'export mismatch'}catch(e){return 'export rejected: '+e.message}
   const seen=new Set();for(const [d,rows] of Object.entries(store))for(const n of rows){if(n.rid){const k=d+n.rid;if(seen.has(k))return 'duplicate occurrence '+d;seen.add(k)}}
  };
  const bad=inv();if(bad)return {seed,i,why:bad,log:log.slice(-16),rules:JSON.stringify(routines).slice(0,600)};
  if(sheetOpen&&!['fact','remind','day','batch','roll','edit','freq'].includes(name))return {seed,i,why:'sheet left open after '+name,log:log.slice(-6)};
  await close();
 }
 return {stats:[Object.values(store).flat().length,routines.length,routines.reduce((n,x)=>n+(x.skips?.length||0),0),routines.reduce((n,x)=>n+(x.movedDays?.length||0),0),routines.filter(x=>x.until).length,Object.values(store).flat().filter(n=>n.detail?.fact).length]}}"""
with sync_playwright() as pw,tempfile.TemporaryDirectory(prefix='no-monkey-') as prof:
    L=Lab(pw,core,prof);L.boot();L.p.set_default_timeout(120000);bad={}
    for s in range(start,start+seeds):
        L.p.evaluate("()=>{localStorage.clear()}")
        L.p.goto('about:blank');L.p.goto(ORIGIN)
        L.p.evaluate("(async()=>{await noteOnceReady;const del=n=>new Promise(k=>{const r=indexedDB.deleteDatabase(n);r.onsuccess=r.onerror=r.onblocked=()=>k()});journal?.close();journal=null;await del(LS_KEY+'.add-recovery');await del(alertKey);localStorage.clear()})()")
        L.p.goto('about:blank');L.p.goto(ORIGIN);assert L.p.evaluate('window.noteOnceReady')
        n=len(L.errors);r=L.p.evaluate(JS,[s,steps])
        if len(L.errors)>n:r=r or {'seed':s,'why':'pageerror'};r['err']=L.errors[n:][:2]
        if r and 'stats' in r:
            tot=[a+b for a,b in zip(globals().get('tot',[0]*6),r['stats'])];r=None
        if r:bad.setdefault(r['why'][:60],[]).append(r)
    print('sum notes,rules,skips,moved,until,facts',tot);print('seeds',seeds,'steps',steps,'bad',sum(map(len,bad.values())))
    for k,v in bad.items():print('*',k,len(v));print('   ',json.dumps(v[0],ensure_ascii=False)[:1100])
    L.close()
