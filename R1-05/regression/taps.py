"""按下去一定要有反應：存檔時按的、剛切換畫面時按的都要算數，也不能多算。用真的觸控，不呼叫函式。"""
import smoke as S
from smoke import *
import traceback
name=sys.argv[1] if len(sys.argv)>1 else 'taps'
root=Path('proof')/name;root.mkdir(exist_ok=True)
tests={}
def wait(js):
 for i in range(150):
  if e(js):return
  p.wait_for_timeout(40)
 raise AssertionError(js)
def at(q,n=0):
 b=p.locator(q).nth(n).bounding_box();return b['x']+b['width']/2,b['y']+b['height']/2
def touch(xy):p.touchscreen.tap(*xy)
def done():return e("store[dkey(current)].filter(n=>n.done).length")
def saved():return e("JSON.parse(localStorage[LS_KEY]).store[dkey(current)].filter(n=>n.done).length")
def init(rows=6):
 seed(p);wait("storageState==='ready'&&!submitting")
 for n in range(rows):
  p.fill('#noteInput','記事%d'%n);p.locator('#addBtn').tap();wait("!submitting&&input.value===''")
 p.wait_for_timeout(1200);e("list.scrollTop=0")
def slow(ms=350):
 e("ms=>{const real=saveRestoreSlot;saveRestoreSlot=async(...a)=>{await new Promise(r=>setTimeout(r,ms));return real(...a)}}",ms)
def month():
 init(1)
 for q,ok in (('#mLabel','sheetOpen'),('#mBack','!inMonth'),('#mNext','mM!==current.getMonth()')):
  e("()=>{if(sheetOpen)closeSheet();if(inMonth)exitMonth(null)}");p.wait_for_timeout(600)
  touch(at('#calendar104'));wait('inMonth');p.wait_for_timeout(90);touch(at(q));wait(ok)
 # 畫面還在放大時日期格會移動，點到也不能跳走。
 e("()=>{if(sheetOpen)closeSheet();if(inMonth)exitMonth(null)}");p.wait_for_timeout(600);day=e('dkey(current)')
 touch(at('#calendar104'));wait('inMonth');p.wait_for_timeout(60);touch(at('.m-cell[data-d]',9));p.wait_for_timeout(60)
 assert e('inMonth') and e('dkey(current)')==day
 p.wait_for_timeout(500);touch(at('.m-cell[data-d]',9));wait('!inMonth');assert e('dkey(current)')!=day
def saving():
 init();slow();before=done();boxes=[at('#list .note-card:not(.done) .check',n) for n in range(3)];gear=at('#prefs104')
 touch(boxes[0]);wait('submitting')
 for xy in (boxes[1],boxes[2],gear):touch(xy)
 assert e('submitting');wait('sheetOpen');assert done()==before+3==saved(),(before,done(),saved())
def twice():
 init();slow();before=done();box=at('#list .note-card:not(.done) .check')
 touch(box);wait('submitting');touch(box);p.wait_for_timeout(200);wait('!submitting&&!heldTaps.length');p.wait_for_timeout(1500);assert done()==before==saved()
def once():
 init();slow();total=e("store[dkey(current)].length");p.locator('.note-text').first.tap();wait('sheetOpen');p.wait_for_timeout(450);p.fill('#editTa','改過一次');save=at('#editSave')
 touch(save);wait('submitting');touch(save);touch(save);wait('!submitting&&!heldTaps.length');p.wait_for_timeout(900)
 assert not e('sheetOpen') and e("store[dkey(current)].filter(n=>n.text==='改過一次').length")==1 and e("store[dkey(current)].length")==total
def typing():
 # 按下儲存後、存完之前，欄位不能再打字，不然打的字會不見。
 init(2);slow(600);p.locator('.note-text').first.tap();wait('sheetOpen');p.wait_for_timeout(450);p.fill('#editTa','第一段');touch(at('#editSave'));wait('submitting')
 assert e("[...sheet.querySelectorAll('input,textarea,select')].every(x=>x.inert)");p.locator('#editTa').evaluate('x=>x.focus()');p.keyboard.type('ZZ');assert e("document.querySelector('#editTa')?.value")=='第一段'
 wait('!sheetOpen&&!submitting');assert e("store[dkey(current)].some(n=>n.text==='第一段')")
 p.wait_for_timeout(400);p.locator('.note-text').first.tap();wait('sheetOpen');assert not e("[...sheet.querySelectorAll('input,textarea,select')].some(x=>x.inert)")
