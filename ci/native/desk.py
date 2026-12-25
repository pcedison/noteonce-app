"""用桌面瀏覽器代替手機，走完 run.py 的每一項流程。頁面是真正要出貨的那一份，App 內副本用正式的 src/copies.js，
系統部分（通知授權、設定、選檔、主畫面）是替身。用途是先抓出測試流程本身的錯誤，不是原生證據。
用法：python3 ci/native/desk.py [項目名稱...]"""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run

root = Path(__file__).resolve().parents[2] / 'R1-05'
# 設 DESK_PASTE=1 時改走 Android 的做法：問句從私人記事複製過來，不直接輸入中文。
PASTE = os.environ.get('DESK_PASTE') == '1'
# 替身的時鐘。只平移 Date，計時器照常走。
CLOCK = """(()=>{const Real=Date;let shift=%d;window.deskShift=x=>{shift=x};
 window.Date=new Proxy(Real,{construct:(T,a,N)=>Reflect.construct(T,a.length?a:[Real.now()+shift],N),
  apply:()=>new Real(Real.now()+shift).toString(),get:(T,k)=>k==='now'?()=>Real.now()+shift:Reflect.get(T,k)})})()"""
ORIGIN = json.loads((root / 'core/identity.json').read_text())['origin']
# 只收看得見、點得到、讀屏走得到的東西。文字直接屬於自己的元素才算一項，和手機的無障礙樹相近。
NODES = """()=>{const rows=[];for(const el of document.body.querySelectorAll('*')){
 if(['SCRIPT','STYLE','SVG','PATH'].includes(el.tagName.toUpperCase())||el.closest('[inert],[aria-hidden=true],svg'))continue;
 if(!el.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue;
 const field=/^(INPUT|TEXTAREA)$/.test(el.tagName),named=el.getAttribute('aria-label')||'';
 const own=[...el.childNodes].some(n=>n.nodeType===3&&n.data.trim());
 const press=el.tagName==='BUTTON'||el.getAttribute('role')==='button';
 if(!field&&!named&&!own&&!press)continue;
 const box=el.getBoundingClientRect();if(box.width<1||box.height<1)continue;
 const label=named||(field?(el.labels?.[0]?.innerText||''):el.innerText);
 const value=field?(el.type==='checkbox'?(el.checked?'1':'0'):(el.value||el.placeholder||'')):'';
 rows.push([label.trim(),value,box.x,box.y,box.width,box.height])}return rows}"""


