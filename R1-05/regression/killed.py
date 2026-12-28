"""真的把瀏覽器程序強制終止，草稿一個字都不能少。只驗桌面 Chromium，不代表手機。"""
import json,os,signal,subprocess,sys,tempfile,time
from playwright.sync_api import sync_playwright
from smoke import src
def start(pl,home):
 c=pl.chromium.launch_persistent_context(home,viewport={'width':393,'height':852},timezone_id='Asia/Taipei',has_touch=True,is_mobile=True)
 p=c.pages[0];p.set_default_timeout(8000);p.goto(src.as_uri());assert p.evaluate('window.noteOnceReady');return c,p
def kill(home):
 for line in subprocess.run(['ps','-eo','pid,args'],capture_output=True,text=True).stdout.splitlines():
  if '--user-data-dir='+home in line:
   try:os.kill(int(line.split()[0]),signal.SIGKILL)
   except ProcessLookupError:pass
with sync_playwright() as pl:
 with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
  rows=[];text=''
  for n,rest in enumerate((.3,.3,1,1,3,3,.3,.3)):
   c,p=start(pl,home);back=p.evaluate('input.value')
   rows.append({'輪':n,'終止前':len(text),'重開後':len(back)});print(json.dumps(rows[-1],ensure_ascii=False),flush=True)
   p.tap('#noteInput');p.keyboard.press('End');p.keyboard.type('第%d輪'%n,delay=40);text=p.evaluate('input.value')
   time.sleep(rest);kill(home);time.sleep(.4)
   try:c.close()
   except Exception:pass
  c,p=start(pl,home);back=p.evaluate('input.value');rows.append({'輪':len(rows),'終止前':len(text),'重開後':len(back)});print(json.dumps(rows[-1],ensure_ascii=False),flush=True)
  c.close();assert all(r['終止前']==r['重開後'] for r in rows) and len(text)==24,'強制終止後草稿少了字'
print('PASS killed')
