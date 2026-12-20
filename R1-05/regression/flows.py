import smoke as S
from smoke import *
import traceback,statistics
root=Path('proof/flows');root.mkdir(exist_ok=True)
result=dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),sizes=[],errors=[])
def step(t):
 p.wait_for_timeout(380)
 r=e("""()=>{let a=document.querySelector('#screen');return [a.scrollLeft,a.scrollTop,document.documentElement.scrollWidth-innerWidth,document.querySelector('#sheet').scrollWidth-document.querySelector('#sheet').clientWidth]}""")
 assert max(map(abs,r))<=1,(t,r)
 rec['steps'].append([t,r])
 if t in ('home','settings','month','source','large','search','about','night','done','retry'):p.screenshot(path=root/f'{w}-{t}.png')
def tap(x):p.locator(x).first.tap();p.wait_for_timeout(385)
def restart():
 p.reload();assert e("window.noteOnceReady") and e("storageState==='ready'")
def raw():return e('localStorage[LS_KEY]')
with sync_playwright() as pl:
 S.pl=pl
 for w,h in [(320,640),(390,844),(393,852),(430,932),(940,760)]:
  rec={'size':[w,h],'steps':[]};result['sizes'].append(rec)
  p=S.start(w,h);e=p.evaluate;p.on('pageerror',lambda er:result['errors'].append(str(er)))
  try:
   step('new');p.fill('#noteInput','第一筆');tap('#addBtn');tap('.note-text');p.fill('#editTa','第一筆已改');tap('#editSave');tap('#nextWeek');tap('#backToday');restart()
   assert e("peek(today).length===1&&peek(today)[0].text==='第一筆已改'");step('restart')
   c=S.b.new_context(viewport={'width':w,'height':h},has_touch=True,is_mobile=w<600,timezone_id='Asia/Taipei')
   p=c.new_page();p.set_default_timeout(3300);e=p.evaluate;p.on('pageerror',lambda er:result['errors'].append(str(er)))
   p.clock.set_fixed_time('2026-12-17T01:41:00Z');p.goto(src.as_uri());assert e('window.noteOnceReady');seed(p);step('home')
   o=raw();tap('#rbGo');tap('.pick104 input[value="5"]');tap('#rollGo');tap('#toastBtn');assert raw()==o;tap('[data-day="2026-12-16"]');assert e('peek(current).some(n=>n.id===5)');step('retrieved');tap('#backToday')
   tap('#prefs104');step('settings');tap('#about104');step('about');tap('#xclose');tap('#data104');step('backup');tap('#dataBack')
   tap('#find104');p.fill('#query104','奶粉');step('search');tap('#ask104');tap('[data-hit]');step('source');tap('#goSource');assert '奶粉' in p.inner_text('#list');tap('#backToday')
   tap('#calendar104');step('month');tap('#mBack')
   p.emulate_media(color_scheme='dark');step('night');assert e("document.body.dataset.theme==='dark'")
   tap('#prefs104');tap('#large');tap('#xclose');step('large')
   tap('#prefs104');tap('#lab104');tap('#armSave');p.fill('#noteInput','失敗保稿');tap('#addBtn');step('retry');tap('#retrySave');restart()
   assert e("peek(today).filter(n=>n.text==='失敗保稿').length===1");step('done');rec['passed']=True
  except Exception as er:
   rec['failure']=traceback.format_exc()[-620:];p.screenshot(path=root/f'{w}-failure.png')
  S.b.close();print(w,rec.get('passed',rec.get('failure')),flush=True)
  (root/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
assert len(result["sizes"])==5 and all(s.get("passed") for s in result["sizes"]) and not result["errors"],result["errors"]
