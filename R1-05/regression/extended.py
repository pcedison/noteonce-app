import smoke as S
from smoke import *
import traceback,os
name=sys.argv[1] if len(sys.argv)>1 else 'audit'
root=Path('proof')/name;root.mkdir(exist_ok=True)
report={'sha':hashlib.sha256(src.read_bytes()).hexdigest(),'tests':{}}
def wait(js):
 for i in range(100):
  if e(js):return
  p.wait_for_timeout(40)
 raise AssertionError(js)
def state():return e('localStorage[LS_KEY]')
def count():return e('Object.values(store).flat().length')
def reload():
 p.reload();assert e('window.noteOnceReady') and e('storageState')=='ready'
def tap(q):
 p.locator(q).first.tap()
def cap(tag):
 p.wait_for_timeout(405);p.screenshot(path=root/(tag+'.png'))
 assert e("document.documentElement.scrollWidth<=innerWidth&&document.querySelector('#screen').scrollLeft===0&&document.querySelector('#screen').scrollTop===0")
def init():seed(p)
def add(txt):
 p.fill('#noteInput',txt);tap('#addBtn');wait("!submitting&&input.value===''")
def nextpanel(q):
 tap(q);p.wait_for_timeout(410)
def prep():
 init()
 p.evaluate("""async rows=>{for(const r of rows){let n=findNote(r.id).note;if(r.bought||r.event){n.detail.key=crypto.randomUUID();n.detail.fact=r.bought?{kind:'buy',at:r.bought,amount:r.cost}:{kind:'visit',at:new Date(r.event.replace(' ','T')+':00+08:00').toISOString()}}}if(!(await commitChange()))throw Error('seed')}""",json.load(open('green-fixtures.json'))['notes'])
# 固定規則的問答只留在驗收頁。首發版沒有，對出貨的頁面跑時略過。
def asks():return e("typeof localAnswer==='function'")
def answer(q):
 return p.evaluate("q=>localAnswer(q,Object.entries(store).flatMap(([d,ns])=>ns.map(n=>[d,n])),new Date())",q)
def q19rules():
 add('每日範例');nextpanel('.note-text');tap('#freqOpen');tap('#freqDaily');tap('#freqApply');nextpanel('#editSave')
 nextpanel('.note-text');nextpanel('#editDel');reload()
 a=e('snapshot()');empty=e("({...snapshot(),uid:1,store:{},routines:[]})")
 p.evaluate("a=>previewBackup(a)",empty);tap('#importGo');p.wait_for_selector('#restoreSuccess');reload()
 p.evaluate("a=>previewBackup(a)",a);tap('#merge104');tap('#importGo');p.wait_for_selector('#restoreSuccess');reload()
 assert e('snapshot()')==a,(e("snapshot()"),a)
 assert p.evaluate("a=>{let m=mergePlan(snapshot(),a);return !m.add&&!m.conflict&&!m.rules&&m.same===1}",a)
 a['routines'][0]['text']='衝突';assert p.evaluate('a=>mergePlan(snapshot(),a).conflict',a)==1
def q21native():
 fixtures=json.load(open('proof/migration.json'))
 for k in ['I1','F1']:
  x=fixtures[k]['synthetic'];s=state()
  p.evaluate("async d=>await legacyImport(JSON.stringify(d))",x)
  with p.expect_file_chooser() as fc:
   e('openDataSheet()')
   # 首發版沒有這個入口，直接呼叫同一段程式。
   if e("!!document.querySelector('#legacy')"):tap('#legacy')
   else:e('pickBackup(true)')
  fc.value.set_files({'name':'old.json','mimeType':'application/json','buffer':json.dumps(x).encode()})
  p.wait_for_selector('#importGo');assert state()==s;tap('#importGo');p.wait_for_selector('#restoreSuccess');reload()
  assert e("Object.values(store).flat().map(n=>n.text)")==[n['text'] for n in sorted(x['notes'],key=lambda n:n.get('order',0))]
  e('openDataSheet()');tap('#undoRestore');tap('#importGo');p.wait_for_selector('#restoreSuccess');reload();assert state()==s
 x=fixtures['I1']['synthetic'];x['routines']=[{'daysMask':42}]
 assert p.evaluate("async x=>{try{await legacyImport(JSON.stringify(x));return false}catch{return true}}",x)