def toggle():
 # 開關的文字會跟著狀態變，存檔中再按一次也要算數；連按三下等於按一下。
 init(1);slow();touch(at('#prefs104'));wait('sheetOpen');p.wait_for_timeout(500);large=lambda:e("!!extras.prefs?.large");before=large();button=at('#large')
 touch(button);wait('submitting');touch(button);p.wait_for_timeout(100);wait('!submitting&&!heldTaps.length');p.wait_for_timeout(700);wait('!submitting');assert large()==before
 touch(at('#large'));wait('submitting');touch(button);touch(button);p.wait_for_timeout(100);wait('!submitting&&!heldTaps.length');p.wait_for_timeout(1200);wait('!submitting');assert large()!=before
def undo():
 # 甲的「復原」還在畫面上時刪乙，存檔中按復原，要救回甲，不能救回乙。
 init(4);a,b=e("store[dkey(current)].slice(0,2).map(n=>[n.id,n.text])");e('x=>deleteNote(x)',a[0]);wait("!submitting&&toastAction");p.wait_for_timeout(500);button=at('#toastBtn')
 slow(500);e('x=>{deleteNote(x)}',b[0]);wait('submitting');touch(button);p.wait_for_timeout(300);wait('!submitting&&!heldTaps.length');p.wait_for_timeout(1600);wait('!submitting')
 left=e("store[dkey(current)].map(n=>n.text)");assert a[1] in left and b[1] not in left,(a,b,left)
def layers():
 # 存檔中先按月曆再按設定：月曆打開後設定已經被蓋住，不能疊在月曆上面。反過來也一樣。
 for first,second,want in (('#calendar104','#prefs104',[True,False]),('#prefs104','#calendar104',[False,True])):
  init(2);slow();one,two=at(first),at(second);touch(at('#list .note-card:not(.done) .check'));wait('submitting');touch(one);touch(two)
  wait('!submitting&&!heldTaps.length');p.wait_for_timeout(700);assert e('[inMonth,sheetOpen]')==want,(first,e('[inMonth,sheetOpen]'))
  e("()=>{if(sheetOpen)closeSheet();if(inMonth)exitMonth(null)}");p.wait_for_timeout(500);e("location.reload()");p.wait_for_timeout(900);wait("window.noteOnceReady&&storageState==='ready'")
def kept():
 # 存檔中按了復原，結果存檔失敗。重試成功後要再給一次復原，不能就這樣沒了。
 init(3);a=e("store[dkey(current)][0].text");e("deleteNote(store[dkey(current)][0].id)");wait("!submitting&&toastAction");p.wait_for_timeout(500)
 e("()=>{window.realSlot=saveRestoreSlot;saveRestoreSlot=async()=>{await new Promise(r=>setTimeout(r,350));throw Error('disk')}}")
 touch(at('#list .note-card:not(.done) .check'));wait('submitting');touch(at('#toastBtn'));wait("storageState==='write'&&!submitting");p.wait_for_timeout(300);assert not e('heldTaps.length')
 e("()=>{saveRestoreSlot=realSlot}");p.locator('#retrySave').tap();wait("storageState==='ready'&&!submitting&&toastAction");p.wait_for_timeout(500);touch(at('#toastBtn'))
 wait("store[dkey(current)].some(n=>n.text===%s)&&!submitting"%json.dumps(a))
def steady():
 # 復原還在時，存檔提示不能把它擠到別的位置。
 init(3);p.locator('#rbKeep').tap();wait("!submitting&&$('#rollBanner').classList.contains('hidden')");p.wait_for_timeout(400);e("deleteNote(store[dkey(current)][0].id)");wait("!submitting&&toastAction");p.wait_for_timeout(500);before=at('#toastBtn');slow(600);touch(at('#list .note-card:not(.done) .check'));wait('submitting')
 for i in range(4):p.wait_for_timeout(100);assert e('submitting') and abs(at('#toastBtn')[1]-before[1])<1,(before,at('#toastBtn'))
 wait('!submitting');p.wait_for_timeout(300)
def nameless():
 # 清單裡沒有代號的按鈕也要算數。
 init(3);p.locator('#list .note-card:not(.done) .check').first.tap();wait("!submitting&&document.querySelector('.fold104')");p.wait_for_timeout(500);fold=at('.fold104');slow();touch(at('#list .note-card:not(.done) .check'));wait('submitting');touch(fold)
 wait('!submitting&&!heldTaps.length');p.wait_for_timeout(500);assert e("listEl.classList.contains('folded-done')||listEl.classList.contains('compact104')"),e('listEl.className')
