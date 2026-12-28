"""Every interrupted change must leave a way back to a writable library. Synthetic data only."""
import smoke as S
from smoke import *
import traceback
name='recovery'
root=Path('proof')/name;root.mkdir(exist_ok=True)
report={'sha':hashlib.sha256(src.read_bytes()).hexdigest(),'tests':{}}
def wait(js):
 for i in range(100):
  if e(js):return
  p.wait_for_timeout(40)
 raise AssertionError(js)
def tap(q):p.locator(q).first.tap()
def idle():wait('!submitting')
def add(text):p.fill('#noteInput',text);tap('#addBtn');wait("!submitting&&input.value===''")
def writable():
 idle();assert e("storageState==='ready'&&!pendingMutation&&!pendingAdd"),e('storageState')
 before=e("Object.values(store).flat().length");e("gotoDate(today,false)");add('之後仍可新增')
 assert e("Object.values(store).flat().length")==before+1
 p.reload();assert e('window.noteOnceReady') and e("Object.values(store).flat().some(n=>n.text==='之後仍可新增')")
def go(day):e("gotoDate(parseKey('%s'),false)"%day);idle()
def frequency(choice):
 tap('.note-text');p.wait_for_timeout(400);tap('#freqOpen');tap(choice);tap('#freqApply');tap('#editSave');idle();p.wait_for_timeout(400)
def full(on=True):
 # Only this page object refuses writes to the main library.
 p.evaluate("on=>{window.realSet??=Storage.prototype.setItem;const real=window.realSet;Storage.prototype.setItem=on?function(k,v){if(k===LS_KEY)throw new DOMException('synthetic','QuotaExceededError');return real.call(this,k,v)}:real}",on)
def q15stop_before_start():
 # 未來才開始的週期，把首筆移到更早的日子後停止重複
 go('2026-12-22');add('澆水');frequency('#freqDaily')
 e("moveNote(peek(current)[0].id,parseKey('2026-12-18'))");idle();go('2026-12-18')
 frequency('#freqNone')
 assert e("storageState==='ready'&&!pendingMutation"),e("document.querySelector('#saveMessage').textContent")
 assert e("peek(parseKey('2026-12-18')).length")==1
 for day in ('2026-12-17','2026-12-19','2026-12-22','2026-12-23'):
  go(day);assert e('peek(current).length')==0,day
 e("readLibrary(baseline)");writable()
def q03discard_when_storage_stays_full():
 add('原本的內容');full()
 tap('.note-text');p.fill('#editTa','改到一半');tap('#editSave');idle()
 before=e('baseline');wait('!!pendingMutation')
 tap('#retrySave');idle();p.wait_for_timeout(300);assert e('!!pendingMutation'),'retry still fails while storage is full'
 tap('#dropSave');p.wait_for_selector('#keepMutation');p.wait_for_timeout(400);tap('#keepMutation');assert e('!!pendingMutation'),'closing the question keeps the change'
 p.wait_for_timeout(400);tap('#dropSave');p.wait_for_selector('#discardMutation');p.wait_for_timeout(400);tap('#discardMutation');idle();p.wait_for_timeout(400)
 assert e("storageState==='ready'&&!pendingMutation") and e('baseline')==before
 assert not e("document.querySelector('#find104').disabled") and p.locator('#dropSave').is_hidden()
 full(False);writable()
def q14unusable_proposal_has_exit():
 # 任何日後才發現不合規的保留內容，都不能讓重試按鈕失去作用
 add('原本的內容');before=e('baseline')
 e("()=>{const x=JSON.parse(baseline);x.store[dkey(today)][0].id=0;pendingMutation={before:baseline,proposed:JSON.stringify(x)};showStorage()}")
 tap('#retrySave');p.wait_for_selector('#discardMutation');p.wait_for_timeout(400);tap('#discardMutation');idle();p.wait_for_timeout(400)
 assert e('baseline')==before;writable()
