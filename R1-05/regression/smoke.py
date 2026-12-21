from playwright.sync_api import sync_playwright
import json,hashlib,time,sys
from pathlib import Path
src=Path('../index.html').resolve()
def start(w=393,h=852):
 global b
 b=pl.chromium.launch()
 p=b.new_page(viewport={'width':w,'height':h},timezone_id='Asia/Taipei',has_touch=True,is_mobile=True)
 p.set_default_timeout(5800)
 p.clock.install(time='2026-12-17T01:41:00Z')
 p.on('pageerror',lambda e:print('ERROR',e,e.stack[:355],flush=True))
 p.goto(src.as_uri());assert p.evaluate('window.noteOnceReady')
 return p
def seed(p):
 data=json.load(open('green-fixtures.json'))['notes']
 p.evaluate("""async data=>{store={};uid=22;for(const r of data){
 const n={id:r.id,text:r.text,done:r.done,detail:{orig:r.orig||r.day,priv:!!r.priv,park:!!r.park}};
 for(const k of ['created','remind','doneAt'])if(r[k])n.detail[k]=new Date(r[k].replace(' ','T')+':00+08:00').toISOString();
 (store[r.day]??=[]).push(n)
 }if(!(await commitChange()))throw Error('seed');await renderDay(0)}""",data)
def shot(p,t):p.wait_for_timeout(430);p.screenshot(path='proof/'+t+'.png')
if __name__=='__main__':
 with sync_playwright() as pl:
  for w,h in [(320,536),(393,852)]:
   p=start(w,h);print(p.evaluate('[storageState,uid]'));shot(p,'first'+str(w));seed(p);shot(p,'home'+str(w));p.tap('#prefs104');shot(p,'settings'+str(w));b.close()
