from pathlib import Path
from playwright.sync_api import sync_playwright
import json
root=Path('R1-05/NoteOnce-Expo-R105')
html=json.loads((root/'src/r105.json').read_text())['html']
with sync_playwright() as pw:
 b=pw.chromium.launch()
 for w,h in [(320,640),(390,844),(393,852),(430,932),(940,760)]:
  p=b.new_page(viewport=dict(width=w,height=h),has_touch=True,is_mobile=True,locale='zh-TW')
  p.set_default_timeout(6000)
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.route('**/*',lambda r:r.fulfill(body=html,content_type='text/html') if r.request.is_navigation_request() else r.abort())
  p.add_init_script("""window.requests=[];window.probes=0; window.ReactNativeWebView={postMessage(s){let r=JSON.parse(s);if(r.copy)queueMicrotask(()=>window.noteOnceCopyReply({id:r.id,state:r.last?'saved':'ok',items:[],damaged:0}));if(r.event==='queryStatus'){probes++;window.noteOnceCapability(r.serial,'apple')}if(r.event==='queryPlan')requests.push(r)}}""")
  p.goto('https://noteonce-r110-device.invalid/')
  p.evaluate('window.noteOnceReady')
  p.fill('#noteInput','虛構測試')
  p.evaluate("""()=>{let f=document.querySelector('#noteInput');f.dispatchEvent(new CompositionEvent('compositionstart'));f.form.requestSubmit();f.dispatchEvent(new CompositionEvent('compositionend'));setTimeout(()=>f.form.requestSubmit(),20)}""")
  p.wait_for_timeout(65)
  assert p.input_value('#noteInput')=='虛構測試'
  p.tap('#addBtn')
  from playwright.sync_api import expect
  expect(p.locator('#noteInput')).to_have_value('')
  p.reload();p.evaluate('window.noteOnceReady')
  assert p.locator('.note-text').filter(has_text='虛構測試').count()==1
  def consent():
   p.tap('#prefs104');p.tap('#privacy110');p.tap('#consent110')
   p.reload();p.evaluate('window.noteOnceReady')
  def disabled():
   p.tap('#find104');p.fill('#query104','虛構測試');p.tap('#ask104')
   assert p.locator('#deviceAsk').is_hidden() and p.evaluate('probes===0 && requests.length===0')
   p.reload();p.evaluate('window.noteOnceReady')
  disabled()
  consent()
  p.tap('#find104');p.fill('#query104','虛構測試寫了什麼');p.tap('#ask104');p.tap('#deviceAsk')
  assert p.evaluate("requests.length") == 1
  p.fill('#query104','別的問題')
  reply="""i=>window.noteOncePlan(requests[i].key, JSON.stringify({intent:'text',topic:'虛構測試'}))"""
  p.evaluate(reply,0)
  assert p.locator('[data-hit]').count()==0
  p.fill('#query104','虛構測試寫了什麼');p.tap('#deviceAsk')
  p.evaluate(reply,1)
  assert p.locator('[data-hit]').count()==1
  p.tap('[data-hit]')
  assert '原文與時間線' in p.locator('body').inner_text()
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  p.reload();p.evaluate('window.noteOnceReady')
  consent();disabled()
  assert not errors,errors
  print(w,'IME / reopen / stale result / model stub / source OK')
  p.close()
 b.close()