def q14layout():
 add('一則');full();tap('.note-text');p.fill('#editTa','改');tap('#editSave');idle();wait('!!pendingMutation');p.wait_for_timeout(400)
 for w in (320,393):
  p.set_viewport_size({'width':w,'height':720});p.wait_for_timeout(250);p.screenshot(path=root/('pending%d.png'%w))
  assert e("document.documentElement.scrollWidth<=innerWidth")
  for q in ('#retrySave','#dropSave'):
   box=p.locator(q).bounding_box();assert box['height']>=44 and box['x']>=0 and box['x']+box['width']<=w,(q,box)
def q10move_sheet_closes():
 # 拖到「選日期」後點選日期，移動完成即回到記事頁，下一次點擊不得再搬一次
 add('只搬一次');e("()=>{pendingMove=peek(current)[0];openDateSheet('move',current)}");p.wait_for_timeout(400)
 tap('#dgrid .dcell[data-d="25"]');idle();p.wait_for_timeout(500)
 assert e("peek(parseKey('2026-12-25')).length===1&&peek(today).length===0")
 assert not e('sheetOpen') and e('pendingMove===null') and '已移到' in p.inner_text('#toastMsg')
 writable()
def lose_server():
 # WebKit 的儲存程序被回收時，已開啟的連線仍在，但每筆交易都會中止。
 e("""()=>{const dead=journal,real=IDBDatabase.prototype.transaction;IDBDatabase.prototype.transaction=function(...a){
  const t=real.apply(this,a);if(this===dead)queueMicrotask(()=>{try{t.abort()}catch{}});return t}}""")
def retry_until_saved():
 for i in range(2):
  if p.locator('#retrySave').is_visible():tap('#retrySave');idle();p.wait_for_timeout(300)
def q14closed_connection():
 add('既有');e('journal.close()');add('背景回來後新增')
 e('journal.close()');tap('.check');idle();retry_until_saved()
 assert e("peek(today).map(n=>[n.text,n.done])")==[['既有',True],['背景回來後新增',False]];writable()
def q14lost_server_add_once():
 add('既有');lose_server();p.fill('#noteInput','只能有一筆');tap('#addBtn');idle()
 retry_until_saved()
 assert e("peek(today).map(n=>n.text)")==['既有','只能有一筆'] and e("input.value")=='';writable()
def q14lost_server_change_once():
 add('既有');lose_server();tap('.check');idle();retry_until_saved()
 assert e("peek(today).map(n=>[n.text,n.done])")==[['既有',True]];writable()
def q04draft_survives_process():
 # 頁面程序被回收或 App 被關閉時，草稿與所屬日期都要留著，送出後才清除
 p.fill('#noteInput','寫到一半');go('2026-12-20');p.fill('#noteInput','另一天的草稿')
 p.on('dialog',lambda d:d.accept());p.reload();assert e('window.noteOnceReady')
 assert e('input.value')=='寫到一半' and e("Object.values(store).flat().length")==0,'a draft is never stored as a note'
 tap('#addBtn');wait("!submitting&&input.value===''")
 go('2026-12-20');assert e('input.value')=='另一天的草稿'
 p.fill('#noteInput','');p.reload();assert e('window.noteOnceReady');assert not e('drafts.size') and e("peek(today).map(n=>n.text)")==['寫到一半']
 assert '草稿' not in e("JSON.stringify(buildExport(snapshot(),new Date().toISOString()))");writable()
