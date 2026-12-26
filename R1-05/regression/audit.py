import smoke as S
from smoke import *
import traceback,os,re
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
def q01():
 assert count()==0 and e('uid')==1;cap('blank')
 p.fill('#noteInput',' ');tap('#addBtn');assert count()==0
 p.fill('#noteInput','茶樣 5 盒🌿');e("input.dispatchEvent(new CompositionEvent('compositionstart'))");p.press('#noteInput','Enter');assert count()==0
 e("input.dispatchEvent(new CompositionEvent('compositionend'))");p.wait_for_timeout(25);p.press('#noteInput','Enter');wait('!submitting');reload()
 assert count()==1 and e('peek(today)[0].text')=='茶樣 5 盒🌿'
def q04():
 e("gotoDate(parseKey('2026-12-21'),false)");p.fill('#noteInput','跨日半句');e('input.setSelectionRange(2,2);gotoDate(today,false)');assert not e('input.value')
 e("gotoDate(parseKey('2026-12-21'),false)");assert e("input.selectionStart===2 && input.value==='跨日半句'")
 p.clock.set_system_time('2026-12-21T16:01:00Z');e('refreshDay()');cap('midnight');assert '2026-12-21' in p.inner_text('#saveMessage')
 tap('#addBtn');wait('!submitting');reload();assert e("store['2026-12-21'].length===1&&peek(today).length===0")
def q05():
 init();cap('home');tap('[data-day="2026-12-18"]');wait("dkey(current)==='2026-12-18'");assert e('peek(current).length>0')
 for sel,d in [('#nextWeek',25),('#prevWeek',18),('#backToday',17)]:
  # 點擊送達前就讀會讀到上一個日期。等到換日再往下，沒換就是失敗。
  tap(sel);wait('current.getDate()===%d'%d)
 e("""()=>{let t=new Touch({identifier:1,target:document.querySelector('#dayPage'),clientX:56,clientY:102});t.target.dispatchEvent(new TouchEvent('touchstart',{touches:[t]}));t.target.dispatchEvent(new TouchEvent('touchend',{changedTouches:[new Touch({identifier:1,target:t.target,clientX:170,clientY:106})]}))}""")
 assert e('current.getDate()')==16
def q06():
 init();nextpanel('#calendar104');cap('month');assert '16 筆' in p.inner_text('#mLabel') and e('peek(current).length')==4
 before=state()
 assert p.locator('.m-wrow span').all_text_contents()==list('一二三四五六日')
 assert p.locator('#mGrid .blank').count()==1
 assert p.locator('#mGrid [data-d="17"] .m-count').inner_text()=='4'
 nextpanel('#mLabel')
 assert p.locator('[data-month-choice]').count()==12
 assert '16 筆' in p.inner_text('[data-month-choice="12"]')
 cap('twelve-months')
 tap('#yearNext');assert '2027' in p.inner_text('#yearCaption')
 tap('#yearPrev');nextpanel('[data-month-choice="12"]')
 assert state()==before and e('inMonth&&mM===11')
 tap('#mPrev');tap('#mGrid [data-d="1"]');assert e('dkey(current)')=='2026-11-01'
 p.wait_for_timeout(430);nextpanel('#calendar104');nextpanel('#mYearBtn');nextpanel('[data-y="2028"]')
 for _ in range(9):tap('#mPrev')
 tap('#mGrid [data-d="29"]');assert e('dkey(current)')=='2028-02-29'
 p.wait_for_timeout(420);nextpanel('#calendar104');nextpanel('#mYearBtn');nextpanel('[data-y="2027"]');tap('#mPrev');tap('#mGrid [data-d="1"]');assert e('dkey(current)')=='2027-01-01'
 p.wait_for_timeout(420);tap('#backToday');assert e('dkey(current)')=='2026-12-17'