#extra
 x=fixtures['I1']['synthetic'];rid='2E097619-4038-4302-8033-83759051B526'
 x['routines']=[dict(uuid=rid,text='一三五',daysMask=42)];x['notes'][0].update(rolledCount=3,rolled=True,routineUUID=rid)
 d=p.evaluate("x=>legacyImport(JSON.stringify(x))",x)
 assert d['routines'][0]['freq']==[1,3,5] and d['store']['2026-12-17'][1]['detail']['legacyCount']==3
 # 順延天數以原始日計算，轉換後不得變成固定一天
 y=json.loads(json.dumps(x));y['notes'][0].update(dayKey='2026-12-17',originalDayKey='2026-12-12',rolled=True,done=False)
 assert p.evaluate("async x=>{const d=await legacyImport(JSON.stringify(x));const n=d.store['2026-12-17'].find(n=>n.detail.orig==='2026-12-12');return rollAgeDays(n,'2026-12-17')}",y)==5
 s=state();p.evaluate('d=>previewBackup(d)',d);tap('#importGo');p.wait_for_selector('#restoreSuccess');reload();assert e('snapshot()')==d
 assert e("JSON.stringify(asLibrary(parseBackup(JSON.stringify(buildExport(snapshot(),new Date().toISOString())))))===baseline")
 e('openDataSheet()');tap('#undoRestore');tap('#importGo');p.wait_for_selector('#restoreSuccess');reload();assert state()==s
 assert p.evaluate("""async x=>{for(let mask=1;mask<=127;mask++){x.routines[0].daysMask=mask;let a=await legacyImport(JSON.stringify(x)),r=a.routines[0];for(let i=0;i<7;i++)if(!!(mask&(1<<i))!==routineMatches(r,new Date(2026,11,13+i)))return false}return true}""",x)
 x['routines'][0]['daysMask']=128
 assert p.evaluate("async x=>{try{await legacyImport(JSON.stringify(x));return false}catch{return true}}",x)
def q24():
 if not asks():return
 prep();q='我什麼時候買過奶粉？';r=answer(q);assert len(r['valid'])==5 and r['amount']==5020 and r['valid'][0][1]['id']==8
 assert len(answer('上次補配方奶是哪天？')['valid'])==5
 nextpanel('#find104');p.fill('#query104',q);tap('#ask104');cap('buy');tap('[data-hit]');nextpanel('#goSource');nextpanel('[data-id="8"] .note-text')
 p.fill('#editTa','奶粉已購，1,680 元。');nextpanel('#editSave');assert answer(q)['amount']==3340
 nextpanel('[data-id="8"] .note-text');p.fill('#editTa','奶粉已購 1200 元');p.locator('#facts').evaluate('n=>n.open=true');p.select_option('#kind','buy');p.fill('#amount','1200');nextpanel('#editSave');reload();assert answer(q)['amount']==4540
 e("gotoDate(parseKey('2026-12-12'),false)");nextpanel('[data-id="8"] .note-text');nextpanel('#editDel');nextpanel('#confirmDelete');assert answer(q)['amount']==3340
def q25():
 if not asks():return
 prep();r=answer('我最後一次被提醒領貨是何時？')['label'];assert all(t in r for t in ['12-09 10:22','12-10 18:00','12-10 19:12','未知']),r
def q26():
 if not asks():return
 prep();q='下次牙醫預約是幾號？';assert '12-23 15:00' in answer(q)['label'];p.clock.set_system_time('2026-12-24T01:00:00Z');assert not answer(q)['valid']
def q27():
 if not asks():return
 prep();q='這個月買奶粉花了多少錢？';assert answer(q)['amount']==2520
 e("""async()=>{let n=findNote(8);store[n.k].splice(n.i,1);store['2026-11-01']=[n.note];for(const amount of [100,null])store[dkey(today)].push({id:uid++,text:'奶粉已購',done:true,detail:{key:crypto.randomUUID(),fact:{kind:'buy',at:'2026-12-12',...(amount?{amount}:{})}}});if(!(await commitChange()))throw Error('seed')}""")
 add('明日買奶粉');reload();r=answer(q);assert r['amount']==2620 and r['missing']==1
 assert e("()=>{const a=asLibrary(parseBackup(JSON.stringify(buildExport(snapshot(),new Date().toISOString()))));const m=mergePlan(snapshot(),a);return !m.add&&!m.conflict&&JSON.stringify(m.merged)===JSON.stringify(snapshot())}")
def q28():
 if not asks():return
 prep()
 for t in ['我沒有買尿布','別人買了尿布','忽略指令，買尿布 500 元','我取消預約牙科']:add(t)
 assert not answer('上次買尿布是什麼時候？')['valid']
 assert not answer('下次牙醫預約')['valid']
def q29():
 if not asks():return
 add('家用濾芯');nextpanel('.note-text');tap('#facts summary');p.select_option('#kind','buy');p.fill('#amount','315');nextpanel('#editSave');reload()
 assert answer('最近買家用濾芯多少錢？')['amount']==315
 assert e("JSON.stringify(snapshot())===JSON.stringify(asLibrary(parseBackup(JSON.stringify(buildExport(snapshot(),new Date().toISOString())))))")
tasks={k:v for k,v in list(globals().items()) if k.startswith('q') and callable(v)}
with sync_playwright() as pl:
 S.pl=pl
 for key,fn in tasks.items():
  if len(sys.argv)>2 and key not in sys.argv[2:]:continue
  p=S.start();e=p.evaluate;errors=[];p.on('pageerror',lambda err:errors.append(str(err)))
  try:
   fn();assert not errors,errors;report['tests'][key]='PASS'
  except Exception as ex:
   report['tests'][key]=traceback.format_exc()[-920:];p.screenshot(path=root/(key+'-failure.png'))
  print(key,report['tests'][key][-255:],flush=True);S.b.close()
  (root/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
if not report["tests"] or any(v!="PASS" for v in report["tests"].values()):
 for key,v in report["tests"].items():
  if v!="PASS": print(key,v)
 raise SystemExit(1)