def q04other_day_draft_is_reachable():
 e("()=>{window.sent=[];window.ReactNativeWebView={postMessage:x=>{x=JSON.parse(x);if(!x.copy)sent.push(x)}}}")
 go('2026-12-15');p.fill('#noteInput','前天寫到一半');go('2026-12-17')
 p.on('dialog',lambda d:d.accept());p.reload();assert e('window.noteOnceReady')
 p.wait_for_timeout(400);assert '12月15日還有草稿' in p.inner_text('#toastMsg');tap('#toastBtn');p.wait_for_timeout(350)
 assert e("dkey(current)==='2026-12-15'&&input.value==='前天寫到一半'")
 e("()=>{window.sent=[];window.ReactNativeWebView={postMessage:x=>{x=JSON.parse(x);if(!x.copy)sent.push(x)}};gotoDate(today,false);document.activeElement.blur();r105Back()}")
 assert p.locator('[data-draft="2026-12-15"]').count()==1 and not e("sent.some(x=>x.event==='exitHome')")
 p.wait_for_timeout(400);tap('#leaveNow');assert e("sent.at(-1).event==='exitHome'") and e('drafts.size')==1
 p.wait_for_timeout(400);e('r105Back()');p.wait_for_timeout(400);tap('[data-draft]');p.wait_for_timeout(350);assert e("dkey(current)==='2026-12-15'")
 p.fill('#noteInput','');e("()=>{delete window.ReactNativeWebView}");writable()
def q04sent_draft_is_not_offered_again():
 # iOS 實測：記事已存好，程序在草稿清除落盤前被終止，重開後輸入欄還留著同一段文字，再按一次就重複
 p.fill('#noteInput',' 已經送出的 ');stale=e("localStorage.getItem(DRAFT_KEY)");assert stale
 p.clock.set_fixed_time('2026-12-17T01:41:05Z');tap('#addBtn');wait("!submitting&&input.value===''")
 # 之後對草稿的寫入都沒有落盤，等同程序在清除前被終止
 e("""raw=>{localStorage.setItem(DRAFT_KEY,raw);for(const f of ['setItem','removeItem']){const real=Storage.prototype[f];
  Storage.prototype[f]=function(k,...v){if(k!==DRAFT_KEY)return real.call(this,k,...v)}}}""",stale)
 p.reload();assert e('window.noteOnceReady')
 assert e('input.value')=='' and not e('drafts.size') and e('localStorage.getItem(DRAFT_KEY)') is None
 assert e("peek(today).map(n=>n.text)")==['已經送出的']
 # 送出之後才又寫的同一段文字是新的草稿，必須留著。別天的草稿、只差一個字的草稿也一樣
 p.clock.set_fixed_time('2026-12-17T01:41:09Z');p.fill('#noteInput','已經送出的');go('2026-12-20');p.fill('#noteInput','已經送出的 2')
 p.on('dialog',lambda d:d.accept());p.reload();assert e('window.noteOnceReady')
 assert e('input.value')=='已經送出的' and e('draftDays()')==['2026-12-17','2026-12-20'];writable()
def other_version(uid):
 # 另一個版本直接改寫主庫，日誌不知情
 p.evaluate("uid=>{const x={v:1,uid,store:{'2026-12-17':[{id:uid-1,text:'另一版寫的',done:false}]},routines:[],themePref:null,noteTheme:'green',hintShown:true,lastRollAsk:null};localStorage.setItem(LS_KEY,JSON.stringify(x))}",uid)
 p.reload();assert e('window.noteOnceReady')
def texts():return e("Object.values(store).flat().map(n=>n.text).sort()")
def undo_last():
 e('openDataSheet()');tap('#undoRestore');p.wait_for_selector('#importGo');p.wait_for_timeout(400);tap('#importGo');p.wait_for_selector('#restoreSuccess')
