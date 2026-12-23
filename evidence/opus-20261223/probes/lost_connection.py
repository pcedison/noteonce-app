from chrome_common import *
core=sys.argv[1]
with sync_playwright() as pw,tempfile.TemporaryDirectory(prefix='no-h6-') as prof:
    L=Lab(pw,core,prof);L.boot();L.add('既有')
    L.p.evaluate("journal.close()")   # 連線在頁面仍存活時失效
    L.p.fill('#noteInput','背景回來後新增');L.p.click('#addBtn');L.p.wait_for_timeout(300);L.idle();print('add   ',L.state())
    for i in range(3):
        L.p.click('#retrySave');L.p.wait_for_timeout(400);L.idle();print('retry',i+1,L.state())
    L.p.evaluate("r105Reopen(5)");L.p.wait_for_timeout(200);print('host reopen ->',L.p.evaluate("events.at(-1).event"))
    L.close()
