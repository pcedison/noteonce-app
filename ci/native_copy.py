"""網頁儲存被整個清掉後，記事必須能由 App 內副本找回。使用正式頁面與正式 src/copies.js，檔案介面為真實磁碟上的替身。
這是桌面 Chromium 的證據，不代表 iOS 或 Android 已執行。用法：python ci/native_copy.py [--fuzz 次數]"""
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1] / 'R1-05'
lab = root / 'NoteOnce-Expo-R105'
origin = json.loads((root / 'core/identity.json').read_text())['origin']


class Phone:
    """一支測試手機：網頁儲存在瀏覽器設定檔，App 檔案在 self.files。兩者可以分開清除。"""

    def __init__(self, pw, app, folder):
        self.pw, self.files, self.profile = pw, folder / 'files', folder / 'profile'
        self.files.mkdir()
        self.html = json.loads((app / 'src/r105.json').read_text())['html']
        self.host = subprocess.Popen(['node', lab / 'qa/copy-disk.cjs', app / 'src/copies.js', self.files], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.silent, self.errors, self.wire = False, [], []
        self.open()

    def send(self, message):
        self.host.stdin.write(json.dumps(message) + '\n')
        self.host.stdin.flush()
        return json.loads(self.host.stdout.readline())

    def post(self, _, raw):
        message = json.loads(raw)
        if 'copy' not in message:
            return []
        self.wire.append(message['copy'])
        return [] if self.silent else self.send(message)

    def open(self):
        self.context = self.pw.chromium.launch_persistent_context(self.profile, timezone_id='Asia/Taipei', viewport={'width': 393, 'height': 852})
        self.context.expose_binding('copyPost', self.post)
        self.context.add_init_script("window.ReactNativeWebView={postMessage:raw=>{copyPost(raw).then(all=>all.forEach(js=>(0,eval)(js)))}}")
        self.context.route('**/*', lambda r: r.fulfill(body=self.html, content_type='text/html') if r.request.url == origin else r.abort())
        self.page = self.context.pages[0]
        self.page.set_default_timeout(8000)
        self.page.clock.install(time='2026-12-17T01:41:00Z')
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))
        self.page.goto(origin)
        self.ready = self.page.evaluate('window.noteOnceReady')
        # 第一次打開才有歡迎頁。清掉網頁儲存之後不是第一次，要問的是用不用副本。
        if self.page.locator('#welcome').count():
            self.page.click('#welcomeStart')

    def reload(self):
        self.page.reload()
        self.ready = self.page.evaluate('window.noteOnceReady')

    def evict(self):
        # 等同系統清掉這個來源的全部網頁儲存：主庫、草稿與兩個 IndexedDB 一起消失。
        self.page.goto('about:blank')
        cdp = self.context.new_cdp_session(self.page)
        cdp.send('Storage.clearDataForOrigin', {'origin': origin.rstrip('/'), 'storageTypes': 'all'})
        self.page.goto(origin)
        self.ready = self.page.evaluate('window.noteOnceReady')

    def e(self, js, arg=None):
        return self.page.evaluate(js, arg)

    def wait(self, js):
        for _ in range(400):
            if self.e(js):
                return
            self.page.wait_for_timeout(20)
        raise AssertionError(js + ' / ' + json.dumps(self.e("()=>({storageState,copyState,submitting,divergence:!!divergence,message:$('#saveMessage').textContent})"), ensure_ascii=False))

    def add(self, text):
        self.page.fill('#noteInput', text)
        self.page.click('#addBtn')
        self.wait("!submitting&&input.value===''")

    def settle(self):
        self.wait("!submitting&&!restoreBusy")
        self.e('pushNow()')
        self.wait("copyState==='saved'&&copyHead!==undefined")
        self.wait("digest(baseline).then(h=>h===copyHead)")

    def texts(self):
        return self.e("Object.values(store).flat().map(n=>n.text).sort()")

    def copies(self):
        folder = self.files / 'noteonce-copies'
        return sorted(folder.iterdir()) if folder.exists() else []

    def close(self):
        self.context.close()
        self.host.stdin.close()
        self.host.wait(5)
        assert not self.errors, self.errors


def raw(p):
    return p.e('localStorage.getItem(LS_KEY)')