def q21two_libraries():
 p.on('dialog',lambda d:d.accept())
 for uid,pick,chosen,other in ((30,'#keepScreen',['另一版寫的'],['受保護','受保護二']),(40,'#useCopy',['受保護','受保護二'],['另一版寫的'])):
  e("async()=>{const n=structuredClone(snapshot());n.store={};const r=JSON.stringify(n);const d=await replaceVerified({before:baseline,proposed:r,data:readLibrary(r)});if(d)applyRestored(d,r)}")
  add('受保護');add('受保護二');other_version(uid)
  assert texts()==['另一版寫的'],texts();assert '兩份' in p.inner_text('#saveMessage');assert e("document.querySelector('#addBtn').disabled")
  tap('.check');p.wait_for_timeout(200);assert not e('peek(today)[0].done') and not e("document.querySelector('#find104').disabled")
  tap('#retrySave');p.wait_for_timeout(450);p.screenshot(path=root/'two-libraries.png')
  assert '1 則記事' in p.inner_text('#sheet') and '2 則記事' in p.inner_text('#sheet')
  tap('#xclose');p.wait_for_timeout(400);assert texts()==['另一版寫的'],'deciding later changes nothing'
  tap('#retrySave');p.wait_for_timeout(400);tap(pick);idle();p.wait_for_timeout(500)
  assert texts()==chosen,texts();undo_last();assert texts()==other;writable()
def q14missing_library():
 p.on('dialog',lambda d:d.accept())
 e("()=>{const x={v:1,uid:2,store:{'2026-12-17':[{id:1,text:'舊版既有',done:false}]},routines:[],themePref:null,noteTheme:'green',hintShown:true,lastRollAsk:null};indexedDB.deleteDatabase(LS_KEY+'.add-recovery');localStorage.setItem(LS_KEY,JSON.stringify(x));journal.close()}")
 p.wait_for_timeout(200);p.reload();assert e('window.noteOnceReady');add('升級後新增');e("localStorage.removeItem(LS_KEY)");p.reload()
 assert not e('window.noteOnceReady') and e("storageState==='missing'&&localStorage.getItem(LS_KEY)===null"),'never replaced without consent'
 tap('#retrySave');p.wait_for_selector('#rebuildCopy');p.wait_for_timeout(400);assert '2 則記事' in p.inner_text('#sheet')
 tap('#rebuildCopy');wait("storageState==='ready'");p.wait_for_timeout(400);assert texts()==['升級後新增','舊版既有'],texts();writable()
def q14damaged_library():
 p.on('dialog',lambda d:d.accept());add('保護中');p.evaluate("x=>localStorage.setItem(LS_KEY,x)",'{"v":9,壞掉');p.reload()
 assert not e('window.noteOnceReady') and e("storageState==='invalid'")
 tap('#retrySave');p.wait_for_selector('#rebuildCopy');p.wait_for_timeout(400);p.screenshot(path=root/'damaged.png');tap('#rebuildCopy');wait("storageState==='ready'");p.wait_for_timeout(400)
 assert texts()==['保護中'];e('openDataSheet()');p.wait_for_selector('#damagedBtn');p.wait_for_timeout(400)
 with p.expect_download() as d:tap('#damagedBtn')
 assert json.load(open(d.value.path()))['damaged']==['{"v":9,壞掉'];tap('#dataBack');p.wait_for_timeout(400);writable()
def journal_edit(js):
 # 直接改日誌，模擬紀錄毀損。rows 是目前所有紀錄。
 e("""async js=>{await openJournal();const keys=(await slotOperation(false,t=>t.getAllKeys())).result,rows=(await slotOperation(false,t=>t.getAll())).result;
  await slotOperation(true,t=>{js==='gap'?t.delete(keys[rows.findIndex(r=>r.text==='乙')]):rows.forEach((r,i)=>{if(js==='after'&&r.text==='乙')t.put({...r,after:'f'.repeat(64)},keys[i]);if(js==='slot'&&r.kind==='mutation')t.put({...r,newHash:'f'.repeat(64)},keys[i])})})}""",js)
def relink(shown):
 p.on('dialog',lambda d:d.accept());p.reload();assert not e('window.noteOnceReady') and e("storageState==='journal'"),e('storageState')
 p.wait_for_selector('#relink');p.wait_for_timeout(400);text=p.inner_text('#sheet')
 for x in shown:assert x in text,(x,text)
 return text
