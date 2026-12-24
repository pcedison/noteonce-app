"""One disposable Chromium profile; real UI mutations, strict journal and owned-process crash."""
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
from pathlib import Path
from process_check import checked_browser_pid
import example,hashlib,json,os,signal,time

src=Path('../index.html').resolve()
proof=Path('proof/durability.json')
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
 pid=checked_browser_pid(c.browser.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo'],profile)
 os.kill(pid,signal.SIGKILL)
 try:c.close()
 except Exception:pass
 c=None;boot();assert p.evaluate('baseline')==expected
def add(text):p.fill('#noteInput',text);p.click('#addBtn');wait(p,"!submitting&&!pendingAdd&&!input.value");ready(p)
def edit(text):p.locator('.note-text').first.click();p.fill('#editTa',text);p.click('#editSave');ready(p);wait(p,'!sheetOpen')

with sync_playwright() as pl,TemporaryDirectory(prefix='noteonce-durable-') as profile:
 try:
  boot();assert not p.evaluate('previousAvailable');add('fiction default')
  p.locator('.check').first.click();ready(p)
  assert p.evaluate('peek(today)[0].done')
  crash_reopen(p.evaluate('baseline'));record('default Add then done: immediate owned Chromium kill/cold exact')
  edit('fiction edited');crash_reopen(p.evaluate('baseline'));record('edit: acknowledged full snapshot survives cold')
  add('fiction second');p.click('#more104');p.click('#batch');p.locator('.pick104 input').last.check();p.click('#up');ready(p)
  assert p.evaluate("peek(today)[0].text==='fiction second'")
  crash_reopen(p.evaluate('baseline'));record('batch order: acknowledged order survives cold')
  p.click('#prefs104');p.click('#paper');ready(p);p.click('#xclose');crash_reopen(p.evaluate('baseline'))
  assert p.evaluate("noteTheme==='paper'");record('theme: acknowledged preference survives cold')
  p.locator('.note-text').first.click();p.click('#freqOpen');p.click('#freqDaily');p.click('#freqApply');p.click('#editSave');ready(p)
  assert p.evaluate('routines.length===1');crash_reopen(p.evaluate('baseline'));record('routine edit: rule and instance survive cold')
  p.locator('.note-text').first.click();p.click('#editDel');ready(p)
  assert p.evaluate('routines[0].skips.length===1');crash_reopen(p.evaluate('baseline'));record('skip: rule, removed instance and skip survive cold')
  p.click('.undoSkip');ready(p);assert p.evaluate('!routines[0].skips');crash_reopen(p.evaluate('baseline'));record('skip undo: exact instance restored once')
  # Inject one LS failure only in this synthetic browser, then exercise real editor/retry UI.
  before=p.evaluate('baseline')
  p.evaluate("""()=>{const real=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===LS_KEY){Storage.prototype.setItem=real;throw new DOMException('synthetic','QuotaExceededError')}return real.call(this,k,v)}}""")
  p.locator('.note-text').first.click();p.fill('#editTa','fiction retained edit');p.click('#editSave')
  wait(p,"storageState==='write'&&!submitting&&!!pendingMutation")
  assert p.evaluate('baseline')==before
  p.click('#retrySave');ready(p);assert p.evaluate("peek(today).some(n=>n.text==='fiction retained edit')")
  crash_reopen(p.evaluate('baseline'));record('failed editor save: previous library retained, full proposal retried once')
  # A second tab is in the same disposable profile, never a second browser process.
  other=c.new_page();other.set_default_timeout(7000);other.clock.set_fixed_time('2026-12-17T01:41:00Z');other.goto(src.as_uri());assert other.evaluate('window.noteOnceReady')
  p.locator('.check').first.click();ready(p);expected=p.evaluate('baseline')
  other.locator('.note-text').first.click();other.fill('#editTa','fiction different stale edit');other.click('#editSave');wait(other,"storageState==='changed'&&!submitting")
  assert p.evaluate('baseline')==expected
  other.click('#retrySave');other.locator('#discardMutation').wait_for();assert other.evaluate('baseline')==expected
  other.click('#discardMutation');ready(other);other.close();record('stale tab: latest library preserved, explicit discard unlocks retained conflict')
  previous=p.evaluate('baseline');p.click('#prefs104');p.click('#data104');example.choose(p);p.click('#importGo');p.locator('#restoreSuccess').wait_for();ready(p)
  assert p.evaluate('previousAvailable');p.locator('.check').first.click();ready(p)
  crash_reopen(p.evaluate('baseline'));record('post-import generic done: full snapshot survives cold')
  p.click('#prefs104');p.click('#data104');p.click('#undoRestore');p.click('#importGo');p.locator('#restoreSuccess').wait_for();ready(p)
  assert p.evaluate('baseline')==previous;crash_reopen(previous);record('import undo: original bytes survive cold after generic mutation')
  # The page process can die after LS accepted an Add but before its strict receipt
  # commits. Widen that window, end only this browser's renderer, then keep writing.
  p.evaluate("""()=>{const real=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){const r=real.call(this,k,v);if(k===LS_KEY){const t=performance.now();while(performance.now()-t<4000);}return r}}""")
  confirmed=p.evaluate("peek(today).map(n=>n.text)")
  p.fill('#noteInput','fiction unconfirmed');p.evaluate("()=>{setTimeout(()=>document.querySelector('#addBtn').click(),50)}");time.sleep(1.2)
  session=c.browser.new_browser_cdp_session();info=session.send('SystemInfo.getProcessInfo')['processInfo'];checked_browser_pid(info,profile)
  for x in info:
   if x['type']=='renderer':os.kill(x['id'],signal.SIGKILL)
  time.sleep(.5);p=c.new_page();p.set_default_timeout(7000);p.goto(src.as_uri());assert p.evaluate('window.noteOnceReady');ready(p)
  assert p.evaluate("peek(today).map(n=>n.text)")==confirmed+['fiction unconfirmed']
  add('fiction after renderer loss');p.locator('.check').first.click();ready(p)
  assert p.evaluate("peek(today).map(n=>n.text)")==confirmed+['fiction unconfirmed','fiction after renderer loss']
  crash_reopen(p.evaluate('baseline'));record('renderer lost before Add receipt commit: library stays writable and exact')
  assert not report['errors'],report['errors'];report['status']='PASS'
 finally:
  if c:
   try:c.close()
   except Exception:pass
  proof.write_text(json.dumps(report,ensure_ascii=False,indent=2))
