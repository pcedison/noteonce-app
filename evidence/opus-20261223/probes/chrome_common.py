import json,os,signal,sys,time,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ORIGIN='https://noteonce-r110-device.invalid/'
class Lab:
    """One disposable Chromium profile, synthetic data, no network."""
    def __init__(s,pw,core,profile,now='2026-12-17T01:41:00Z',init=''):
        s.pw=pw;s.html=json.loads((Path(core)/'src/r105.json').read_text())['html'];s.profile=profile;s.now=now;s.init=init;s.errors=[]
    def boot(s,init=None):
        s.c=s.pw.chromium.launch_persistent_context(s.profile,timezone_id='Asia/Taipei',viewport={'width':402,'height':874},has_touch=True)
        s.c.route('**/*',lambda r:r.fulfill(body=s.html,content_type='text/html') if r.request.url==ORIGIN else r.abort())
        s.p=s.c.pages[0];s.p.set_default_timeout(6000);s.p.clock.set_fixed_time(s.now)
        s.p.on('pageerror',lambda e:s.errors.append(str(e)))
        s.p.add_init_script("window.events=[];window.ReactNativeWebView={postMessage:x=>events.push(JSON.parse(x))};"+(init if init is not None else s.init))
        return s.load()
    def load(s):
        s.p.goto(ORIGIN);return s.p.evaluate('window.noteOnceReady')
    def pids(s,kind='renderer'):
        info=s.c.browser.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo']
        return [x['id'] for x in info if x['type']==kind]
    def add(s,t):
        s.p.fill('#noteInput',t);s.p.click('#addBtn');s.idle()
    def idle(s):s.p.wait_for_function("()=>!submitting")
    def state(s):return s.p.evaluate("()=>({state:storageState,pending:!!pendingMutation,add:!!pendingAdd,msg:document.querySelector('#saveMessage').textContent,rows:Object.values(store).flat().map(n=>n.text+(n.done?'✓':''))})")
    def close(s):
        try:s.c.close()
        except Exception:pass
