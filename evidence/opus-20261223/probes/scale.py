from chrome_common import *
core=sys.argv[1]
JS="""async([notes,muts,every])=>{
 const pad=n=>String(n).padStart(2,'0');
 const s=structuredClone(snapshot());s.store={};s.uid=1;
 for(let i=0;i<notes;i++){const d=new Date(2024,0,1+(i%700));const k=dkey(d);(s.store[k]??=[]).push({id:s.uid++,text:'虛構記事 '+i+'　記得買牛奶和寄文件',done:i%3===0,detail:{created:'2026-12-17T01:41:00.000Z',orig:k,key:crypto.randomUUID()}})}
 (s.store[dkey(today)]??=[]).push({id:s.uid++,text:'今天',done:false});
 const proposed=JSON.stringify(s);
 const data=await exclusiveRestore(()=>replaceVerified({before:baseline,proposed,data:readLibrary(proposed)}));adopt(data,proposed);
 const out=[];let t=[];
 for(let i=1;i<=muts;i++){const a=performance.now();peek(today)[0].text='改 '+i;if(!await commitChange())throw Error(storageState);t.push(performance.now()-a);
  if(i%every===0){const m=await getRestoreSlot(MUTATION_KEY);t.sort((x,y)=>x-y);out.push({i,roots:m.roots.length,rootsKB:Math.round(JSON.stringify(m.roots).length/1024),libKB:Math.round(proposed.length/1024),p50:+t[t.length>>1].toFixed(1),p95:+t[Math.floor(t.length*.95)].toFixed(1)});t=[]}}
 return out}"""
with sync_playwright() as pw:
    for notes,muts,every in ((1000,60,60),(5000,60,60),(10000,30,30)):
        with tempfile.TemporaryDirectory(prefix='no-h5-') as prof:
            L=Lab(pw,core,prof);L.boot();L.p.set_default_timeout(500000)
            print(notes,'notes');[print('  ',x) for x in L.p.evaluate(JS,[notes,muts,every])]
            ts=[]
            for _ in range(5):
                t=time.time();L.p.reload();L.p.evaluate('window.noteOnceReady');ts.append(time.time()-t)
            print('   boot median s',round(sorted(ts)[2],3));L.close()