def q07():
 init();add('第五筆');add('第六筆')
 base=state();nextpanel('#more104');nextpanel('#browse')
 assert p.locator('[data-off="0"] .dc-item').count()==4
 assert '還有 2 則' in p.inner_text('[data-off="0"]')
 nextpanel('#zNextBtn');cap('preview');nextpanel('#zPrevBtn');nextpanel('#zMonth');nextpanel('#mBack')
 assert e('inZoom') and state()==base
 e('exitZoom(zCurrent)');assert state()==base
def q08():
 init();tap('[data-day="2026-12-16"]');nextpanel('#prefs104');cap('settings');tap('#memory');nextpanel('#xclose');assert e('current.getDate()')==16
 nextpanel('#more104');assert not p.locator('#history').count();nextpanel('#xclose');nextpanel('#prefs104');tap('#memory');nextpanel('#xclose');nextpanel('#more104');tap('#history')
 assert '安平' in p.inner_text('#sheet');cap('memory');tap('[data-history]');assert e('dkey(current)')=='2025-12-17'
def q09():
 init();assert not p.is_visible('#dayStamp')
 for n in [1,2,3]:tap(f'[data-id="{n}"] .check')
 assert p.is_visible('#dayStamp');tap('#dayStamp');tap('#dayStamp');tap('[data-id="3"] .check');assert not p.is_visible('#dayStamp');reload();assert e('peek(today).filter(n=>n.done).length')==3
def q10():
 init();s=state()
 for button in ['#editMove','#editSave']:
  nextpanel('[data-id="2"] .note-text');p.fill('#editTa','茶樣 5 盒');tap('#tomorrow');cap('move');nextpanel(button)
  if button=='#editMove':assert state()==s
 reload();assert e("findNote(2).k==='2026-12-18'&&findNote(2).note.text==='茶樣 5 盒'&&findNote(2).note.detail.remind") and count()==21
 assert e('findNote(2).note.detail')==json.loads(s)['store']['2026-12-17'][1]['detail']
def q11():
 init();tap('#rbKeep');base=state()
 for mode in ('undo','failure'):
  nextpanel('#more104');tap('#roll104');tap('#rollGo');assert state()==base
  tap('.pick104 input[value="5"]');cap('roll')
  if mode=='failure':e("Storage.prototype.setItem=function(){throw Error('quota')};true")
  nextpanel('#rollGo')
  if mode=='undo':
   assert e("findNote(5).k==='2026-12-17'&&findNote(6).k!=='2026-12-17'");tap('#toastBtn')
  assert state()==base;reload();assert state()==base
def batch(ids,act):
 nextpanel('#more104');tap('#batch')
 for i in ids:tap(f'.pick104 input[value="{i}"]')
 tap(act);p.wait_for_timeout(400)
def q12():
 init();batch([1,2],'#down');reload();assert e('peek(today).map(n=>n.id)')==[3,1,2,4]
 batch([1,2],'#up');assert e('peek(today).map(n=>n.id)')==[1,2,3,4]
 old=e('findNote(4).note.detail.doneAt');batch([1,2,3,4],'#mark');assert old==e('findNote(4).note.detail.doneAt')
 batch([1,2],'#move');reload();assert e("peek(addDays(today,1)).slice(-2).map(n=>n.id)")==[1,2] and count()==21
def q13():
 init();s=state();nextpanel('[data-id="1"] .note-text');tap('#editDel');nextpanel('#cancelDelete');assert state()==s
 batch([1,2],'#remove');nextpanel('#yes104');assert count()==19;tap('#toastBtn');reload();assert count()==21 and state()==s
def q14():
 key=re.search(r"const LS_KEY = '([^']+)'",src.read_text())[1]
 p.add_init_script("localStorage.setItem('"+key+"','{bad')");p.reload();e('window.noteOnceReady');assert state()=='{bad' and e("storageState==='invalid'");cap('corrupt')