def evicted_library_is_offered(p):
    assert p.ready
    p.add('買茶葉 🌿')
    p.add('寄樣品')
    p.page.locator('.check').first.click()
    p.settle()
    before = raw(p)
    p.evict()
    assert not p.ready and p.e('storageState') == 'missing', 'an evicted library must not open as a first launch'
    assert raw(p) is None, 'nothing may be written before the user decides'
    expect(p.page.locator('#rebuildCopy')).to_be_visible()
    assert '2 則記事' in p.page.inner_text('#sheet')
    # 先不處理也不能寫入，之後仍可從重試走回來。
    p.page.click('#xclose')
    p.wait('!sheetOpen')
    assert p.page.is_disabled('#addBtn') and raw(p) is None
    p.page.click('#retrySave')
    p.page.click('#rebuildCopy')
    p.wait("storageState==='ready'&&!submitting")
    assert raw(p) == before
    p.add('還原後繼續寫')
    p.settle()
    p.reload()
    assert p.ready and p.texts() == sorted(['買茶葉 🌿', '寄樣品', '還原後繼續寫'])
    p.evict()
    p.page.click('#rebuildCopy')
    p.wait("storageState==='ready'&&!submitting")
    assert len(p.texts()) == 3


def fresh_install_is_not_blocked(p):
    assert p.ready and p.e("storageState==='ready'&&!sheetOpen&&!divergence") and p.texts() == []
    p.add('第一筆')
    p.settle()
    assert len(p.copies()) >= 1


def silent_host_never_looks_empty(p):
    p.add('原本的記事')
    p.settle()
    kept = [f.name for f in p.copies()]
    p.send({'faults': {'list': True}})
    p.evict()
    assert not p.ready and p.e('storageState') == 'copy' and raw(p) is None
    p.page.click('#retrySave')
    expect(p.page.locator('#copyBlank')).to_be_visible()
    # 讀取恢復後，再試一次就能找回。
    p.send({'faults': {}})
    p.page.click('#copyAgain')
    p.page.click('#rebuildCopy')
    p.wait("storageState==='ready'&&!submitting")
    assert p.texts() == ['原本的記事'] and set(kept) <= {f.name for f in p.copies()}


def blank_start_keeps_the_old_copy(p):
    p.add('原本的記事')
    p.settle()
    p.send({'faults': {'list': True}})
    p.evict()
    p.page.click('#retrySave')
    p.page.click('#copyBlank')
    p.wait("storageState==='ready'&&!submitting")
    p.add('新的開始')
    p.wait("copyState==='error'")
    # 宿主恢復後，不得用新庫蓋掉舊副本。兩份並存，由使用者選擇。
    p.send({'faults': {}})
    p.e('pushNow()')
    p.wait('!!divergence')
    assert p.page.is_disabled('#addBtn')
    p.page.click('#retrySave')
    p.page.click('#useCopy')
    p.wait("!divergence&&!submitting&&!restoreBusy&&!sheetOpen")
    assert p.texts() == ['原本的記事']
    p.settle()
    p.page.wait_for_timeout(400)
    p.e('openDataSheet()')
    p.page.click('#undoRestore')
    p.page.click('#importGo')
    p.wait("!restoreBusy&&!sheetOpen&&storageState==='ready'")
    assert p.texts() == ['新的開始'], 'the other choice stays available'
    p.settle()


def keeping_the_screen_moves_the_copy_on(p):
    p.add('原本的記事')
    p.settle()
    p.send({'faults': {'list': True}})
    p.evict()
    p.page.click('#retrySave')
    p.page.click('#copyBlank')
    p.wait("storageState==='ready'&&!submitting")
    p.add('新的開始')
    p.send({'faults': {}})
    p.e('pushNow()')
    p.wait('!!divergence')
    p.page.click('#retrySave')
    p.page.click('#keepScreen')
    p.wait("!divergence&&!submitting&&!restoreBusy&&!sheetOpen")
    p.settle()
    p.reload()
    assert p.ready and p.texts() == ['新的開始']
    p.settle()
    assert not p.e('!!divergence')


def torn_and_damaged_files(p):
    p.add('第一版')
    p.settle()
    p.add('第二版')
    p.settle()
    # 新檔寫到一半失敗，上一份仍完整，主庫不受影響。
    p.send({'faults': {'torn': 40}})
    p.add('第三版')
    p.e('pushNow()')
    p.wait("copyState==='error'")
    p.send({'faults': {}})
    assert p.e("storageState==='ready'") and len(p.texts()) == 3
    p.reload()
    p.settle()
    # 最新一份被改了一個字，大小相同、格式仍合法，也要認得出來並改用上一份，不把壞檔當成記事。
    newest = p.copies()[-1]
    data = newest.read_bytes()
    assert '第三版'.encode() in data
    newest.write_bytes(data.replace('第三版'.encode(), '第參版'.encode()))
    p.evict()
    p.page.click('#rebuildCopy')
    p.wait("storageState==='ready'&&!submitting")
    assert p.texts() == sorted(['第一版', '第二版'])
    p.settle()


