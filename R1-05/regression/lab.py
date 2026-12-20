import smoke as S
from smoke import *
with sync_playwright() as pl:
 S.pl=pl;p=start();seed(p);e=p.evaluate
 res=e(Path('lab-tests.js').read_text(),json.load(open('green-fixtures.json'))['notes'])
 p.reload();e('window.noteOnceReady')
 def tap(x):p.tap(x);p.wait_for_timeout(380)
 tap('#prefs104');tap('#alerts105');assert '電腦' in p.inner_text('#alertStatus');tap('#xclose');tap('#demo105');tap('#scopes');tap('#grant');assert e('fakeService.size()')>0
 tap('#xclose');assert not e('fakeService.size()')
 tap('#shop');tap('#testBuy3');tap('#testBuy4');tap('#testBuy5');assert '已解鎖' in p.inner_text('#buyState');tap('#xclose');tap('#xclose');tap('#xclose')
 tap('#nextWeek');p.clock.set_system_time('2026-12-17T16:01:00Z');e("openR105Day('today')");assert e("dkey(current)")== '2026-12-18'
 res+=['Q30 Q32 UI navigation','Q38 midnight today bridge']
 Path('proof/lab.json').write_text(json.dumps(dict(sha=hashlib.sha256(src.read_bytes()).hexdigest(),passed=res),ensure_ascii=False,indent=2))
 print(len(res),'passed')
 S.b.close()
