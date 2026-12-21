"""Only kill our own disposable test browser after explicit acknowledgment."""
import json, time, os, signal, tempfile, sys, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,'R1-05/regression')
from process_check import checked_browser_pid
source=Path(sys.argv[1]).resolve()
origin='https://noteonce-r110-device.invalid/'
html=json.loads(source.read_text())['html']
print(json.dumps(dict(scope='offline Chromium embedded HTML only',sha=hashlib.sha256(html.encode()).hexdigest())))
def boot():
 c=pl.chromium.launch_persistent_context(profile,offline=True,service_workers='block',timezone_id='Asia/Taipei')
 p=c.pages[0]
 p.route('**/*',lambda r:r.fulfill(body=html,content_type='text/html') if r.request.url==origin else r.abort())
 p.add_init_script("window.ReactNativeWebView={postMessage:()=>{}}")
 p.goto(origin)
 assert p.evaluate('window.noteOnceReady')
 return c,p
with sync_playwright() as pl:
 for n in range(40):
  with tempfile.TemporaryDirectory(prefix="noteonce-cold-") as profile:
   c,p=boot()
   assert p.evaluate('!previousAvailable&&Object.keys(store).length===0')
   p.fill('#noteInput','虛構測試'+str(n))
   p.click('#addBtn')
   deadline=time.monotonic()+6
   while not p.evaluate('!submitting&&!pendingAdd&&!input.value'):
    assert time.monotonic()<deadline
   if n%2:p.locator('.check').first.click()
   while True:
    raw=p.evaluate('!submitting&&!pendingAdd&&!pendingMutation&&storageState==="ready"&&baseline')
    if raw: break
    assert time.monotonic()<deadline
   ack=time.monotonic()
   pid=checked_browser_pid(c.browser.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo'],profile)
   delay=(time.monotonic()-ack)*1000
   os.kill(pid,signal.SIGKILL)
   try:c.close()
   except Exception:pass
   c,p=boot()
   try:
    assert p.evaluate('baseline')==raw
    rows=sum(json.loads(raw)['store'].values(),[])
    assert len(rows)==1 and rows[0]['done']==bool(n%2) and rows[0]['text']=='虛構測試'+str(n)
    if n%2:assert p.evaluate("async()=> (await slotOperation(false,t=>t.getAll())).result.some(x=>x.kind==='mutation'&&x.phase==='committed'&&x.proposed===baseline)")
    print(json.dumps(dict(trial=n,done=bool(n%2),observed_ready_to_kill_ms=round(delay,2),exact=True)),flush=True)
   finally:c.close()