def every_copy_damaged(p):
    p.add('唯一一份')
    p.settle()
    for f in p.copies():
        f.write_bytes(b'x' * f.stat().st_size)
    broken = [f.name for f in p.copies()]
    p.evict()
    assert p.e('storageState') == 'copy' and raw(p) is None
    p.page.click('#retrySave')
    p.page.click('#copyBlank')
    p.wait("storageState==='ready'&&!submitting")
    for n in range(3):
        p.add('之後 ' + str(n))
        p.settle()
    names = [f.name for f in p.copies()]
    assert broken[-1] in names, 'a file that could not be read is never thrown away'
    p.evict()
    p.page.click('#rebuildCopy')
    p.wait("storageState==='ready'&&!submitting")
    assert len(p.texts()) == 3


def damaged_library_uses_the_copy(p):
    p.add('原本的記事')
    p.settle()
    # 主庫與日誌都無法使用，只剩 App 內副本。
    p.e("""()=>new Promise(ok=>{localStorage.setItem(LS_KEY,'{broken');const t=journal.transaction('adds','readwrite');t.objectStore('adds').clear();t.objectStore('adds').put({before:'a'.repeat(64),after:'b'.repeat(64),day:'2026-12-17',text:'x',id:1},'a'.repeat(64));t.oncomplete=ok})""")
    p.reload()
    assert p.e('storageState') == 'invalid'
    p.page.click('#retrySave')
    expect(p.page.locator('#rebuildCopy')).to_be_visible()
    # 兩份原文在同一毫秒存入也不能互相覆蓋。
    p.page.clock.set_fixed_time('2026-12-17T02:00:00Z')
    p.page.click('#rebuildCopy')
    p.wait("storageState==='ready'&&!submitting")
    assert p.texts() == ['原本的記事']
    p.add('仍可寫入')
    kept = p.e('damagedCopy()')
    assert '{broken' in kept and len(kept) == 2, kept
    p.settle()


def copy_follows_at_once(p):
    # iOS 一進背景就暫停網頁。副本必須緊跟在存好之後送出，不能等進背景才開始。
    p.add('先寫一筆')
    p.settle()
    p.e("""()=>{window.sent=[];const real=window.ReactNativeWebView.postMessage;
      window.ReactNativeWebView.postMessage=raw=>{if(JSON.parse(raw).copy==='begin')sent.push(performance.now()-window.savedAt);return real(raw)};
      const persistNow=persist;persist=async()=>{const ok=await persistNow();window.savedAt=performance.now();return ok}}""")
    p.page.locator('.check').first.click()
    p.wait('sent.length===1')
    assert p.e('sent[0]') < 400, p.e('sent[0]')
    p.settle()
    # 連續變更仍會合併，最後一份一定送到，不會每次都排一份舊的。
    p.wire.clear()
    p.e("async()=>{for(let i=0;i<12;i++){uid+=1;await commitChange()}}")
    p.settle()
    assert p.wire.count('begin') <= 12, p.wire.count('begin')


def page_frozen_after_sending(p):
    """iOS 進背景後網頁被暫停，宿主還會多跑一小段。網頁一次交齊，收不到任何回覆也要能存成。"""
    p.add('先寫一筆')
    p.settle()
    p.e("window.noteOnceCopyReply=()=>{}")
    p.add('暫停前的最後一筆 🌿')
    for _ in range(60):
        if '暫停前的最後一筆 🌿'.encode() in p.copies()[-1].read_bytes():
            break
        p.page.wait_for_timeout(25)
    newest = p.copies()[-1]
    data = newest.read_bytes()
    assert '暫停前的最後一筆 🌿'.encode() in data, 'the copy stopped half way'
    assert hashlib.sha256(data).hexdigest() == newest.name.split('-')[3]
    p.reload()
    p.settle()
    assert len(p.texts()) == 2 and not p.e('!!divergence')


