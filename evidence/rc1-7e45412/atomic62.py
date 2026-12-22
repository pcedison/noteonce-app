import smoke as S
from smoke import *
from copy import deepcopy
from tempfile import TemporaryDirectory
from process_check import checked_browser_pid
import os, signal
with sync_playwright() as pl, TemporaryDirectory() as profile:

    def boot():
        global ctx, p, e
        ctx = pl.chromium.launch_persistent_context(profile, timezone_id='Asia/Taipei', viewport={'width': 393, 'height': 852}, has_touch=True)
        ctx.set_offline(True)
        p = ctx.pages[0]
        e = p.evaluate
        p.set_default_timeout(6500)
        p.clock.set_fixed_time('2026-12-17T01:41:00Z')
        p.goto(src.as_uri())
        assert e('window.noteOnceReady')

    def exact():
        assert e("storageState==='ready' && localStorage.getItem(LS_KEY)===baseline && JSON.stringify(snapshot())===baseline && baseline") == before
        assert e('async()=>!(await getRestoreSlot(PENDING_KEY))')
    boot()
    seed(p)
    before = e('baseline')
    exact()
    data = e('buildExport(snapshot(),new Date().toISOString())')
    invalid = deepcopy(data)
    invalid['store']['2026-02-30'] = invalid['store'].pop('2026-12-17')
    orphan = deepcopy(data)
    orphan['store']['2026-12-17'][0]['rid'] = 'missing'
    for case, obj, reason in [('malformed', '{"app":"noteonce","format":1,', 'JSON'), ('future', dict(data, format=999), '版本'), ('date', invalid, '日期'), ('orphan', orphan, '規則'), ('sample', dict(data, example=True), '示範')]:
        with p.expect_file_chooser() as fc:
            e('openDataSheet()')
            p.tap('#importBtn')
        fc.value.set_files({'name': 'synthetic.json', 'mimeType': 'application/json', 'buffer': (obj if isinstance(obj, str) else json.dumps(obj)).encode()})
        msg = p.inner_text('#restoreError')
        print(case, msg, flush=True)
        assert reason in msg
        exact()
        p.reload()
        assert e('window.noteOnceReady')
        exact()
    for mode in ['rollback', 'interrupt']:
        if mode == 'rollback':
            e('armFailure(true)')
        else:
            e("()=>{let real=saveRestoreSlot;saveRestoreSlot=async v=>{if(v.phase==='committed'){window.paused=true;await new Promise(()=>{})}return real(v)}}")
        e('openDataSheet()')
        p.tap('#exampleBtn')
        p.tap('#importGo')
        if mode == 'rollback':
            assert '已回復原庫' in p.inner_text('#restoreError')
            exact()
            p.reload()
            assert e('window.noteOnceReady')
        else:
            for _ in range(200):
                if e('window.paused===true'):
                    break
                p.wait_for_timeout(25)
            assert e('window.paused===true')
            assert e('async()=> (await getRestoreSlot(PENDING_KEY)).proposed===localStorage.getItem(LS_KEY) && localStorage.getItem(LS_KEY)!==baseline')
            pid = checked_browser_pid(ctx.browser.new_browser_cdp_session().send('SystemInfo.getProcessInfo')['processInfo'], profile)
            os.kill(pid, signal.SIGKILL)
            time.sleep(0.4)
            try:
                ctx.close()
            except Exception:
                pass
            boot()
        exact()
        print(mode, 'PASS', flush=True)
    ctx.close()
