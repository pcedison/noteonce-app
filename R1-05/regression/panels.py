"""面板、讀屏與兩支手機合併備份。用真的觸控與鍵盤。"""
import smoke as S
from smoke import *
import traceback
name=sys.argv[1] if len(sys.argv)>1 else 'panels'
root=Path('proof')/name;root.mkdir(exist_ok=True)
tests={}
def wait(js):
 for i in range(150):
  if e(js):return
  p.wait_for_timeout(40)
 raise AssertionError(js)
def touch(q):b=p.locator(q).first.bounding_box();p.touchscreen.tap(b['x']+b['width']/2,b['y']+b['height']/2)
def ready():seed(p);wait("storageState==='ready'&&!submitting");p.wait_for_timeout(500)
def landing():
 # 讀屏要等面板滑到定位才進去。每一格都記下焦點在面板裡時，面板離定位多遠。
 ready();e("""()=>{window.far=[];const at=()=>{if(sheet.contains(document.activeElement))far.push(new DOMMatrix(getComputedStyle(sheet).transform).m42);requestAnimationFrame(at)};at()}""")
 for q in ('#prefs104','.note-text'):
  e('far.length=0');touch(q);wait('sheetOpen&&far.length');assert e('far.every(y=>Math.abs(y)<2)'),(q,e('far'))
  p.wait_for_timeout(400);p.keyboard.press('Escape');wait('!sheetOpen');p.wait_for_timeout(500)
 # 正在打字時打開面板，輸入欄要先放開，螢幕鍵盤才會收。
 p.locator('#noteInput').tap();assert e("document.activeElement===input");e('openEditSheet(peek(current)[0].id)');wait('sheetOpen');assert not e("document.activeElement===input")
def keyboard():
 ready();e("panel('長文','<p>'+'一行字。<br>'.repeat(200)+'</p>')");p.wait_for_timeout(600)
 for i in range(3):
  if e("document.activeElement.classList.contains('xbody')"):break
  p.keyboard.press('Tab')
 assert e("document.activeElement.classList.contains('xbody')");p.keyboard.press('PageDown');p.wait_for_timeout(400);assert e("$('.xbody').scrollTop>50")
 e("()=>{closeSheet();panel('短文','<p>一行</p>')}");assert not e("$('.xbody').hasAttribute('tabindex')")
def sizes():
 ready()
 def small(where):return e("w=>[...document.querySelectorAll(w)].filter(x=>x.getClientRects().length&&(x.offsetHeight<44||x.offsetWidth<44)).map(x=>[x.id||x.className||x.textContent,x.offsetWidth,x.offsetHeight])",where)
 e('openDataSheet()');p.wait_for_timeout(500);assert not small('#sheet button'),small('#sheet button');e('closeSheet()');p.wait_for_timeout(500)
 touch('.note-text');wait('sheetOpen');p.wait_for_timeout(500);assert not small('#sheet button,#sheet summary'),small('#sheet button,#sheet summary');e('closeSheet()');p.wait_for_timeout(500)
 touch('#calendar104');wait('inMonth');p.wait_for_timeout(600);assert not small('#monthView button:not(.m-cell)'),small('#monthView button:not(.m-cell)')
def struck():
 # 做完的記事只劃掉內容。時間是另一塊，不能一起被劃掉。
 ready();assert e("getComputedStyle(document.querySelector('.note-card.done .sub104')||document.querySelector('.sub104')).display")!='none'
 if not e("!!document.querySelector('.note-card.done .sub104')"):p.locator('.note-card .check').first.tap();wait('!submitting');p.wait_for_timeout(400)
 assert e("getComputedStyle(document.querySelector('.note-card.done .sub104')).display")=='inline-block'
