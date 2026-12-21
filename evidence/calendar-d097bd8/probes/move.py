"""One disposable Chromium profile; real UI mutations, strict journal and owned-process crash."""
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
from pathlib import Path
from process_check import checked_browser_pid
import hashlib,json,os,signal,time

src=Path('../index.html').resolve()
proof=Path('proof/move.json')
report={'html_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'scope':'Desktop Chromium, synthetic data; not native acceptance','checks':[],'errors':[]}
c=None
def record(name):
 report['checks'].append(name);proof.write_text(json.dumps(report,ensure_ascii=False,indent=2));print(name,flush=True)
def wait(page,expression):page.wait_for_function('()=>('+expression+')')
def ready(page):wait(page,"storageState==='ready'&&!submitting&&!pendingAdd&&!pendingMutation")
def boot():
 global c,p
 c=pl.chromium.launch_persistent_context(profile,timezone_id='Asia/Taipei',viewport={'width':402,'height':874},has_touch=True)
 c.set_offline(True);p=c.pages[0];p.set_default_timeout(7000);p.clock.set_fixed_time('2026-12-17T01:41:00Z')
 p.on('pageerror',lambda err:report['errors'].append(str(err)))
 p.goto(src.as_uri());assert p.evaluate('window.noteOnceReady');ready(p)
def crash_reopen(expected):
 global c
 ack=time.monotonic()
 pid=checked_browser_pid(c.browser.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo'],profile)
 delay=(time.monotonic()-ack)*1000
 os.kill(pid,signal.SIGKILL)
 try:c.close()
 except Exception:pass
 c=None;boot();assert p.evaluate('baseline')==expected
 report.setdefault('observed_to_kill_ms',[]).append(round(delay,2))
 assert p.evaluate("async()=> (await slotOperation(false,t=>t.getAll())).result.some(x=>x.kind==='mutation'&&x.phase==='committed'&&x.proposed===baseline)")
def add(text):p.fill('#noteInput',text);p.click('#addBtn');wait(p,"!submitting&&!pendingAdd&&!input.value");ready(p)
def edit(text):p.locator('.note-text').first.click();p.fill('#editTa',text);p.click('#editSave');ready(p);wait(p,'!sheetOpen')

from smoke import seed
with sync_playwright() as pl,TemporaryDirectory(prefix='noteonce-move-') as profile:
 try:
  boot();seed(p);ready(p)
  def batch(action):
   p.click('#more104');p.click('#batch')
   for i in [1,2]:p.check(f'.pick104 input[value="{i}"]')
   p.click(action)
  original=p.evaluate('baseline')
  batch('#remove');p.click('#yes104');ready(p)
  assert p.evaluate('baseline')!=original
  p.click('#toastBtn');ready(p);assert p.evaluate('baseline')==original
  crash_reopen(original);record('delete undo')
  batch('#move');ready(p)
  assert p.evaluate('peek(addDays(today,1)).slice(-2).map(n=>n.id)')==[1,2]
  crash_reopen(p.evaluate('baseline'));record('batch move')
  p.click('[data-id="3"] .note-text');p.click('#tomorrow');p.click('#editSave');ready(p)
  assert p.evaluate("findNote(3).k==='2026-12-18'")
  crash_reopen(p.evaluate('baseline'));record('single move')
  assert not report['errors']
 finally:
  if c:c.close()
