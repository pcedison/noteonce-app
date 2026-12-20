import smoke as S
from smoke import *
import traceback,os
name=sys.argv[1] if len(sys.argv)>1 else 'audit'
root=Path('proof')/name;root.mkdir(exist_ok=True)
report={'sha':hashlib.sha256(src.read_bytes()).hexdigest(),'tests':{}}
def wait(js):
 for i in range(100):
  if e(js):return
  p.wait_for_timeout(40)
 raise AssertionError(js)
def state():return e('localStorage[LS_KEY]')
def count():return e('Object.values(store).flat().length')
def reload():
 p.reload();assert e('window.noteOnceReady') and e('storageState')=='ready'
def tap(q):
 p.locator(q).first.tap()
def cap(tag):
 p.wait_for_timeout(405);p.screenshot(path=root/(tag+'.png'))
 assert e("document.documentElement.scrollWidth<=innerWidth&&document.querySelector('#screen').scrollLeft===0&&document.querySelector('#screen').scrollTop===0")
def init():seed(p)
def add(txt):
 p.fill('#noteInput',txt);tap('#addBtn');wait("!submitting&&input.value===''")
def nextpanel(q):
 tap(q);p.wait_for_timeout(410)
def q33round():
 logs=[];requests=[];alerts=[]
 p.on('console',lambda m:logs.append(m.text));p.on('request',lambda r:requests.append(r.url));p.on('dialog',lambda d:(alerts.append(d.message),d.dismiss()))
 marker='虛構測試不寫日誌4751'
 txt=marker+'<img src=x onerror="alert(1)">\n茶樣 🌿 & "'
 add('範例');p.focus('.note-text');p.keyboard.press('Enter');p.fill('#editTa',txt);nextpanel('#editSave')
 old=state();x=e('buildExport(snapshot(),new Date().toISOString())')
 add('其他');p.evaluate('x=>previewBackup(asLibrary(parseBackup(JSON.stringify(x))))',x);tap('#importGo');p.wait_for_selector('#restoreSuccess');reload()
 assert state()==old;nextpanel('#find104');p.fill('#query104','茶樣')
 assert not p.locator('#hits104 img').count() and '<img' in p.inner_text('#hits104')
 nextpanel('#xclose');e("Storage.prototype.setItem=function(){throw new Error('quota')};true")
 p.fill('#noteInput',marker);tap('#addBtn');p.wait_for_timeout(650)
 assert e('input.value')==marker and not alerts and not any(marker in l for l in logs+requests) and not any(r.startswith('http') for r in requests)
 assert marker not in p.inner_text('#saveMessage')
 report['logCheck']={'dialogs':len(alerts),'consoleCount':len(logs),'httpRequests':0,'markerInConsoleOrError':False}
tasks={k:v for k,v in list(globals().items()) if k.startswith('q') and callable(v)}
with sync_playwright() as pl:
 S.pl=pl
 for key,fn in tasks.items():
  if len(sys.argv)>2 and key not in sys.argv[2:]:continue
  p=S.start();e=p.evaluate;errors=[];p.on('pageerror',lambda err:errors.append(str(err)))
  try:
   fn();assert not errors,errors;report['tests'][key]='PASS'
  except Exception as ex:
   report['tests'][key]=traceback.format_exc()[-920:];p.screenshot(path=root/(key+'-failure.png'))
  print(key,report['tests'][key][-255:],flush=True);S.b.close()
  (root/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
if not report["tests"] or any(v!="PASS" for v in report["tests"].values()):
 for key,v in report["tests"].items():
  if v!="PASS": print(key,v)
 raise SystemExit(1)
