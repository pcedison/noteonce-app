from smoke import *
from tempfile import TemporaryDirectory
from process_check import checked_browser_pid
import example,os,signal
result=dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),tests=[],perf=[])
def save():
 Path('proof/resilience.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
def check(name,x):
 assert x,name
 result['tests'].append(name);print(name,flush=True);save()
def page(profile):
 global c,p,e
 c=pl.chromium.launch_persistent_context(profile,timezone_id='Asia/Taipei',viewport={'width':393,'height':852},has_touch=True)
 c.set_offline(True);p=c.pages[0];p.clock.set_fixed_time('2026-12-17T01:41:00Z')
 p.set_default_timeout(4800);p.goto(src.as_uri());e=p.evaluate;assert e('window.noteOnceReady')
def kill():
 pid=checked_browser_pid(c.browser.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo'],profile)
 print('SIGKILL verified isolated Chromium pid',pid,flush=True)
 os.kill(pid,signal.SIGKILL);time.sleep(.4)
 try:c.close()
 except Exception:pass
def add(v):
 p.fill('#noteInput',v);p.tap('#addBtn')
 for i in range(100):
  if e('!submitting&&!input.value'):return
  p.wait_for_timeout(50)
 raise AssertionError('commit')
with sync_playwright() as pl,TemporaryDirectory() as profile:
 page(profile);add('舊甲');add('舊乙');o=e('baseline')
 example.fail_next_save(p);p.fill('#noteInput','記得寄文件');p.tap('#addBtn');p.wait_for_timeout(380)
 check('Q03 retained',e('baseline')==o and e("input.value==='記得寄文件'&&!submitting&&!document.querySelector('#retrySave').hidden"))
 p.tap('#retrySave')
 for _ in range(100):
  if e("!submitting&&!input.value"):break
  p.wait_for_timeout(25)
 s=e('baseline');check('Q03 once',e('peek(today).length===3'));kill();page(profile)
 check('Q03 SIGKILL and restart',e('baseline')==s and e("peek(today).filter(n=>n.text==='記得寄文件').length===1"))
 e("openDataSheet()");example.choose(p);p.tap('#importGo');p.locator('#restoreSuccess').wait_for()
 check('Q35 closed sheet is out of reach after a restore',e("document.querySelector('#sheet').inert&&!document.querySelector('#dayView').inert"));t=e('baseline');kill();page(profile)
 check('Q20 SIGKILL after restore',e('baseline')==t)
 e('openDataSheet()');p.tap('#undoRestore');p.tap('#importGo');p.locator('#restoreSuccess').wait_for()
 check('Q20 exact undo after crash',e('baseline')==s)
 for label,code in [('read',"Storage.prototype.getItem=function(){throw new DOMException('denied','SecurityError')}"),('delay',"""const real=indexedDB.open.bind(indexedDB);indexedDB.open=function(...a){const q=real(...a),out={};q.onsuccess=()=>{out.result=q.result;setTimeout(()=>out.onsuccess(),650)};return out}""")]:
  z=c.new_page();z.add_init_script(code);z.goto(src.as_uri())
  if label=='read':
   z.evaluate('window.noteOnceReady');check('Q14 refused read',z.evaluate("storageState==='read'&&!!document.querySelector('#saveMessage').innerText"))
  else:
   z.fill('#noteInput','讀取中');check('Q14 delayed load',z.evaluate('window.noteOnceReady') and z.evaluate("input.value==='讀取中' && peek(today).length===3"))
  z.close();assert e('localStorage[LS_KEY]')==s
 e("previewBackup(asLibrary(parseBackup(JSON.stringify(buildExport(snapshot(),new Date().toISOString())))))")
 check('Q19 same file',e("pendingImport.before===pendingImport.proposed"));e("closeSheet()")
 e("window.m=structuredClone(snapshot());m.store[dkey(today)][0].text='衝突';previewBackup(m)");p.tap('#merge104')
 check('Q19 conflict no mutation',e("baseline") == s and '衝突' in p.inner_text('#merge104'));e('closeSheet()')
 e("window.m=structuredClone(snapshot());m.store={};m.uid=1;previewBackup(m)");p.tap('#importGo');p.locator('#restoreSuccess').wait_for()
 p.evaluate('v=>previewBackup(JSON.parse(v))',s);p.tap('#merge104');p.tap('#importGo');p.locator('#restoreSuccess').wait_for()
 check('Q19 empty merge',e('peek(today).length===3'))
 for n in (10000,50000):
  perf=p.evaluate("""n=>{const rows={};for(let i=0;i<n;i++){
    const d=addDaysKey('2026-12-17',-i%1000);
    (rows[d]??=[]).push({id:i+1,text:i%137===0?'測試茶葉':'記事',done:!1})
   }
   store=rows;uid=n+1;search104();
   const q=document.querySelector('#query104'),times=[];let total=0
   for(let i=0;i<9;i++){q.value='測試茶葉';let start=performance.now();q.oninput();total=parseInt(document.querySelector('#hits104 p').innerText);times.push(performance.now()-start);q.value='';q.oninput()}
   store['2026-12-17'][0].text='改字';q.value='測試茶葉';q.oninput();return {n,total,after:parseInt(document.querySelector('#hits104 p').innerText),times,heap:performance.memory?.usedJSHeapSize}}""",n)
  perf["heapCDP"]=c.new_cdp_session(p).send("Runtime.getHeapUsage")
  result['perf'].append(perf);check('Q39 query in memory '+str(n),perf['total']==(n+136)//137 and perf['after']==perf['total']-1)
 c.close()
