from smoke import *
import smoke as S
with sync_playwright() as pl:
 S.pl=pl
 data=json.load(open('proof/migration.json'))
 for k in ['I1','F1','W1']:
  p=start();e=p.evaluate
  seed(p)
  original=e('baseline')
  x=data[k]['synthetic']
  expected=e("""async ([k,x])=>k==='W1'?asLibrary(parseBackup(JSON.stringify(x))):await legacyImport(JSON.stringify(x))""",[k,x])

  with p.expect_file_chooser() as fc:
   e('openDataSheet()');p.tap('#importBtn' if k=='W1' else '#legacy')
  fc.value.set_files({'name':'old.json','mimeType':'application/json','buffer':json.dumps(x).encode()})
  p.wait_for_selector('#importGo');assert e('baseline')==original
  p.tap('#importGo');p.wait_for_selector('#restoreSuccess')
  p.reload();assert e('window.noteOnceReady')
  actual=e("asLibrary(parseBackup(JSON.stringify(buildExport(snapshot(),new Date().toISOString()))))")
  assert actual==expected
  # Independent expectations for the frozen synthetic legacy examples.
  if k=='W1':
   assert actual==dict(v=1,**{f:v for f,v in x.items() if f not in ('app','format','exportedAt')})
  else:
   day=x['notes'][0]['dayKey']
   assert list(actual['store'])==[day]
   notes=actual['store'][day]
   source=sorted(x['notes'],key=lambda n:n.get('order',0))
   assert actual['uid']==len(source)+1 and len(notes)==len(source)
   assert len({n['detail']['key'] for n in notes})==len(notes)
   for i,(a,b) in enumerate(zip(notes,source),1):
    assert a['id']==i and a['text']==b['text'] and a['done'] is b['done']
    assert a['detail']['park'] is b['parked'] and 'doneAt' not in a['detail']
    if k=='I1':
     assert a['rolled'] is b['rolled']
     assert a['detail']['legacyOrder']==b['order'] and a['detail']['legacyCount']==b['rolledCount']
     assert a['detail']['orig']==b['originalDayKey']
     from datetime import datetime
     assert datetime.fromisoformat(a['detail']['created'])==datetime.fromisoformat(b['createdAt'])
    else:
     assert actual['noteTheme']==x['theme'] and a['rolled'] and a['rolledFrom']==b['rolledFrom']
  e('openDataSheet()');p.tap('#undoRestore');p.tap('#importGo');p.wait_for_selector('#restoreSuccess')
  p.reload();assert e('window.noteOnceReady') and e('baseline')==original
  print(k,'PASS preview / disk reload / re-export / exact undo',flush=True)
  S.b.close()
