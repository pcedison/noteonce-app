from smoke import seed, sync_playwright, json, Path
from playwright.sync_api import expect
import hashlib
html=json.loads(Path('../../host/src/r105.json').read_text())['html']
url='https://noteonce-r110-device.invalid/'
with sync_playwright() as pl:
 b=pl.chromium.launch()
 print('Chromium',b.version,hashlib.sha256(html.encode()).hexdigest())
 for w,h in [(320,640),(393,852)]:
  p=b.new_page(viewport=dict(width=w,height=h),timezone_id='Asia/Taipei',locale='zh-TW',has_touch=True,is_mobile=True,service_workers='block')
  p.set_default_timeout(4500)
  p.clock.set_fixed_time('2026-12-17T01:41:00Z')
  p.route('**/*',lambda r:r.fulfill(body=html,content_type='text/html') if r.request.url==url else r.abort())
  p.add_init_script('window.events=[];window.ReactNativeWebView={postMessage:x=>events.push(JSON.parse(x))}')
  p.goto(url)
  assert p.evaluate('window.noteOnceReady')
  seed(p)
  before=p.evaluate('baseline')
  p.tap('#find104')
  p.fill('#query104','上次提醒我去拿包裹是哪一天？')
  p.tap('#ask104')
  assert p.locator('[data-hit]').evaluate_all('els=>els.map(e=>e.dataset.source)')==['11','16']
  label=p.inner_text('#hits104')
  assert all(x in label for x in ('12-09 10:22','12-10 18:00','12-10 19:12','送達及實際完成時間未知')),label
  p.tap('[data-source="11"]');p.tap('#goSource')
  assert p.evaluate("dkey(current)==='2026-12-09'&&baseline===localStorage.getItem(LS_KEY)") and p.evaluate('baseline')==before
  p.fill('#noteInput','茶樣 5 盒🌿')
  p.evaluate("""()=>{input.dispatchEvent(new CompositionEvent('compositionstart'));input.form.requestSubmit();r105Route('2026-12-10',1)}""")
  assert p.evaluate("events.at(-1).result==='blocked'&&dkey(current)==='2026-12-09'") and p.evaluate('baseline')==before
  p.evaluate("input.dispatchEvent(new CompositionEvent('compositionend'))")
  p.tap('#addBtn')
  expect(p.locator('#noteInput')).to_have_value('')
  p.reload();assert p.evaluate('window.noteOnceReady')
  assert p.evaluate("store['2026-12-09'].filter(n=>n.text==='茶樣 5 盒🌿').length===1&&!events.some(e=>e.event==='queryPlan'||e.event==='queryStatus')")
  print(w,'PASS G27 Q25 and synthetic IME / route / cold reload')
  p.close()
 b.close()