def folding():
 # 摺疊手機：合上 466×678，打開 669×951。打開後內容用滿，翻閱日期的卡片重新算大小，草稿與畫面都留著。
 p.set_viewport_size({'width':466,'height':678});ready();p.fill('#noteInput','還沒送出');e('enterZoom()');wait('inZoom');p.wait_for_timeout(600)
 size=lambda:e("[getComputedStyle(document.documentElement).getPropertyValue('--cardh'),$('#screen').offsetWidth===innerWidth,Math.abs(innerWidth/2-(r=>r.left+r.width/2)([...document.querySelectorAll('.dcard')].map(x=>x.getBoundingClientRect()).sort((a,b)=>Math.abs(a.left+a.width/2-innerWidth/2)-Math.abs(b.left+b.width/2-innerWidth/2))[0]))<2]")
 assert size()==['373px',True,True],size()
 p.set_viewport_size({'width':669,'height':951});p.wait_for_timeout(500);assert size()==['450px',True,True],size()
 p.set_viewport_size({'width':466,'height':678});p.wait_for_timeout(500);assert size()==['373px',True,True],size()
 e('exitZoom(current)');p.wait_for_timeout(500);assert e('input.value')=='還沒送出' and e('document.documentElement.scrollWidth<=innerWidth')
def merging():
 # 兩支手機各自用過，都有記事與重複規則，編號一定會撞。合併後兩邊的內容都要在，編號不重複，庫要合法。
 ready();r=e("""()=>{
  const day=dkey(today),next=dkey(addDays(today,1)),key=()=>crypto.randomUUID(),stamp=new Date().toISOString();
  const lib=(who,rid)=>({...snapshot(),uid:9,routines:[{id:rid,text:who+'喝水',freq:'daily',skips:[{day:next,position:0,note:{id:5,text:who+'喝水',done:false,rid}}]}],store:{[day]:[{id:1,text:who+'買米',done:false,detail:{key:key(),created:stamp}},{id:2,text:who+'喝水',done:true,rid}]}});
  const a=readLibrary(JSON.stringify(lib('甲','ra'))),b=readLibrary(JSON.stringify(lib('乙','rb'))),before=JSON.stringify([a,b]);
  const m=mergePlan(a,b),out=readLibrary(JSON.stringify(m.merged)),rows=out.store[day],ids=[...rows.map(n=>n.id),...out.routines.flatMap(r=>(r.skips||[]).map(s=>s.note.id))];
  const again=mergePlan(out,b);
  return {counts:[m.add,m.same,m.conflict,m.rules],texts:rows.map(n=>n.text+(n.done?'✓':'')),rules:out.routines.map(r=>r.id),unique:new Set(ids).size===ids.length,uid:out.uid>Math.max(...ids),untouched:before===JSON.stringify([a,b]),again:[again.add,again.conflict,again.rules]}}""")
 assert r=={'counts':[2,0,0,1],'texts':['甲買米','甲喝水✓','乙買米','乙喝水✓'],'rules':['ra','rb'],'unique':True,'uid':True,'untouched':True,'again':[0,0,0]},r
 # 同一條規則兩邊內容不同，還是衝突，而且不能留下沒有規則的記事。
 r=e("""()=>{const day=dkey(today),lib=t=>readLibrary(JSON.stringify({...snapshot(),uid:9,routines:[{id:'rc',text:t,freq:'daily'}],store:{[day]:[{id:3,text:t,done:false,rid:'rc'}]}}));const m=mergePlan(lib('一'),lib('二'));return [m.conflict,m.add,m.merged.store[day].length]}""");assert r==[1,0,1],r
with sync_playwright() as playwright:
 S.pl=playwright
 for key,fn in (('landing',landing),('keyboard',keyboard),('sizes',sizes),('struck',struck),('folding',folding),('merging',merging)):
  p=S.start();e=p.evaluate;errors=[];p.on('pageerror',lambda err:errors.append(str(err)))
  try:
   fn();assert not errors,errors;tests[key]='PASS'
  except Exception:
   tests[key]=traceback.format_exc()[-1100:];p.screenshot(path=root/(key+'-failure.png'))
  print(key,tests[key],flush=True);S.b.close()
(root/'results.json').write_text(json.dumps(tests,ensure_ascii=False,indent=1))
raise SystemExit(any(v!='PASS' for v in tests.values()))