class Desk(run.Phone):
    field = '輸入記事'
    ways = '關閉頁面', '關閉頁面'
    chinese = not PASTE
    size = 402, 874
    remind_after, settled_first = 45, True
    prepare, apart = 75, 60
    shift = 0
    asks_after_second_loss = False

    def __init__(self, pw, folder):
        self.pw, self.folder, self.info = pw, folder, {'os': '桌面替身'}
        self.core = folder / 'core'
        subprocess.run([sys.executable, root / 'core_profile.py', self.core], check=True, stdout=subprocess.DEVNULL)
        self.page_html = json.loads((self.core / 'src/r105.json').read_text())['html']
        self.home_folder, self.saved, self.context, self.host, self.at_home = folder / 'files', folder / 'saved', None, None, True
        self.saved.mkdir()
        self.permission, self.panel, self.pending, self.notices, self.crashes = 'unset', None, {}, [], []
        self.dark = False
        self.reset()

    # 宿主
    def post(self, _, raw):
        m = json.loads(raw)
        if 'copy' in m:
            self.host.stdin.write(json.dumps(m) + '\n')
            self.host.stdin.flush()
            return json.loads(self.host.stdout.readline())
        if m.get('event') == 'alerts':
            if m['enabled'] and m['ask'] and self.permission == 'unset':
                self.panel = ('notify', m)
                return []
            return [self.settle(m)]
        if m.get('event') == 'settings':
            self.panel = ('settings', None)
        if m.get('op') == 'put':
            self.parcel = (b'' if m['index'] == 0 else self.parcel) + __import__('base64').b64decode(m['data'])
            if m['last']:
                self.panel = ('save', m)
                return []
            return [self.reply(id=m['id'], index=m['index'], op='next')]
        if m.get('op') == 'pick':
            self.panel = ('pick', m)
        return []

    def reply(self, **r):
        return 'window.r105Reply(' + json.dumps(r) + ')'

    def settle(self, m):
        self.pending = {i['id']: i for i in m['items']} if m['enabled'] and self.permission == 'granted' else {}
        state = 'off' if not m['enabled'] else 'ready' if self.permission == 'granted' else 'denied'
        return 'window.r105AlertResult(' + json.dumps(state) + ')'

    def js(self, code):
        self.page.evaluate('c=>(0,eval)(c)', code)

    def open(self):
        self.host = subprocess.Popen(['node', root / 'NoteOnce-Expo-R105/qa/copy-disk.cjs', self.core / 'src/copies.js', self.home_folder], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.context = self.pw.chromium.launch_persistent_context(self.folder / 'profile', viewport={'width': self.size[0], 'height': self.size[1]}, color_scheme='dark' if self.dark else 'light', timezone_id='Asia/Taipei', has_touch=True)
        self.context.add_init_script(CLOCK % (self.shift * 1000))
        self.context.expose_binding('hostPost', self.post)
        self.context.add_init_script("window.ReactNativeWebView={postMessage:raw=>{hostPost(raw).then(all=>all.forEach(js=>(0,eval)(js)))}}")
        self.context.route('**/*', lambda r: r.fulfill(body=self.page_html, content_type='text/html') if r.request.url == ORIGIN else r.abort())
        self.page = self.context.pages[0]
        self.page.on('pageerror', lambda e: self.crashes.append(str(e)))
        self.page.goto(ORIGIN)

    def close_page(self):
        if self.context:
            self.context.close()
            self.host.stdin.close()
            self.host.wait(5)
            self.context = None

    # 畫面
    def nodes(self):
        N = run.Node
        names = {'notify': ('“noteonce” Would Like to Send You Notifications', 'Don’t Allow', 'Allow'),
                 'settings': ('Notifications',), 'switch': ('Allow Notifications',),
                 'save': ('儲存備份', '檔案沒有加密，打開就能讀到全部記事', '取消', '選擇資料夾', '系統分享面板'), 'folder': ('Open',), 'pick': tuple(f.name for f in self.saved.iterdir())}
        if self.panel:
            return [N(t, '', 20, 100 + 60 * i, 200, 44) for i, t in enumerate(names[self.panel[0]])]
        now = time.time() + self.shift
        for key, item in list(self.pending.items()):
            if item['time'] / 1000 <= now:
                self.notices.append(self.pending.pop(key))
        if self.at_home or not self.context:
            return [N('noteonce, 今晚，留一點時間整理。' if x['id'] == 'evening' else 'noteonce, 有一則記事提醒。', '', 10, 60 + 90 * i, 300, 80) for i, x in enumerate(self.notices)]
        self.page.wait_for_timeout(30)
        return [N(*row) for row in self.page.evaluate(NODES)]

    def tap(self, x, y):
        if self.panel or self.at_home or not self.context:
            for n in self.nodes():
                if n.x <= x <= n.x + n.w and n.y <= y <= n.y + n.h:
                    return self.system_tap(n.label)
            return
        assert 0 <= x < self.size[0] and 0 <= y < self.size[1], '點到螢幕外 %d,%d' % (x, y)
        # 用觸控而不是滑鼠。面板會攔住滑鼠的點擊，點勾選框旁邊的字沒有作用，觸控則不受影響。
        self.page.touchscreen.tap(x, y)

    def drag(self, x, y, to_x, to_y):
        wire = self.context.new_cdp_session(self.page)
        for n in range(12):
            at = [{'x': x + (to_x - x) * n / 10, 'y': y + (to_y - y) * n / 10}] if n < 11 else []
            wire.send('Input.dispatchTouchEvent', {'type': 'touchEnd' if not at else 'touchMove' if n else 'touchStart', 'touchPoints': at})
            self.page.wait_for_timeout(20)
        wire.detach()

    def pick_day(self, was, day):
        # 系統的選日期畫面沒有替身。確認點得到欄位後，直接把結果寫回去，和系統送出的事件相同。
        self.open_picker(lambda: self.page.evaluate("document.activeElement.id") == 'rem104')
        self.page.evaluate("""([was,day])=>{const el=document.querySelector('#rem104');if(!el.value.startsWith(was))throw Error(el.value);
         el.value=day+el.value.slice(10);for(const x of ['input','change'])el.dispatchEvent(new Event(x,{bubbles:true}))}""", [str(was), str(day)])

    def copy_all(self):
        for keys in ('Control+A', 'Control+C'):
            self.page.keyboard.press(keys)
        self.press('取消', exact=True)

    def paste(self):
        self.page.keyboard.press('Control+V')

    def system_tap(self, label):
        kind = self.panel[0] if self.panel else 'home'
        if kind == 'notify' and 'llow' in label and not label.startswith('“'):
            self.permission = 'granted' if label == 'Allow' else 'denied'
            m, self.panel = self.panel[1], None
            self.js(self.settle(m))
        elif kind == 'settings':
            self.panel = ('switch', None)
        elif kind == 'switch':
            self.permission = 'granted'
        elif kind == 'save':
            m, self.panel = self.panel[1], None
            if label == '選擇資料夾':
                self.panel = ('folder', m)
            else:
                self.js(self.reply(id=m['id'], index=m['index'], op='canceled'))
        elif kind == 'folder':
            m, self.panel = self.panel[1], None
            (self.saved / ('noteonce-%d.json' % time.time_ns())).write_bytes(self.parcel)
            self.js(self.reply(id=m['id'], index=m['index'], op='saved'))
        elif kind == 'pick':
            m, self.panel = self.panel[1], None
            data = (self.saved / label).read_bytes()
            assert len(data) < 49152
            self.js(self.reply(id=m['id'], index=0, op='chunk', size=len(data), data=__import__('base64').b64encode(data).decode(), last=True))
        elif kind == 'home':
            item = self.notices.pop(0)
            self.foreground()
            self.page.evaluate('window.noteOnceReady')
            self.js("window.r105Route(%s,1)" % json.dumps(item['day']))

    def dismiss(self, button):
        self.press(button, exact=True)

    def system(self, text, timeout=30):
        self.press(text, timeout)

    def refuse(self):
        self.press('t Allow')

    def allow_in_settings(self):
        self.press('Notifications')
        self.press('Allow Notifications')
        return '替身'

    def arrive(self, text, timeout, due=None):
        end = time.time() + timeout
        while not self.at_home and self.context:
            # 記事開著時跳出的橫幅由系統畫在最上層，替身直接點它。
            self.nodes()
            if self.notices:
                self.system_tap('')
                return 'noteonce, ' + text
            assert time.time() < end, '沒有出現通知'
            time.sleep(.5)
        label = self.wait(text, timeout).label
        self.press(text)
        return label

    def keep_permission(self):
        self.permission = 'granted'

    def scheduled(self):
        return len(self.due())

    def due(self):
        # 頁面送出的訊息要等瀏覽器有機會處理才會到。
        if self.context:
            self.page.wait_for_timeout(200)
        return sorted(round(x['time'] / 1000) for x in self.pending.values())

    def clock(self, time_of_day, keep=False):
        if not keep:
            self.stop()
        now, self.shift = datetime.datetime.now(self.zone), 0
        if time_of_day:
            hour, minute, second = map(int, (time_of_day + ':00').split(':')[:3])
            self.shift = round((now.replace(hour=hour, minute=minute, second=second) - now).total_seconds())
        if keep:
            self.page.evaluate('x=>window.deskShift(x)', self.shift * 1000)

    def choose_folder(self):
        self.press('Open')

    def choose_file(self, name):
        self.press(name)

    def type(self, text):
        self.page.keyboard.type(text)

    def launch(self):
        self.close_page()
        self.open()
        self.at_home, self.panel = False, None

    def foreground(self):
        if not self.context:
            return self.launch()
        self.at_home, self.panel = False, None
        self.js("document.dispatchEvent(new Event('visibilitychange'))")

    def home(self):
        self.at_home = True

    def stop(self):
        self.close_page()

    vanish = kill = stop

    def process(self):
        return [id(self.context)] if self.context else []

    def aim(self, harsh):
        pass

    def tap_and_kill(self, node, delay):
        # 桌面無法精準打斷，只交錯兩種結果，讓流程兩邊都走到。
        if delay > .6:
            self.tap(*node.center)
            self.page.wait_for_timeout(400)
        self.kill()

    def reset(self):
        self.close_page()
        for x in (self.home_folder, self.folder / 'profile'):
            shutil.rmtree(x, ignore_errors=True)
        self.home_folder.mkdir()
        # 與 iOS 相同，清掉資料不會重設通知授權。
        self.pending, self.notices = {}, []

    def evict(self):
        shutil.rmtree(self.folder / 'profile')

    def reinstall(self):
        self.close_page()

    def reclaim(self):
        # 網頁程序不見後由外殼重新載入，桌面以重新整理代替。外殼的行為由 host.test.cjs 測試。
        self.page.reload()

    def appearance(self, dark=False, big=False):
        self.close_page()
        self.dark = dark

    def files(self):
        folder = self.home_folder / 'noteonce-copies'
        return [(f.name, f.read_bytes()) for f in folder.iterdir()] if folder.exists() else []

    def put(self, name, data):
        (self.home_folder / 'noteonce-copies').mkdir(exist_ok=True)
        (self.home_folder / 'noteonce-copies' / name).write_bytes(data)

    def exports(self):
        return {f.name: f.read_bytes() for f in self.saved.iterdir()}

    def forget_exports(self):
        for f in self.saved.iterdir():
            f.unlink()

    def today(self):
        return (datetime.datetime.now(self.zone) + datetime.timedelta(seconds=self.shift)).date()

    def shot(self, name):
        if self.context and os.environ.get('SHOTS'):
            self.page.screenshot(path=Path(os.environ['SHOTS']) / (name + '.png'))


def main():
    wanted = sys.argv[1:]
    failed = 0
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as folder:
        phone = Desk(pw, Path(folder))
        for name, case in run.CASES:
            if wanted and name not in wanted:
                continue
            entry, began = {}, time.time()
            try:
                case(phone, entry)
                assert not phone.crashes, phone.crashes
                print('PASS', name, round(time.time() - began), json.dumps({k: v for k, v in entry.items() if k != '逐輪'}, ensure_ascii=False)[:300], flush=True)
            except Exception as error:
                failed += 1
                print('FAIL', name, str(error)[:1500], flush=True)
                traceback.print_exc(limit=-4)
                print(' → '.join(getattr(phone, 'trail', [])))
                phone.crashes = []
                if phone.context:
                    phone.page.screenshot(path='/tmp/desk-failed.png')
        phone.close_page()
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