def background_flush_and_status(p):
    p.add('進背景前')
    p.wire.clear()
    p.e("()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden}")
    p.wait("copyState==='saved'")
    p.settle()
    p.e('openDataSheet()')
    expect(p.page.locator('#copyNote')).to_have_text('App 內另存一份相同內容，已核對一致。')
    p.page.click('#dataBack')
    p.wait('!sheetOpen')
    # 沒有新變更就不重複傳送。
    p.wire.clear()
    p.reload()
    p.settle()
    assert p.wire.count('begin') == 0 and p.wire.count('list') >= 1


def fuzz(p, seed, steps=14):
    """隨機新增、完成、復原、重開、清除網頁儲存、檔案故障。任何時候都不得少掉已同步的記事，也不得悄悄開出空庫。"""
    r = random.Random(seed)
    synced, n = None, 0
    for _ in range(steps):
        act = r.choice(['add', 'add', 'check', 'sync', 'reload', 'evict', 'torn', 'undo'])
        if act == 'add':
            n += 1
            p.add('第 ' + str(n) + ' 筆 🌿')
        elif act == 'check' and p.page.locator('.check').count():
            p.page.locator('.check').nth(r.randrange(p.page.locator('.check').count())).click()
            p.wait('!submitting')
        elif act == 'undo' and p.e('!!store'):
            p.e("async()=>{const d=snapshot();const s={...d,store:{...d.store,'2026-12-16':[...(d.store['2026-12-16']||[]),{id:d.uid,text:'匯入 '+d.uid,done:false}]},uid:d.uid+1};previewBackup(readLibrary(JSON.stringify(s)))}")
            p.page.click('#importGo')
            p.wait("!restoreBusy&&!sheetOpen&&storageState==='ready'")
        elif act == 'sync':
            p.settle()
            synced = raw(p)
        elif act == 'reload':
            p.reload()
            assert p.ready
        elif act == 'torn':
            p.send({'faults': {'torn': r.randrange(1, 90)}})
            p.e('pushNow()')
            p.page.wait_for_timeout(60)
            p.send({'faults': {}})
        elif act == 'evict' and synced:
            p.e('copyTurn')
            latest = raw(p)
            p.evict()
            assert not p.ready and p.e('storageState') == 'missing' and raw(p) is None, (seed, act)
            p.page.click('#rebuildCopy')
            p.wait("storageState==='ready'&&!submitting")
            want = {(x['id'], x['text']) for d in json.loads(synced)['store'].values() for x in d}
            have = {(x['id'], x['text']) for d in json.loads(raw(p))['store'].values() for x in d}
            assert want <= have, (seed, 'lost', want - have)
            assert have <= {(x['id'], x['text']) for d in json.loads(latest)['store'].values() for x in d}, (seed, 'invented')
            synced = raw(p)
        assert not p.e('!!divergence'), (seed, act, 'its own history must never be reported as a different library')


cases = [evicted_library_is_offered, fresh_install_is_not_blocked, silent_host_never_looks_empty, blank_start_keeps_the_old_copy,
         keeping_the_screen_moves_the_copy_on, torn_and_damaged_files, every_copy_damaged, damaged_library_uses_the_copy, copy_follows_at_once, page_frozen_after_sending, background_flush_and_status]
rounds = int(sys.argv[2]) if sys.argv[1:2] == ['--fuzz'] else 3
wanted = sys.argv[1:] if sys.argv[1:] and sys.argv[1] != '--fuzz' else None
failed = 0
with tempfile.TemporaryDirectory() as top, sync_playwright() as pw:
    core = Path(top) / 'core'
    subprocess.run(['python3', root / 'core_profile.py', core], check=True, stdout=subprocess.DEVNULL)
    jobs = [(app, c.__name__, c) for app in (core, lab) for c in cases if not wanted or c.__name__ in wanted]
    if not wanted:
        jobs += [(core, 'fuzz ' + str(s), lambda p, s=s: fuzz(p, s)) for s in range(rounds)]
    for app, name, case in jobs:
        folder = Path(tempfile.mkdtemp(dir=top))
        phone = None
        try:
            phone = Phone(pw, app, folder)
            case(phone)
            phone.close()
            print('PASS', 'core' if app == core else 'lab', name, flush=True)
        except Exception as error:
            failed += 1
            print('FAIL', 'core' if app == core else 'lab', name, str(error)[:600], flush=True)
            if phone:
                phone.context.close()
                phone.host.kill()
        shutil.rmtree(folder, ignore_errors=True)
sys.exit(1 if failed else 0)
