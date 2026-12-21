"""Exact embedded HTML, touch events, same-origin session and mock file bridge.
Use a synthetic test clock and isolated settings. Does not model native keys or OS.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys,hashlib
from fixture import hook
base=Path(__file__).resolve().parents[1]
out=base/'evidence'/'device'
out.mkdir(exist_ok=True,parents=True)
embed=json.loads((base/'src/r105.json').read_text())
html=embed['html'].encode()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(html)==embed['sha256']
origin='https://noteonce-r110-device.invalid/'
report=dict(scope='Chromium, touch & mock postMessage. No real device. Synthetic dates and notes.',sha256=embed['sha256'],cases=[])
with sync_playwright() as pl:
 b=pl.chromium.launch(executable_path=sys.argv[1],args=['--disable-gpu','--disable-background-networking'])
 report['browser']=b.version
 for width,height in [(320,536),(360,676),(402,728)]:
  c=b.new_context(viewport=dict(width=width,height=height),timezone_id='Asia/Taipei',locale='zh-TW',has_touch=True,is_mobile=True,service_workers='block')
  p=c.new_page();p.set_default_timeout(5500)
  item=dict(width=width,height=height,errors=[],network=[],checks=[],receipts=[],offsets={});report['cases'].append(item)
  def intercept(r):
   if r.request.url==origin:r.fulfill(content_type='text/html',body=html)
   else:item['network'].append(r.request.url);r.abort()
  c.route('**/*',intercept)
  p.on('pageerror',lambda err:item['errors'].append(str(err)))
  p.clock.set_fixed_time('2026-12-17T01:41:00Z')
  p.add_init_script(hook)
  e=p.evaluate
  def check(ok,label):
   assert ok,label
   item['checks'].append(label)
  def awaitjs(code):
   for i in range(150):
    if e(code):return
    p.wait_for_timeout(40)
   raise RuntimeError(code)
  def screenshot(label):
   p.wait_for_timeout(395)
   geo=e("()=>{const x=document.querySelector('#screen');return [x.scrollLeft,x.scrollTop]}")
   item['offsets'][label]=geo
   p.screenshot(path=out/f'{width}-{label}.png')
   if label!='error':assert geo==[0,0],(label,geo)
  def tap(selector):
   q=p.locator(selector)
   q.wait_for(state='visible');p.wait_for_timeout(385);q.tap()
   # Generic mutations now acknowledge only after strict transaction completion.
   # Observe that boundary; synchronous store readback is deliberately the old view.
   awaitjs('!submitting && !restoreBusy')
  def raw():return e('localStorage.getItem(LS_KEY)')
  def count():return e('Object.values(store).flat().length')
  def total():return sum(map(len,json.loads(raw())['store'].values()))
  def ready():awaitjs("test.events.some(e=>e.event==='ready')")
  def review(token,action,expect):
   e(f'r105{action}({token})')
   awaitjs(f"test.events.at(-1)?.token==={token}")
   r=e('test.events.at(-1)')
   item['receipts'].append(r)
   assert r['event']==expect,(expect,r)
   if expect!='blocked':
    assert r['hash']==sha(raw().encode()) and r['count']==count()==total()
    assert set(r)=={'v','event','token','hash','count','rules','draft'}
   return r
  def rows():return e("peek(today).filter(n=>n.rid).map(n=>n.id)")
  def stored(txt):return [x for a in json.loads(raw())['store'].values() for x in a if x['text']==txt]
  def undoable():
   tap('.note-card[data-id="2"] .note-text');tap('#editDel')
   awaitjs("document.querySelector('#toast').classList.contains('show')")
   assert rows()==[]
  def reload():p.reload();ready()
  def restore():
   tap('#tryBackup');tap('#importBtn');tap('#importGo')
   awaitjs("!restoreBusy && !sheetOpen && !!document.querySelector('#restoreSuccess')")
  try:
   p.goto(origin);ready()
   original=raw();check(count()==2,'two starter rows')
   tap('#armSave')
   txt='記得寄文件'
   p.fill('#noteInput',txt)
   tap('#addBtn')
   awaitjs('!submitting&&!document.querySelector("#retrySave").hidden')
   check(raw()==original and e('input.value')==txt and count()==2,'write failure leaves draft and original bytes')
   screenshot('failed')
   check(review(1,'Review','review')['draft'],'native review sees draft')
   review(2,'Reopen','blocked')
   check(raw()==original and e('input.value')==txt,'reopen rejected during failed draft')
   tap('#retrySave')
   awaitjs('!submitting && !input.value')
   check(count()==3 and len(stored(txt))==1 and not p.locator('#retrySave').is_visible(),'one retry tap writes once and hides button')
   snapshot=raw();r=review(3,'Review','review')
   check(not r['draft'] and r['count']==3,'saved data hash matches reported count')
   review(4,'Reopen','reopen');reload()
   check(raw()==snapshot and len(stored(txt))==1 and e('test.events.at(-1).hash')==r['hash'],'same-origin reload retains exactly one submitted note')
   screenshot('reopened')
   tap('.note-card[data-id="2"] .note-text');tap('#freqOpen');tap('#freqDaily');tap('#freqApply');tap('#editSave')
   check(rows()==[2],'activate daily routine')
   undoable();tap('#toastBtn');check(rows()==[2],'delete then undo yields one instance')
   reload();check(rows()==[2],'undo survives reload')
   undoable();reload();check(rows()==[] and count()==2,'repeat delete stays absent after reloading')
   screenshot('absent')
   tap('#tryBackup');tap('#exportBtn')
   awaitjs("test.writeCount===1&&!test.busy&&document.querySelector('#exportStatus').textContent.includes('已核對')")
   item['backupFormat']=e("JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(test.saved),ch=>ch.charCodeAt(0)))).format")
   deleted=raw()
   tap('#dataBack');p.wait_for_timeout(395);p.fill('#noteInput','不在備份的項目');tap('#addBtn')
   awaitjs('!submitting && !input.value');check(count()==3,'intervening add still works')
   restore()
   check(raw()==deleted and rows()==[] and total()==2,'restored backup preserves daily exclusion')
   reload()
   check(rows()==[] and count()==2 and review(5,'Review','review')['rules']==1,'restored exclusion survives reopen')
   tap('#list .undoSkip');check(rows()==[2] and count()==3,'restored skip can recover original item from day page')
   reload();check(rows()==[2] and count()==3,'recovered item persists without duplicate')
   p.clock.set_fixed_time('2026-12-18T01:41:00Z');reload()
   check(len(rows())==1 and e("dkey(today)==='2026-12-18'"),'next day has exactly one routine item')
   # A fresh browser context for the yesterday-only fixture. Nothing from the
   # previous suite is overwritten or removed, including any recovery ledger.
   c.close()
   c=b.new_context(viewport=dict(width=width,height=height),timezone_id='Asia/Taipei',locale='zh-TW',has_touch=True,is_mobile=True,service_workers='block')
   p=c.new_page();p.set_default_timeout(5500);e=p.evaluate
   c.route('**/*',intercept)
   p.on('pageerror',lambda err:item['errors'].append(str(err)))
   p.clock.set_fixed_time('2026-12-20T01:41:00Z')
   p.add_init_script(hook+""";(() => {
    const k='noteonce.r110.expo.device.20261220';
    if(localStorage.getItem(k)===null)localStorage.setItem(k,JSON.stringify({v:1,uid:2,store:{'2026-12-19':[{id:1,text:'昨天完成',done:true}]},routines:[],themePref:null,noteTheme:'green',hintShown:true,lastRollAsk:null}))
   })();""")
   p.goto(origin);ready()
   def todayEmpty():
    return e("dkey(today)==='2026-12-20'&&peek(today).length===0") and (not p.locator('#streakLine').is_visible() or '今天有完成' not in p.locator('#streakLine').inner_text())
   check(todayEmpty(),'empty day does not claim a completion today')
   screenshot('empty')
   tap('#tryBackup');tap('#exportBtn')
   awaitjs("test.writeCount===1&&!test.busy&&document.querySelector('#exportStatus').textContent.includes('已核對')")
   tap('#dataBack');p.wait_for_timeout(395);p.fill('#noteInput','臨時記事');tap('#addBtn');awaitjs('!submitting&&!input.value')
   check(count()==2,'empty day accepts new draft and commits')
   restore();reload()
   check(todayEmpty() and count()==1,'empty day stays empty after restore and reload')
   check(not item['errors'] and not item['network'],'no errors or online calls')
   item['status']='PASS';print(width,'PASS',len(item['checks']),flush=True)
  except Exception as ex:
   print(width,'FAIL',str(ex)[:250],flush=True)
   screenshot('error')
   raise
  finally:
   c.close()
   (out/'results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
 b.close()