def old_library(js):p.evaluate("raw=>localStorage.setItem(LS_KEY,raw)",js)
def q22gap_in_added_notes():
 # 主庫退回較早的內容，中間一筆的紀錄又不見了。後面那筆不能安靜消失，之後也要能繼續寫。
 for checkpoint in (False,True):
  if checkpoint:tap('.check');idle()
  start=e('uid');add('甲');early=e('baseline');add('乙');add('丙');journal_edit('gap');old_library(early)
  text=relink(['丙']);assert '乙' not in text;tap('#xclose');p.wait_for_timeout(400);assert e('localStorage.getItem(LS_KEY)')==early,'deciding later changes nothing'
  tap('#retrySave');p.wait_for_selector('#relink');p.wait_for_timeout(400);tap('#relink');wait("storageState==='ready'&&!submitting");p.wait_for_timeout(500)
  got=e("peek(today).map(n=>n.text)");assert '甲' in got and '丙' in got and '乙' not in got,got;writable()
 e('openDataSheet()');p.wait_for_selector('#damagedBtn')
def q22added_note_does_not_match():
 add('甲');early=e('baseline');add('乙');add('丙');journal_edit('after');old_library(early);relink(['乙','丙']);full()
 tap('#relink');wait("document.querySelector('#copyStatus')?.textContent");assert e('localStorage.getItem(LS_KEY)')==early;full(False)
 tap('#relink');wait("storageState==='ready'&&!submitting");p.wait_for_timeout(500);assert e("peek(today).map(n=>n.text)")==['甲','乙','丙'];writable()
def q22library_changes_while_explaining():
 # 說明開著時，另一頁把記事改了。不能用說明當時的內容蓋掉。
 add('甲');early=e('baseline');add('乙');journal_edit('after');old_library(early);relink(['乙'])
 other=e("()=>{const x=JSON.parse(localStorage.getItem(LS_KEY));x.store[dkey(today)].push({id:x.uid++,text:'另一頁剛寫的',done:false});const raw=JSON.stringify(x);localStorage.setItem(LS_KEY,raw);return raw}")
 tap('#relink');p.wait_for_timeout(900);assert e('localStorage.getItem(LS_KEY)')==other,'never overwrite what was not shown'
 wait("storageState==='journal'&&!!document.querySelector('#relink')||storageState==='ready'")
def q22checkpoint_does_not_match():
 add('甲');tap('.check');idle();add('乙');before=e('baseline');journal_edit('slot');relink(['2 則記事']);tap('#relink');wait("storageState==='ready'&&!submitting");p.wait_for_timeout(500)
 assert e("peek(today).map(n=>[n.text,n.done])")==[['甲',True],['乙',False]] and e('baseline')==before;writable()
def q22a_bad_copy_never_replaces():
 p.on('dialog',lambda d:d.accept());add('甲');p.evaluate("x=>localStorage.setItem(LS_KEY,x)",'{壞掉');p.reload();assert not e('window.noteOnceReady')
 assert e("rebuildFromCopy('{更壞')") is False and e('localStorage.getItem(LS_KEY)')=='{壞掉' and e("storageState==='invalid'")
def q22drafts_ignore_the_clock():
 # 手機時間往回調：剛送出的不能再出現，重新打的同一句不能不見。
 stop="""()=>{for(const f of ['setItem','removeItem']){const real=Storage.prototype[f];Storage.prototype[f]=function(k,...v){if(k!==DRAFT_KEY)return real.call(this,k,...v)}}}"""
 p.on('dialog',lambda d:d.accept());p.clock.set_fixed_time('2026-12-17T05:00:00Z');p.fill('#noteInput','買咖啡');e(stop);p.clock.set_fixed_time('2026-12-17T03:00:00Z');tap('#addBtn');wait("!submitting&&input.value===''")
 p.reload();assert e('window.noteOnceReady') and e('input.value')=='' and not e('drafts.size'),e('[...drafts]')
 p.clock.set_fixed_time('2026-12-17T02:00:00Z');p.fill('#noteInput','買咖啡');p.reload();assert e('window.noteOnceReady') and e('input.value')=='買咖啡';writable()
