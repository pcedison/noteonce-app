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
 wait('!submitting && !restoreBusy')
def cap(tag):
 p.wait_for_timeout(405);p.screenshot(path=root/(tag+'.png'))
 assert e("document.documentElement.scrollWidth<=innerWidth&&document.querySelector('#screen').scrollLeft===0&&document.querySelector('#screen').scrollTop===0")
def init():seed(p)
def add(txt):
 p.fill('#noteInput',txt);tap('#addBtn');wait("!submitting&&input.value===''")
def nextpanel(q):
 tap(q);p.wait_for_timeout(410)
def q15daily():
 add('每日測試');nextpanel('.note-text');tap('#freqOpen');tap('#freqDaily');tap('#freqCancel');nextpanel('#editSave');assert e('!routines.length')
 nextpanel('.note-text');tap('#freqOpen');tap('#freqDaily');tap('#freqApply');nextpanel('#editSave')
 nextpanel('.note-text');nextpanel('#editDel');reload();assert e('peek(today).length===0')
 tap('.undoSkip');reload()
 assert e('async()=>{await materializeRoutines(today);await materializeRoutines(today);return peek(today).length===1}')
 e('gotoDate(addDays(today,1),false)');wait('!submitting && !restoreBusy')
 assert e('peek(current).length===1')
 e('gotoDate(today,false)');p.wait_for_timeout(450)
 nextpanel('.note-text');tap('#freqOpen');tap('#freqNone');tap('#freqApply');nextpanel('#editSave');reload()
 assert e('peek(today).length===1&&peek(addDays(today,1)).length===0&&routines[0].until===dkey(today)')
def q16past():
 add('測提醒');s=state();nextpanel('.note-text');p.fill('#rem104','2025-01-01T12:00');tap('#editSave');assert state()==s and '未來' in p.inner_text('#editWarn')
def q11banner():
 init();nextpanel('#rbGo');assert not p.locator('.pick104 input:checked').count()
 tap('.pick104 input[value="5"]');nextpanel('#park104');reload();assert e('findNote(5).note.detail.park&&!findNote(6).note.detail.park')
def qPendingReview():
 if not e("typeof localAnswer==='function'"):return
 add('看進度')
 def review():
  nextpanel('#find104');p.fill('#query104','今天還有哪些待辦');tap('#ask104')
  nextpanel('#reviewToday');tap('.pick104 input');nextpanel('#mark')
 review()
 assert not e('peek(today)[0].done')
 nextpanel('#cancelMark');assert not e('peek(today)[0].done')
 review();tap('#confirmMark');wait('peek(today)[0].done')
 tap('#toastBtn');wait('!peek(today)[0].done');reload()
 assert count()==1 and not e('peek(today)[0].done')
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