def q15():
 add('喝水');nextpanel('.note-text');tap('#freqOpen')
 for d in [1,3,5]:tap('[data-week="'+str(d)+'"]')
 tap('#freqApply');nextpanel('#editSave');reload()
 sizes=[]
 for day in [18,19,21]:
  e('day=>gotoDate(new Date(2026,11,day),false)',day)
  wait('!submitting && !restoreBusy')
  sizes.append(e('peek(current).length'))
 assert sizes==[1,0,1]
 nextpanel('.note-text');tap('#editDel');reload();e("gotoDate(parseKey('2026-12-21'),false)");assert e('peek(current).length')==0
 tap('.undoSkip');assert e('peek(current).length')==1
def q18():
 for n in (20000,20001):
  z=e("""n=>{const s=snapshot(),day=dkey(today);s.uid=n+1;s.store[day]=Array.from({length:n},(_,i)=>({id:i+1,text:i>1?'樣品':'字'.repeat(4998+i)+'🌿',done:i%2===0}));s.routines=[{id:'x',freq:[1,3,5],text:'規則'}];const t=JSON.stringify(buildExport(s,new Date().toISOString()));return [JSON.stringify(asLibrary(parseBackup(t)))===JSON.stringify(s),t.length]}""",n)
  assert z[0]
def q19():
 add('本機');e("""window.m=structuredClone(snapshot());m.store[dkey(today)][0].detail.key=crypto.randomUUID();m.store[dkey(today)][0].text='另一來源';previewBackup(m)""")
 m=e('m');nextpanel('#merge104');tap('#importGo');wait('!restoreBusy');assert count()==2;reload();assert count()==2
 p.evaluate('m=>previewBackup(m)',m);nextpanel('#merge104');assert '沒有新' in p.inner_text('#merge104');nextpanel('#importCancel')
def q20():
 add('舊資料');base=state()
 assert e("""()=>['{bad','{}','{"app":"noteonce","format":999}'].every(t=>{try{parseBackup(t);return false}catch{return true}})""");assert state()==base
def q23():
 init();nextpanel('#find104');p.fill('#query104','奶粉')
 for n,k in [(0,6),(30,4),(90,5)]:
  tap('#range'+str(n));assert p.locator('[data-hit]').count()==k,(n,p.inner_text('#hits104')[:90])
 p.fill('#query104','托嬰收據');assert not p.locator('[data-hit]').count();p.fill('#query104','')
def q33():
 add('<b onclick="alert(1)">樣品🌿</b>');nextpanel('.note-text');p.fill('#editTa','<img src=x onerror="alert(1)">\n茶樣🌿');nextpanel('#editSave')
 nextpanel('#find104');p.fill('#query104','茶樣');assert not p.locator('#hits104 img').count() and '<img' in p.inner_text('#hits104')
 assert e("JSON.stringify(asLibrary(parseBackup(JSON.stringify(buildExport(snapshot(),new Date().toISOString())))))===JSON.stringify(snapshot())")
def q35():
 init()
 for t in ['paper','minimal','newspaper','green','forest']:
  nextpanel('#prefs104');tap('#'+t);tap('#dark');tap('#large');nextpanel('#xclose');cap('theme-'+t);assert e('document.body.dataset.noteTheme')==t
 # 兩個地方都能換配色，選項與順序要相同，也要標出目前選的那一個。
 nextpanel('#prefs104');main=e("[...document.querySelectorAll('#sheet .choices:first-of-type button')].map(x=>x.id)");nextpanel('#data104')
 assert main==e("[...document.querySelectorAll('#noteThemeRow button')].map(x=>x.dataset.noteTheme)") and e("document.querySelector('#noteThemeRow .sel').dataset.noteTheme")=='forest'
 nextpanel('#dataBack')
 reload();assert e("document.body.dataset.theme==='dark'")
 assert e("parseBackup(JSON.stringify(buildExport(snapshot(),new Date().toISOString()))).noteTheme===document.body.dataset.noteTheme&&noteTheme==='forest'")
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
