from chrome_common import *
core=sys.argv[1]
HOLD="""(()=>{const real=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){const r=real.call(this,k,v);
 if(window.__hold&&k===LS_KEY){window.__hold=false;const t=performance.now();while(performance.now()-t<4000);}return r}})();"""
with sync_playwright() as pw,tempfile.TemporaryDirectory(prefix='no-h1-') as prof:
    L=Lab(pw,core,prof);print('boot',L.boot(init=HOLD));L.add('已確認')
    print('before',L.state())
    L.p.evaluate("window.__hold=true");L.p.fill('#noteInput','未確認')
    L.p.evaluate("setTimeout(()=>document.querySelector('#addBtn').click(),50)")
    time.sleep(1.2)
    own=L.pids();print('own renderers',len(own))
    for pid in own:os.kill(pid,signal.SIGKILL)   # WebView content process death, browser survives
    time.sleep(.6);L.p=L.c.new_page();L.p.set_default_timeout(6000)
    L.p.add_init_script("window.events=[];window.ReactNativeWebView={postMessage:x=>events.push(JSON.parse(x))};")
    print('reload',L.load(),L.state())
    L.p.locator('.check').first.click();L.idle();print('check  ->',L.state())
    if L.p.locator('#retrySave').is_visible():
        L.p.click('#retrySave');time.sleep(.5);L.idle();print('retry  ->',L.state())
    L.close();L=Lab(pw,core,prof);print('cold',L.boot(),L.state())
    L.add('再新增');print('add    ->',L.state(),'input kept:',L.p.input_value('#noteInput'))
    L.close()