def backdropped():
 # 存檔中點面板外面，存完要關上。
 init(1);slow();touch(at('#prefs104'));wait('sheetOpen');p.wait_for_timeout(600);touch(at('#large'));wait('submitting');touch((200,40));wait('!submitting&&!heldTaps.length');p.wait_for_timeout(500);assert not e('sheetOpen')
def failing():
 init();before=e('localStorage[LS_KEY]');boxes=[at('#list .note-card:not(.done) .check',n) for n in range(2)];gear=at('#prefs104')
 e("()=>{saveRestoreSlot=async()=>{await new Promise(r=>setTimeout(r,250));throw Error('disk')}}")
 touch(boxes[0]);wait('submitting');touch(boxes[1]);touch(gear);wait("storageState==='write'&&!submitting");p.wait_for_timeout(500)
 assert e('localStorage[LS_KEY]')==before and not e('heldTaps.length') and not e('sheetOpen') and not e("document.querySelector('#retrySave').hidden")
def gone():
 # 浮在清單上的按鈕按下就消失。連按的第二下會碰到底下的記事，不能因此打開或打勾。過一會兒再按同一個位置要正常。
 under="([x,y])=>!!document.elementFromPoint(x,y)?.closest('.note-card')"
 def twice(q,ready,gap):
  # 先把清單捲到按鈕正下方就是一則記事。
  xy=at(q);e("y=>{const c=[...document.querySelectorAll('.note-card')].map(c=>c.getBoundingClientRect()).map(r=>(r.top+r.bottom)/2-y).sort((a,b)=>Math.abs(a)-Math.abs(b))[0];list.scrollTop+=c}",xy[1]);p.wait_for_timeout(120)
  touch(xy);p.wait_for_timeout(gap);below=e(under,xy);touch(xy);p.wait_for_timeout(500);wait('!submitting&&!heldTaps.length');p.wait_for_timeout(400)
  assert not e('sheetOpen') and done()==ready,(q,gap,below,e('sheetOpen'),done());return below,xy
 seen={}
 for gap in (30,250):
  for q in ('#rbKeep','#toastBtn','#retrySave'):
   init(9);e("list.scrollTop=60")
   if q!='#rbKeep':e("()=>{const k=$('#rbKeep');if(k.offsetParent)k.click()}");wait('!submitting');p.wait_for_timeout(500)
   if q=='#toastBtn':e("deleteNote(store[dkey(current)][0].id)");wait('!submitting&&toastAction');p.wait_for_timeout(500)
   if q=='#retrySave':
    e("()=>{window.realSlot=saveRestoreSlot;saveRestoreSlot=async()=>{throw Error('disk')};deleteNote(store[dkey(current)][0].id)}");wait("storageState==='write'&&!submitting");p.wait_for_timeout(300);e("()=>{saveRestoreSlot=realSlot}")
   if q!='#rbKeep' and gap==30:slow(200)
   if p.locator(q).is_visible():below,xy=twice(q,done(),gap);seen[q]=seen.get(q) or below
   # 過一會兒再按同一個位置，底下是記事就要打開。
   p.wait_for_timeout(300);text=e("([x,y])=>!!document.elementFromPoint(x,y)?.closest('.note-text')",xy);touch(xy);p.wait_for_timeout(500);assert e('sheetOpen') or not text,(q,'later tap')
   e("()=>{if(sheetOpen)closeSheet()}");p.wait_for_timeout(500)
 assert any(seen.values()),seen;print('  under',seen)
with sync_playwright() as playwright:
 S.pl=playwright
 for key,fn in (('month',month),('saving',saving),('twice',twice),('once',once),('typing',typing),('undo',undo),('toggle',toggle),('layers',layers),('kept',kept),('steady',steady),('nameless',nameless),('backdropped',backdropped),('failing',failing),('gone',gone)):
  p=S.start();e=p.evaluate;errors=[];p.on('pageerror',lambda err:errors.append(str(err)))
  try:
   fn();assert not errors,errors;tests[key]='PASS'
  except Exception:
   tests[key]=traceback.format_exc()[-900:];p.screenshot(path=root/(key+'-failure.png'))
  print(key,tests[key],flush=True);S.b.close()
(root/'results.json').write_text(json.dumps(tests,ensure_ascii=False,indent=1))
raise SystemExit(any(v!='PASS' for v in tests.values()))
