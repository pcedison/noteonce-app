"""Chromium runs the exact embedded HTML with a stubbed postMessage peer.
A JS mock replaces Expo native file operations, not a physical OS test.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys,hashlib
base=Path(__file__).resolve().parents[1]
out=base/'evidence'/'webview'
out.mkdir(exist_ok=True,parents=True)
embed=json.loads((base/'src/r105.json').read_text())
html=embed['html'].encode()
assert hashlib.sha256(html).hexdigest()==embed['sha256']
origin='https://noteonce-r110-device.invalid/'
from fixture import hook
report=dict(scope='Chromium touch / stub Expo files / real embedded content & transport. No physical phone.',sha256=embed['sha256'],cases=[])
with sync_playwright() as pl:
 b=pl.chromium.launch(executable_path=sys.argv[1],args=['--disable-gpu','--disable-background-networking'])
 report['browser']=b.version
 for width,height in [(402,728),(360,676),(320,536)]:
  c=b.new_context(viewport=dict(width=width,height=height),timezone_id='Asia/Taipei',locale='zh-TW',has_touch=True,is_mobile=True,service_workers='block')
  p=c.new_page();p.set_default_timeout(4700)
  item=dict(width=width,height=height,errors=[],network=[],checks=[]);report['cases'].append(item)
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
   for i in range(100):
    if e(code):return
    p.wait_for_timeout(40)
   raise RuntimeError(code)
  def screenshot(label):
   p.wait_for_timeout(380)
   geo=e("()=>{const x=document.querySelector('#screen');return [x.scrollLeft,x.scrollTop]}")
   item.setdefault('offsets',{})[label]=geo
   p.screenshot(path=out/f'{width}-{label}.png')
   if label!='error':assert geo==[0,0],(label,geo)
  def tap(name):
   q=p.locator('#'+name)
   q.wait_for(state='visible')
   p.wait_for_timeout(345)
   q.tap()
  def raw():return e('localStorage.getItem(LS_KEY)')
  def count():return e('Object.values(store).flat().length')
  def restored():awaitjs("!restoreBusy && !sheetOpen && !!document.querySelector('#restoreSuccess')")
  def waitReady():awaitjs("test.events.some(e=>e.event==='ready')")
  try:
   p.goto(origin);waitReady()
   check(count()==2 and e("LS_KEY==='noteonce.r110.expo.device.20261220'"),'new isolated profile')
   p.fill('#noteInput','未送出的草稿')
   for flag in ['composing','sheetOpen','restoreBusy','submitting','inMonth','inZoom']:
    e(f"{flag}=true;window.r105Route('2026-12-10',41);{flag}=false")
    check(e("test.events.at(-1).result==='blocked'&&dkey(current)==='2026-12-17'&&input.value==='未送出的草稿'"),'route blocked '+flag)
   e("r105Route('2026-12-10',42)")
   check(e("test.events.at(-1).token===42&&test.events.at(-1).result==='opened'&&dkey(current)==='2026-12-10'"),'route confirmed')
   e("r105Route('2026-12-17',43)")
   check(e("input.value==='未送出的草稿'"),'route preserves draft')
   p.fill('#noteInput','')
   tap('tryBackup');tap('exampleBtn');screenshot('preview')
   check(e('pendingImport.count===3&&pendingImport.data.routines.length===1'),'fixture preview 3 notes, 1 rule')
   tap('importGo');restored();first=raw()
   check(e('peek(today)[2].text.length===5001&&peek(today)[2].text.endsWith("🌿")'),'5001 intact')
   tap('tryBackup');tap('exportBtn');awaitjs('test.writeCount===1&&!test.busy')
   awaitjs("document.querySelector('#exportStatus').textContent.includes('已核對')")
   check(e('test.saved.length>5001'),'export via file adapter')
   screenshot('export')
   e('r105Reopen(1)');awaitjs("test.events.at(-1).event==='blocked'")
   check(raw()==first,'blocked reload while sheet open')
   tap('dataBack');p.wait_for_timeout(380)
   p.fill('#noteInput','只在本機');tap('addBtn');awaitjs("!submitting&&!input.value")
   four=raw();check(count()==4,'add a fourth item')
   tap('tryBackup');e('test.cancel=true');tap('importBtn')
   awaitjs('test.readCount===1&&!test.busy')
   check(raw()==four and not e('!!pendingImport'),'cancel file selection')
   e('test.cancel=false;test.bad=true');tap('importBtn')
   awaitjs("!!document.querySelector('#restoreError')")
   check(raw()==four and count()==4 and e("test.events.at(-1).event==='io-error'"),'invalid UTF-8 denied')
   tap('errorBack');e('test.bad=false');tap('tryBackup');tap('importBtn')
   tap('importCancel');check(raw()==four,'cancel preview')
   tap('armTest');tap('tryBackup');tap('importBtn');tap('importGo')
   awaitjs("!restoreBusy && !!document.querySelector('#restoreError')")
   check(raw()==four and count()==4,'simulated restore failure preserved four')
   screenshot('rollback')
   tap('retryFile');tap('importGo');restored()
   check(raw()==first and count()==3,'successful retry exact bytes')
   screenshot('restored')
   e('r105Reopen(1)');awaitjs("test.events.at(-1).event==='reopen'")
   old=e('test.events.at(-1)');item['beforeReload']=old;item['transport']=e('test.wire')
   p.reload();waitReady()
   new=e('test.events.at(-1)');item['afterReload']=new
   check(raw()==first and old['hash']==new['hash'] and new['count']==3 and new['rules']==1,'reload checkpoint')
   tap('tryBackup');tap('undoRestore');tap('importGo');restored()
   check(raw()==four and count()==4,'undo restored fourth item')
   check(e("['noteonce.v1','noteonce.r102.sandbox.20261217','noteonce.r102.expo.device.20261217','noteonce.r101.expo.device.20261217','noteonce.r105.sandbox.20261219','noteonce.r105.expo.device.20261219','noteonce.r110.sandbox.20261220'].every(k=>localStorage.getItem(k)==='protected-marker')"),'other keys preserved')
   check(not item['errors'] and not item['network'],'no external or script errors')
   item['status']='PASS';print(width,'PASS',len(item['checks']),flush=True)
  except Exception as ex:
   print(width,'FAIL',str(ex)[:200],flush=True)
   screenshot('error')
   raise
  finally:
   c.close()
   (out/'results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
 b.close()