def lose_drafts(rows=None,turn=None):
 # 等同程序在網頁儲存區寫進手機之前被終止：重開後那一份是舊的，或整個不見。之後的寫入也都沒有落盤
 e('draftSaved');e("""([rows,turn])=>{const real=Storage.prototype,set=real.setItem,cut=real.removeItem,mine=k=>k===DRAFT_KEY||k===DRAFT_KEY+'.turn';
  for(const [k,v] of [[DRAFT_KEY,rows&&JSON.stringify(rows)],[DRAFT_KEY+'.turn',turn&&String(turn)]])v?set.call(localStorage,k,v):cut.call(localStorage,k);
  real.setItem=function(k,...v){if(!mine(k))return set.call(this,k,...v)};real.removeItem=function(k){if(!mine(k))return cut.call(this,k)};
  indexedDB.open=()=>{throw Error('process gone')}}""",[rows,turn])
def reopen():
 p.reload();assert e('window.noteOnceReady')
def q24draft_survives_a_forced_stop():
 # Android 實測：剛寫完就被強制關閉，草稿會少最後幾個字，或整段不見
 p.on('dialog',lambda d:d.accept())
 p.fill('#noteInput','寫到一半');go('2026-12-20');p.fill('#noteInput','另一天的草稿');lose_drafts();reopen()
 assert e('input.value')=='寫到一半' and e('draftDays()')==['2026-12-17','2026-12-20'],e('[...drafts]')
 p.fill('#noteInput','寫到一半，再加幾個字');lose_drafts([['2026-12-17','寫到一半，再',6,6,1]],2);reopen()
 assert e('input.value')=='寫到一半，再加幾個字' and e('draftDays()')==['2026-12-17','2026-12-20'],e('[...drafts]')
 assert e('input.selectionStart')==10
 # 已經清空的草稿不能因為另一份還在就回來
 p.fill('#noteInput','');e("gotoDate(parseKey('2026-12-20'),false)");p.fill('#noteInput','');e('draftSaved');reopen()
 assert e('input.value')=='' and not e('drafts.size');writable()
def q24sent_draft_stays_sent():
 # 記事已存好，兩份草稿都還是送出前的樣子
 p.on('dialog',lambda d:d.accept());p.fill('#noteInput','只能有一則');e('draftSaved')
 e("""()=>{const mine=k=>k===DRAFT_KEY||k===DRAFT_KEY+'.turn';for(const f of ['setItem','removeItem']){const real=Storage.prototype[f];Storage.prototype[f]=function(k,...v){if(!mine(k))return real.call(this,k,...v)}}
  const read=draftCopy;draftCopy=v=>v?Promise.reject(Error('process gone')):read()}""")
 tap('#addBtn');wait("!submitting&&input.value===''")
 assert e("localStorage.getItem(DRAFT_KEY)") and e("draftCopy().then(x=>x.rows.length)")==1
 reopen();assert e('input.value')=='' and not e('drafts.size') and e("peek(today).map(n=>n.text)")==['只能有一則']
 e('draftSaved');assert e("draftCopy().then(x=>x.rows.length)")==0;writable()
def q24newer_page_storage_wins():
 # 另一份寫不進去時，仍以網頁儲存區較新的內容為準
 p.on('dialog',lambda d:d.accept());p.fill('#noteInput','舊的');e('draftSaved');e("()=>{draftCopy=()=>Promise.reject(Error('storage'))}")
 p.fill('#noteInput','新的內容');e('draftSaved');reopen();assert e('input.value')=='新的內容';writable()
