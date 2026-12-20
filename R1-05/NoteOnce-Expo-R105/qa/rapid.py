"""Two touches at one retry coordinate. Native IDB commit is real, notification may be gated.
The desktop QA suite additionally covers process restarts. Here only the page reloads.
"""
import hashlib,json,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from fixture import hook
root=Path(__file__).resolve().parents[1]
out=root/'evidence'/'rapid'
out.mkdir(parents=True,exist_ok=True)
origin='https://noteonce-r105-device.invalid/'
embedded=json.loads((root/'src/r105.json').read_text())
html=embedded['html'].encode()
sha=lambda raw:hashlib.sha256(raw).hexdigest()
assert sha(html)==embedded['sha256']
doc=dict(scope='Chromium, touch, Expo transport mock, isolated page reload.',sha256=sha(html),cases=[])
gate="""
(() => {
 const key='noteonce.r105.expo.device.20261219';
 const state=test.probe={hits:[],writes:0,hold:false,release:null};
 const set=Storage.prototype.setItem;
 Storage.prototype.setItem=function(k,v){
   const result=set.call(this,k,v);
   if(this===localStorage&&k===key)state.writes++;
   return result;
 };
 document.addEventListener('pointerdown',e=>{
   state.hits.push({trusted:e.isTrusted,target:e.target.id||e.target.tagName,at:e.timeStamp,x:e.clientX,y:e.clientY});
 },true);
 const proto=IDBTransaction.prototype;
 const d=Object.getOwnPropertyDescriptor(proto,'oncomplete');
 Object.defineProperty(proto,'oncomplete',{...d,set(callback){
   if(!state.hold||typeof callback!=='function'||this.mode!=='readwrite'||
      this.db.name!==key+'.add-recovery'||!this.objectStoreNames.contains('adds'))
      return d.set.call(this,callback);
   d.set.call(this,function(e){
     if(!state.hold||state.writes!==1)return callback.call(this,e);
     state.hold=false;
     state.release=()=>{state.release=null;callback.call(this,e)};
   });
 }});
})();
"""
with sync_playwright() as pl:
 browser=pl.chromium.launch(executable_path=sys.argv[1],args=['--disable-gpu','--disable-background-networking'])
 doc['browser']=browser.version
 for w,h in ((320,536),(360,676),(402,728)):
  for delay in [False,True]:
   context=browser.new_context(viewport=dict(width=w,height=h),has_touch=True,is_mobile=True,locale='zh-TW',timezone_id='Asia/Taipei',service_workers='block')
   page=context.new_page();page.set_default_timeout(5000)
   case=dict(width=w,height=h,delayed=delay,errors=[],network=[],checks=[],offsets={})
   doc['cases'].append(case)
   def route(r):
    if r.request.url==origin:r.fulfill(content_type='text/html',body=html)
    else:case['network'].append(r.request.url);r.abort()
   context.route('**/*',route)
   page.on('pageerror',lambda err:case['errors'].append(str(err)))
   page.clock.set_fixed_time('2026-12-17T01:41:00Z')
   page.add_init_script(hook+gate)
   e=page.evaluate
   def check(ok,msg):
    assert ok,msg
    case['checks'].append(msg)
   def wait(script):
    for i in range(120):
     if e(script):return
     page.wait_for_timeout(40)
    raise RuntimeError(script)
   def ready():wait("test.events.some(x=>x.event==='ready')")
   def saved():return e('localStorage.getItem(LS_KEY)')
   def snapshot(label):
    s=e("""() => ({
     writes:test.probe.writes,hits:test.probe.hits,draft:input.value,pending:submitting,sheetOpen,
     ids:Array.from(document.querySelectorAll('.note-card'),n=>+n.dataset.id),
     retry:!document.querySelector('#retrySave').hidden
    })""")
    case['offsets'][label]=e("()=>{const s=document.querySelector('#screen');return [s.scrollLeft,s.scrollTop]}")
    assert case['offsets'][label]==[0,0]
    s['savedHash']=sha(saved().encode());case[label]=s
    return s
   try:
    page.goto(origin);ready();before=saved()
    e('test.probe.writes=0')
    page.tap('#armSave');page.fill('#noteInput','記得寄文件');page.tap('#addBtn')
    wait("!submitting && !document.querySelector('#retrySave').hidden")
    s=snapshot('failed')
    check(s['draft']=='記得寄文件' and s['retry'] and saved()==before and s['writes']==0 and s['ids']==[2,1],'failed first attempt retains draft')
    rect=page.locator('#retrySave').bounding_box()
    x,y=[round(rect[k]+rect[size]/2) for k,size in [('x','width'),('y','height')]]
    e('flag=>{test.probe.hits=[];test.probe.hold=flag}',delay)
    page.touchscreen.tap(x,y);page.touchscreen.tap(x,y)
    if delay:
     wait('!!test.probe.release')
     e("document.querySelector('#inputBar').requestSubmit()")
     e('r105Reopen(1)');wait("test.events.at(-1).event==='blocked'")
     s=snapshot('paused')
     check(s['draft']=='記得寄文件' and s['pending'] and s['writes']==1 and not s['retry'] and s['ids']==[2,1],'one write pending, draft retained, reopen blocked')
     page.screenshot(path=out/f'{w}-paused.png')
     e('test.probe.release()')
    wait('!submitting && !input.value')
    page.wait_for_timeout(350);s=snapshot('settled')
    hits=s['hits']
    check(len(hits)==2 and hits[0]['target']=='retrySave' and all(a['trusted'] for a in hits) and hits[0]['x']==hits[1]['x'] and hits[0]['y']==hits[1]['y'],'two trusted touch events at original button center')
    raw=saved();rows=json.loads(raw)['store']['2026-12-17']
    check(s['ids']==[2,3,1] and s['writes']==1 and not s['sheetOpen'] and not s['retry'] and [z['text'] for z in rows].count('記得寄文件')==1,'one committed item, no extra panel')
    page.reload();ready();s=snapshot('reopened')
    check(saved()==raw and s['writes']==0 and s['ids']==[2,3,1] and not s['retry'] and not s['draft'],'reopen with same records and zero new writes')
    check(not case['errors'] and not case['network'],'no errors or network requests')
    case['status']='PASS'
    print(w,'delayed' if delay else 'normal','PASS',len(case['checks']),flush=True)
   except Exception as err:
    page.screenshot(path=out/f'{w}-error.png');print(w,str(err),flush=True);raise
   finally:
    context.close()
    (out/'results.json').write_text(json.dumps(doc,indent=2,ensure_ascii=False))
 browser.close()