def q24typing_before_the_draft_is_back():
 # 讀回草稿前就開始打字，接在找回的草稿後面。資料庫打不開也不能擋住開啟
 p.on('dialog',lambda d:d.accept());p.fill('#noteInput','買燕麥奶');lose_drafts([['2026-12-17','買燕',2,2,1]])
 p.add_init_script("""(()=>{const real=indexedDB.open.bind(indexedDB);window.slow=1200;indexedDB.open=(name,...v)=>{if(!name.endsWith('.drafts')||!window.slow)return real(name,...v);
  if(window.slow<0)throw Error('storage');const fake={};setTimeout(()=>{const open=real(name,...v);for(const k of ['onupgradeneeded','onsuccess','onerror','onblocked'])open[k]=x=>{fake.result=open.result;fake[k]?.(x)}},window.slow);return fake}})()""")
 p.reload();p.wait_for_function("typeof input!=='undefined'&&input.value==='買燕'");e("()=>{input.value+='兩瓶';input.dispatchEvent(new Event('input'))}")
 assert e('window.noteOnceReady') and e('input.value')=='買燕麥奶兩瓶',e('input.value')
 e("()=>{window.slow=0}");tap('#addBtn');wait("!submitting&&input.value===''");assert e("peek(today).map(n=>n.text)")==['買燕麥奶兩瓶']
def q24late_copy_waits_for_the_note_being_saved():
 # 讀得比開啟還慢時，不能插進正在存的那一則；找回的字比送出的多，就留在輸入欄
 p.on('dialog',lambda d:d.accept());p.fill('#noteInput','買燕麥奶');lose_drafts([['2026-12-17','買燕',2,2,1]])
 p.add_init_script("""(()=>{const real=indexedDB.open.bind(indexedDB);window.held=[];indexedDB.open=(name,...v)=>{if(!name.endsWith('.drafts')||!window.held)return real(name,...v);
  const fake={};window.held.push(()=>{const open=real(name,...v);for(const k of ['onupgradeneeded','onsuccess','onerror','onblocked'])open[k]=x=>{fake.result=open.result;fake[k]?.(x)}});return fake}})()""")
 p.reload();assert e('window.noteOnceReady') and e('input.value')=='買燕'
 p.fill('#noteInput','買燕兩瓶');e("""()=>{const go=held;held=null;window.during=[];addNote();during.push(submitting);go.forEach(f=>f());const look=setInterval(()=>{if(submitting)during.push(input.value);else clearInterval(look)},5)}""")
 wait('!submitting');p.wait_for_timeout(400);e('draftSaved')
 assert e('during[0]') and set(e('during.slice(1)'))<={'買燕兩瓶',''},e('during')
 assert e("peek(today).map(n=>n.text)")==['買燕兩瓶'] and e('input.value')=='買燕麥奶',[e('input.value'),e('[...drafts]')]
 p.fill('#noteInput','');writable()
def q24drafts_work_without_the_second_copy():
 p.on('dialog',lambda d:d.accept());p.add_init_script("(()=>{const real=indexedDB.open.bind(indexedDB);indexedDB.open=(name,...v)=>{if(name.endsWith('.drafts'))throw Error('storage');return real(name,...v)}})()")
 reopen();p.fill('#noteInput','仍可寫草稿');reopen();assert e('input.value')=='仍可寫草稿';writable()
def q23says_when_storage_is_full():
 # 真的塞滿，不用替身。說清楚是滿了，刪掉舊的就能再寫。
 add('舊記事');add('要留的');e("()=>{for(const size of [1<<20,1<<16,1<<12,1<<8,1<<4,1]){for(;;)try{localStorage.setItem('fill',(localStorage.getItem('fill')||'')+'x'.repeat(size))}catch{break}}}")
 p.fill('#noteInput','放不下的這一則');tap('#addBtn');idle();p.wait_for_timeout(200);assert '空間滿了，文字已保留' in p.inner_text('#saveMessage') and e('input.value')=='放不下的這一則'
 e("localStorage.removeItem('fill')");tap('#retrySave');wait("!submitting&&input.value===''");assert e("peek(today).length")==3
 e("()=>{for(const size of [1<<20,1<<16,1<<12,1<<8,1<<4,1]){for(;;)try{localStorage.setItem('fill',(localStorage.getItem('fill')||'')+'x'.repeat(size))}catch{break}}}")
 tap('.note-text');p.wait_for_timeout(400);p.fill('#editTa','改成很長的內容'*20);tap('#editSave');idle();wait('!!pendingMutation');assert '空間滿了，這次變更沒有存下來' in p.inner_text('#saveMessage')
 p.wait_for_timeout(300);tap('#dropSave');p.wait_for_selector('#discardMutation');p.wait_for_timeout(400);tap('#discardMutation');idle();p.wait_for_timeout(400)
 e("deleteNote(peek(today)[0].id)");idle();assert e("storageState==='ready'&&!pendingMutation&&peek(today).length===2"),'deleting still works when full'
 e("localStorage.removeItem('fill')");writable()
def q23warns_before_it_is_full():
 e("()=>{store[dkey(addDays(today,-1))]=Array.from({length:44},(_,i)=>({id:uid++,text:'葉'.repeat(98000),done:true}));return commitChange()}");idle()
 assert .8<=e('roomUsed()')<.9,e('roomUsed()');p.reload();assert e('window.noteOnceReady');p.wait_for_timeout(500);assert '快滿了' in p.inner_text('#toastMsg');tap('#toastBtn');p.wait_for_selector('#room105');assert '快滿了' in p.inner_text('#room105')
 # iPhone 算位元組，有中文就只有一半。
 assert e("()=>{const raw='葉'.repeat(1000),ua=Object.getOwnPropertyDescriptor(Navigator.prototype,'userAgent');Object.defineProperty(navigator,'userAgent',{configurable:true,get:()=>'Mozilla/5.0 (iPhone) AppleWebKit/605.1.15 (KHTML, like Gecko)'});const a=[roomUsed(raw)*ROOM,roomUsed('a'.repeat(1000))*ROOM];delete navigator.userAgent;return [...a,roomUsed(raw)*ROOM].map(Math.round)}")==[2000,1000,1000]
def q22same_content_is_checked_once():
 # 檢查過的內容不重做。每次存檔最多重讀兩次、算一次摘要，內容仍然通過全部規則。
 for i in range(60):e("n=>{store[dkey(today)]??=[];store[dkey(today)].push({id:uid++,text:'墊高內容 '+n+'。'.repeat(80),done:false})}",i)
 for i in range(2):e("store[dkey(today)][1].done=!store[dkey(today)][1].done");assert e('commitChange()')
 got=e("""async()=>{let reads=0,sums=0;const real=readLibrary,sum=crypto.subtle.digest.bind(crypto.subtle);readLibrary=x=>{reads++;return real(x)};crypto.subtle.digest=(...a)=>{sums++;return sum(...a)};
  store[dkey(today)][0].done=true;const ok=await commitChange();readLibrary=real;return [ok,reads,sums]}""")
 assert got==[True,2,1],got;assert e("readLibrary(localStorage.getItem(LS_KEY)).store[dkey(today)][0].done");writable()
tasks={k:v for k,v in list(globals().items()) if k.startswith('q') and callable(v)}
with sync_playwright() as pl:
 S.pl=pl
 for key,fn in tasks.items():
  if len(sys.argv)>2 and key not in sys.argv[2:]:continue
  p=S.start();e=p.evaluate;errors=[];p.on('pageerror',lambda err:errors.append(str(err)))
  try:
   fn();assert not errors,errors;report['tests'][key]='PASS'
  except Exception:
   report['tests'][key]=traceback.format_exc()[-700:]
   try:p.screenshot(path=root/(key+'-failure.png'))
   except Exception:pass
  print(key,report['tests'][key][-240:],flush=True);S.b.close()
  (root/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
if any(v!='PASS' for v in report['tests'].values()):raise SystemExit(1)
