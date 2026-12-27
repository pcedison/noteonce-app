"""在模擬器上操作未修改的離線核心 Release 包，核對強制關閉與儲存被清掉後的結果。

畫面操作與判讀都走系統無障礙樹，App 內沒有任何測試掛鉤。資料全部虛構。
結果只代表 GitHub 主機上的模擬器，不是使用者的 Mac，也不是實機。
用法：python3 ci/native/run.py ios|android <build.sh 的輸出目錄> <證據目錄>
iPhone App 在 iPad 上的相容模式：SIM_DEVICE='iPad Air 11-inch (M4)'，項目用 ONLY 挑。「啟動時間」的逐格取色只適用 iPhone。
"""
import atexit
import base64
import contextlib
import datetime
import functools
import hashlib
import json
import os
import plistlib
import random
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback
import unicodedata
import uuid
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ID = json.loads((HERE.parents[1] / 'R1-05/core/identity.json').read_text())['package' if sys.argv[1:2] == ['android'] else 'bundleIdentifier']
LOCAL = os.environ.get('NOTEONCE_LOCAL') == '1'
ROUNDS = int(os.environ.get('KILL_ROUNDS', '70'))
UNCONFIRMED = int(os.environ.get('UNCONFIRMED_ROUNDS', '10'))
# 淺色模式的重點色，也是勾選圈填滿後的顏色。
TICK = (45, 74, 168)


def sh(*args, timeout=120, check=True, text=True):
    done = subprocess.run([str(a) for a in args], capture_output=True, timeout=timeout, text=text)
    if check and done.returncode:
        raise RuntimeError(' '.join(map(str, args))[:200] + ' → ' + str(done.stderr)[-600:])
    return done.stdout


def display(error, wide, high):
    """有兩個螢幕時，錯誤訊息會列出編號與大小。挑長寬比和 App 所在畫面一樣的那一個。"""
    rows = re.findall(r'--display=(\d+)\s.*?(\d+)x(\d+)\s*$', error, re.M)
    return min(rows, key=lambda r: abs(int(r[1]) / int(r[2]) - wide / high))[0] if rows else None


def clean(text):
    # 證據不留裝置識別碼與個人資料夾路徑。
    return re.sub(r'[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}', '<id>', text).replace(str(Path.home()), '~')


def sim_children(listing, sim, name):
    """只挑出屬於這一台模擬器的程序。每台模擬器各有一個 launchd_sim，其餘程序都是它的子程序。"""
    rows = [m.groups() for m in re.finditer(r'^\s*(\d+)\s+(\d+)\s+(.*)$', listing, re.M)]
    roots = {pid for pid, _, command in rows if 'launchd_sim' in command and '/Devices/' + sim + '/' in command}
    return [int(pid) for pid, parent, command in rows if parent in roots and name in command]


def window_left(wide, high, at, view):
    """在 iPad 截圖上找 App 視窗的左緣。視窗和螢幕一樣高，左右兩側同時換色的位置就是邊界。回傳位置與符合的比例。"""
    width, near = round(high * view[0] / view[1]), max(2, wide // 200)
    rows = range(high // 20, high - high // 20, high // 60)
    differ = lambda x, y: sum(abs(a - b) for a, b in zip(at(x - near, y), at(x + near, y))) > 12
    # 視窗貼著螢幕邊時，那一側沒有東西可以比，只看另一側。
    edge = lambda x, y: x < near or x + near >= wide or differ(x, y)
    hits = [sum(edge(x, y) and edge(x + width, y) for y in rows) for x in range(wide - width + 1)]
    best = [x for x, n in enumerate(hits) if n == max(hits)]
    return best[len(best) // 2], max(hits) / len(rows)


class ToolLost(RuntimeError):
    """操作畫面的工具中斷。不是 App 的結果，該輪作廢重做並記下次數。"""


class Node:
    def __init__(self, label, value, x, y, w, h, extra=''):
        self.text = '\n'.join(dict.fromkeys(x for x in (label, value, extra) if x))
        self.label, self.value, self.x, self.y, self.w, self.h = label or value or '', value or '', x, y, w, h

    @property
    def center(self):
        return self.x + self.w / 2, self.y + self.h / 2


class Phone:
    chinese = False
    # App 的語言。流程以繁體字樣描述，拍其他語言的商店截圖時由 say 換成那個語言畫面上的字。
    tongue = os.environ.get('TONGUE') or 'zh-Hant-TW'
    counted = r'([\d,]+) 則記事'

    def say(self, text):
        return text

    remind_after, remind_gap, settled_first = 240, 150, True
    asks_after_second_loss = True
    zone = datetime.timezone(datetime.timedelta(hours=8))
    # 提醒改期：備妥資料與改完日期要多久，以及原定與新定時刻相隔多久。
    prepare, apart = 540, 180

    def ready(self):
        pass

    def motion(self, on):
        """系統的動畫。iPhone 模擬器一直開著，Android 平常關閉。"""

    def hush(self):
        pass

    def touches(self, seconds=60):
        """系統記下的點擊過程。按了沒反應時，看得出點擊有沒有送進 App。只有 iPhone 有這份紀錄。"""
        return ''

    def undo(self, shown):
        """「復原」只出現 5 秒。同一次讀取就確認已刪除並找到按鈕，立刻按下。"""
        end = time.time() + 20
        while time.time() < end:
            seen = self.nodes()
            button = next((n for n in seen if n.label.strip() == '復原' and n.w > 0), None)
            if button and any(shown in n.text for n in seen):
                self.trail = (getattr(self, 'trail', []) + ['按「復原」%d,%d' % button.center])[-14:]
                return self.tap(*button.center)
        raise AssertionError('沒有同時看到「復原」和「%s」：' % shown + ' | '.join(n.label[:40] for n in self.nodes())[:900])

    def delete_and_undo(self, state, steps, shown, restored):
        """刪除後按「復原」。按鈕只停 5 秒，主機慢時會錯過，這時放回同一份資料再做一次，最多三次。"""
        for left in (2, 1, 0):
            for step in steps:
                self.press(step, exact=step == '刪除')
            self.press('確認刪除')
            try:
                self.undo(shown)
                self.wait(restored, 12)
                return
            except AssertionError:
                seen = self.nodes()
                # 只有「已刪除、按鈕也消失」算錯過。其他情況照常判定失敗。
                missed = any(shown in n.text for n in seen) and not any(n.label.strip() == '復原' for n in seen)
                if not left or not missed:
                    raise
                print('復原按鈕已消失，放回資料再做一次', flush=True)
                self.plant(library(state))

    def pixel(self):
        return None

    def scheduled(self):
        return None

    def due(self):
        """系統裡每一則排程的時刻，由早到晚。讀不到的平台回傳 None。"""
        return None

    def after_reboot(self, report):
        pass

    def leftovers(self):
        """App 暫存空間裡的 JSON 檔，也就是沒有加密的備份副本。沒有這項資料的平台回傳 None。"""
        return None

    def keep_permission(self):
        pass

    def allow_if_asked(self):
        pass

    def slide(self, way, share=.6):
        """在記事下方的空白處左右滑。way 為 -1 往左、1 往右，share 是滑過的畫面寬度比例。從記事上滑是露出刪除，不換日。"""
        width, height = self.size
        # 面板關閉與換日都有動畫，停穩了再滑。
        y = self.steady(self.field).y - height * .07
        self.trail = (getattr(self, 'trail', []) + ['往%s滑' % ('左' if way < 0 else '右')])[-14:]
        self.drag(width * (.5 - way * share / 2), y, width * (.5 + way * share / 2), y)

    def open_picker(self, shown):
        """點提醒時間的欄位，直到系統的選擇畫面出現。左邊是說明文字，欄位在同一列的右側。"""
        for last in (False, True):
            y = self.steady('手機需在設定啟用').center[1]
            self.trail = (getattr(self, 'trail', []) + ['點提醒時間的欄位'])[-14:]
            self.tap(self.size[0] * .7, y)
            end = time.time() + 15
            while time.time() < end:
                if shown():
                    return
            assert not last, '提醒時間的選擇畫面沒有打開：' + ' | '.join(n.label[:30] for n in self.nodes())[:900]
            print('提醒時間的欄位沒有反應，再點一次', flush=True)

    def snap(self, name):
        self.shot(name)
        thumbnail(self, name)

    def health(self):
        """當機、無回應、對外連線與記憶體。沒有這項資料的平台回傳空的。"""
        return {}

    def audit(self):
        return None

    def find(self, wanted, exact=False):
        wanted = self.say(wanted)
        for n in self.nodes():
            if n.w > 0 and n.h > 0 and (n.label.strip() == wanted if exact else wanted in n.text):
                return n
        return None

    def wait(self, wanted, timeout=60, exact=False):
        end = time.time() + timeout
        while time.time() < end:
            node = self.find(wanted, exact)
            if node:
                return node
        raise AssertionError('畫面沒有出現「' + wanted + '」：' + ' | '.join(n.label[:40] for n in self.nodes())[:1200])

    def steady(self, wanted, timeout=30, exact=False):
        """鍵盤收起或面板移動時，畫面可能先回報舊座標。同一位置維持一段時間才算數，避免點到別的東西。"""
        end, before, since = time.time() + timeout, None, 0
        width, height = self.size
        while True:
            node = self.wait(wanted, max(1, end - time.time()), exact)
            if not (0 <= node.center[0] <= width and 0 <= node.center[1] <= height):
                # 面板還沒滑進畫面。這時點下去只會點空。
                assert time.time() < end, '「%s」一直在畫面外 %d,%d' % (wanted, *node.center)
                before = None
                continue
            if not before or abs(node.x - before.x) + abs(node.y - before.y) >= 2:
                before, since = node, time.time()
            elif time.time() - since >= .8:
                return node

    def press(self, wanted, timeout=30, exact=False):
        node = self.steady(wanted, timeout, exact)
        self.trail = (getattr(self, 'trail', []) + ['按「%s」%d,%d' % (wanted, *node.center)])[-14:]
        self.tap(*node.center)

    def write(self, text):
        self.press(self.field)
        before = self.typed(raw=True)
        if before and not before.strip():
            print('輸入前欄位內已有空白 %r' % before, flush=True)
        self.type(text)
        self.above_keyboard(self.field)
        if text and not self.typed(raw=True):
            time.sleep(3)
            if not self.typed(raw=True):
                # 鍵盤已經打開，但整段字都沒送到。欄位完全空白才補打一次，有任何字就照原本的規則判定。
                self.retyped = getattr(self, 'retyped', 0) + 1
                print('輸入沒有送到，補打第 %d 次' % self.retyped, flush=True)
                self.type(text)
        end = time.time() + 15
        # 前後空白不計：Android 鍵盤回到前景後會自動補空格，App 送出時會去掉。存進去的文字另外要求完全相同。
        while self.typed().strip() != text:
            # 只要多一個字就不算。建議字或殘留草稿混進來時，後面的判定都會失準。
            assert time.time() < end, '輸入欄應該是「%s」，實際是「%s」' % (text, self.typed())

    def keyboard(self):
        """鍵盤上緣的位置。沒有鍵盤或這個平台沒有資料時回傳 None。"""
        return None

    def above_keyboard(self, field):
        end = time.time() + 8
        while True:
            top, node = self.keyboard(), self.wait(field)
            if top is None or node.y + node.h <= top + 3:
                return
            assert time.time() < end, '輸入欄被鍵盤蓋住：輸入欄底部 %d，鍵盤上緣 %d' % (node.y + node.h, top)
            time.sleep(.5)

    def typed(self, raw=False):
        node = self.find(self.field)
        if raw:
            return node.value if node and node.value != '記一筆…' else ''
        return '' if not node or node.value.strip() in ('', '記一筆…', self.field) else node.value

    def add(self, text, total):
        self.write(text)
        self.press('送出記事')
        self.wait('/ ' + str(total))

    def code(self):
        """「資料與備份」顯示的已存筆數與資料碼。資料碼是主庫 SHA-256 的前 16 碼，由 App 自己計算。"""
        self.menu('資料與備份')
        end = time.time() + 30
        while True:
            seen = '\n'.join(n.text for n in self.nodes())
            count, code = re.search(self.counted, seen), re.search(self.say('資料碼') + ' ([0-9a-f]{16})', seen)
            if count and code:
                break
            assert time.time() < end, '「資料與備份」沒有顯示資料碼：' + seen[:600]
        for last in (False, True):
            self.press('回記事')
            try:
                self.gone('資料碼')
                break
            except AssertionError:
                if last:
                    raise
                print('「回記事」沒有反應，再按一次', flush=True)
        return int(count[1].replace(',', '')), code[1]

    def menu(self, *path):
        for step in ('設定', *path):
            for last in (False, True):
                self.press(step)
                try:
                    # 主機忙碌時偶有點擊沒有送達。面板沒有打開才再按一次。
                    self.wait({'設定': '閱讀與外觀', '資料與備份': '資料碼', '本機提醒': '允許並套用', '關於 noteonce': '版本'}[step], 12)
                    break
                except AssertionError:
                    if last:
                        raise
                    print('「%s」沒有反應，再按一次' % step + self.touches(), flush=True)
                    # 系統偶爾從上緣跳出自己的提示，例如 Siri 的介紹，蓋住這裡的按鈕，一按就離開 App。先回到 App 再按。
                    self.foreground()

    def gone(self, text, timeout=15):
        end = time.time() + timeout
        while self.find(text):
            assert time.time() < end, '「%s」沒有關閉' % text

    def dismiss(self, button):
        self.press(button, exact=True)

    def copies(self):
        """App 內副本由外部唯讀核對：檔名中的大小與摘要必須和內容相同。新到舊。"""
        found = []
        for name, data in self.files():
            m = re.fullmatch(r'copy-(\d{4})-(\d{10})-([a-f0-9]{64})-(\d+)\.json', name)
            if m and len(data) == int(m[4]) and hashlib.sha256(data).hexdigest() == m[3]:
                rows = [n for day in json.loads(data)['store'].values() for n in day]
                found.append((m[1] + m[2], m[3], sorted((n['text'], n['done']) for n in rows)))
        return sorted(found, reverse=True)

    def begin(self):
        """從空白開始：第一次打開先看到歡迎頁，按「開始寫」就能打字。"""
        self.launch()
        self.wait('開始寫', 120, exact=True)
        for last in (False, True):
            self.press('開始寫', exact=True)
            try:
                self.gone('從備份匯入', 12)
                break
            except AssertionError:
                if last:
                    raise
                print('「開始寫」沒有反應，再按一次' + self.touches(), flush=True)
                print([n.label for n in self.nodes() if 'taplog' in n.label][:1], flush=True)
        self.hush()
        self.wait('已完成 0 / 0')

    def plant(self, raw):
        """把一份副本檔放進 App 的文件資料夾並清空網頁儲存，再走使用者看得到的「用保護副本重建」。

        這是備妥中文、跨日與大量資料的唯一途徑。App 沒有測試入口，走的是正式的復原流程。"""
        data = raw.encode()
        code = hashlib.sha256(data).hexdigest()
        self.reset()
        self.stop()
        self.put('copy-0000-0000000001-%s-%d.json' % (code, len(data)), data)
        self.launch()
        self.wait('找到一份保護副本', 180)
        began = time.time()
        self.press('用保護副本重建')
        self.gone('用保護副本重建', 120)
        self.wait('已完成', 120)
        spent = round(time.time() - began, 1)
        # 頂端位置每次都要和第一次啟動相同。不同就是安全距離被多留或漏留。
        top = self.wait('設定').y
        self.top = getattr(self, 'top', top)
        assert abs(top - self.top) < 6, '頂端位置從 %d 變成 %d' % (self.top, top)
        assert self.code() == (raw.count('"text":'), code[:16]), '重建後的內容和放進去的不同'
        return spent

    def synced(self, code, timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            top = self.copies()[:1]
            if top and top[0][1].startswith(code):
                return top[0]
            time.sleep(.3)
        raise AssertionError('App 內副本沒有追上主庫 ' + code + '：' + str([c[1][:16] for c in self.copies()]))


class IOS(Phone):
    field = '輸入記事'
    ways = 'SIGKILL App', 'SIGKILL App 與網頁儲存程序'
    chinese = True
    remind_after, settled_first = 110, True
    prepare, apart = 360, 120  # 提醒只到分鐘，間隔要是整分
    # 模擬器沿用主機的時區。
    zone = None
    springboard, preferences = 'com.apple.springboard', 'com.apple.Preferences'
    # 系統的語言。拍商店截圖時由 shots.py 換成和 App 相同，時間欄位才會照當地的習慣顯示。
    system = 'en-US'
    # iPad 把 iPhone App 放在視窗裡放大。edge 是視窗左緣的位置，視窗可能移動時清掉重量。
    pad, edge, covered = False, None, False
    # App 只宣告繁體中文，英文模擬器上的選檔與授權畫面也可能跟著顯示中文。兩種都認得，流程仍以英文名稱描述。
    words = {'Open': ('Open', '打開'), 'Browse': ('Browse', '瀏覽'), 'On My iPhone': ('On My iPhone', '我的iPhone', '我的 iPhone'),
             'Allow': ('Allow', '允許', '允许'), 't Allow': ('t Allow', '不允許', '不允许'),
             'Next Month': ('Next Month', '下個月'), 'Previous Month': ('Previous Month', '上個月'), 'No Recents': ('No Recents',)}

    def __init__(self, out, proof):
        self.proof, self.began = proof, time.time()
        runtimes = json.loads(sh('xcrun', 'simctl', 'list', 'runtimes', 'available', '-j'))['runtimes']
        # 拍商店截圖與 iPad 相容模式由 SIM_DEVICE 指定機型，正式測試固定用一般尺寸。
        wanted = [os.environ['SIM_DEVICE']] if os.environ.get('SIM_DEVICE') else ['iPhone 16', 'iPhone 17']
        # 同一台 Mac 可能裝了好幾個系統，最新的那個不一定支援要的機型，例如只給摺疊機用的。由新到舊找第一個有的。
        phones = sorted((r for r in runtimes if r['platform'] == 'iOS'), key=lambda r: [int(x) for x in r['version'].split('.')], reverse=True)
        found = [(r, t) for r in phones for t in r['supportedDeviceTypes'] if t['name'] in wanted]
        assert found, '沒有系統支援 %s：%s' % (wanted, [(r['version'], [t['name'] for t in r['supportedDeviceTypes']]) for r in phones])
        runtime, kind = found[0]
        self.pad = kind['name'].startswith('iPad')
        if self.pad:
            # 選檔畫面跟著 App 的語言，是繁體中文。靠文字辨識讀時每找一個詞就要拍一次，只找會出現的那一個。
            self.words = {**self.words, 'Open': ('打開',), 'Browse': ('瀏覽',), 'On My iPhone': ('我的iPad',), 'No Recents': ('沒有最近項目',)}
        # 只用自己建立的專用裝置。本機重跑時沿用同一台，不累積。
        name = 'noteonce-core-lab'
        owned = [d['udid'] for d in json.loads(sh('xcrun', 'simctl', 'list', 'devices', 'available', '-j'))['devices'].get(runtime['identifier'], []) if d['name'] == name and d.get('deviceTypeIdentifier') == kind['identifier']]
        self.sim = owned[0] if owned else sh('xcrun', 'simctl', 'create', name, kind['identifier'], runtime['identifier']).strip()
        atexit.register(lambda: sh('xcrun', 'simctl', 'shutdown', self.sim, check=False))
        if not owned:
            # 固定英文鍵盤，輸入測試文字時才不會進入注音組字。只寫這台新裝置自己的設定檔。
            prefs = Path.home() / 'Library/Developer/CoreSimulator/Devices' / self.sim / 'data/Library/Preferences/.GlobalPreferences.plist'
            prefs.parent.mkdir(parents=True, exist_ok=True)
            language = {'AppleLanguages': [self.system], 'AppleLocale': self.system[:2] + '_' + self.system[-2:]}
            prefs.write_bytes(plistlib.dumps({**language, 'AppleKeyboards': ['en_US@sw=QWERTY;hw=Automatic']}))
        sh('xcrun', 'simctl', 'bootstatus', self.sim, '-b', timeout=600)
        sh('xcrun', 'simctl', 'uninstall', self.sim, ID, check=False)
        sh('xcrun', 'simctl', 'install', self.sim, out / 'NoteOnce.app', timeout=300)
        self.package = out / 'NoteOnce.app'
        self.locate()
        self.speak()
        self.info = {'os': 'iOS ' + runtime['version'], 'device': kind['name'], 'xcode': sh('xcodebuild', '-version').split('\n')[0]}
        self.build = Path(os.environ['RUNNER_TEMP']) / 'driver'
        sh('xcodebuild', *self.driver, '-destination', 'id=' + self.sim, '-derivedDataPath', self.build, 'build-for-testing', '-quiet', timeout=1200)
        self.connect()

    def speak(self, tag=None):
        """這個 App 的語言，和使用者在系統「設定」裡替單一 App 選語言相同。系統本身維持英文。App 重開後生效。"""
        sh('xcrun', 'simctl', 'spawn', self.sim, 'defaults', 'write', self.data / 'Library/Preferences' / ID, 'AppleLanguages', '-array', tag or self.tongue)

    def locate(self):
        self.bundle = sh('xcrun', 'simctl', 'get_app_container', self.sim, ID).strip()
        self.data = Path(sh('xcrun', 'simctl', 'get_app_container', self.sim, ID, 'data').strip())
        # 之後會清空與刪除這個資料夾，先確認它屬於專用裝置。
        assert '/Devices/' + self.sim + '/' in str(self.data) and '/Containers/Data/Application/' in str(self.data)

    driver = '-project', str(HERE / 'ios/Driver.xcodeproj'), '-scheme', 'Driver'

    def connect(self):
        # 主機很忙時，系統會在操作程式連上前就把它終止。還沒開始操作畫面，重開不影響任何結果。
        for left in (2, 1, 0):
            try:
                return self.reach()
            except RuntimeError as error:
                if not left:
                    raise
                print('操作程式沒有連上，重新啟動：' + str(error)[-300:], flush=True)
                time.sleep(20)

    def reach(self):
        server = socket.create_server(('127.0.0.1', 0))
        server.settimeout(5)
        self.log = open(Path(os.environ['RUNNER_TEMP']) / 'driver.log', 'w')
        self.runner = subprocess.Popen(['xcodebuild', *self.driver, '-destination', 'id=' + self.sim, '-derivedDataPath', str(self.build),
                                        '-parallel-testing-enabled', 'NO', '-test-timeouts-enabled', 'NO', 'test-without-building'],
                                       stdout=self.log, stderr=subprocess.STDOUT, env={**os.environ, 'TEST_RUNNER_DRIVER_PORT': str(server.getsockname()[1]), 'TEST_RUNNER_DRIVER_APP': ID})
        end, self.wire = time.time() + 900, None
        while self.wire is None:
            try:
                self.wire = server.accept()[0]
            except (TimeoutError, socket.timeout):
                if time.time() > end or self.runner.poll() is not None:
                    raise RuntimeError('畫面操作程式沒有連上' + self.why())
        server.close()
        self.wire.settimeout(180)
        self.reader = self.wire.makefile('r', encoding='utf-8')

    def why(self):
        try:
            code = self.runner.wait(20)
        except subprocess.TimeoutExpired:
            code = None
        return '，結束碼 %s\n' % code + clean(Path(self.log.name).read_text(errors='replace'))[-4000:]

    def ready(self):
        # 操作程式若已結束，換一個新的再做下一項，不讓一次中斷吃掉後面的測試。
        try:
            self.ask(do='ping')
        except ToolLost:
            self.runner.kill()
            self.connect()

    def ask(self, **message):
        if message['do'] in ('launch', 'activate', 'home', 'press'):
            self.edge = None
        try:
            self.wire.sendall((json.dumps(message) + '\n').encode())
            line = self.reader.readline()
        except OSError:
            line = ''
        if not line:
            raise ToolLost('畫面操作程式已結束' + self.why())
        return json.loads(line)

    def items(self, app=''):
        rows = [Node(*row) for row in self.ask(do='nodes', app=app).get('nodes', [])]
        # iPad 與 iOS 27 起的 iPhone，選檔畫面打開時 App 的畫面項目只剩外框與「取消」，裡面的按鈕一個都沒有。
        self.covered = not app and len(rows) < 4 and any(n.label in ('取消', '關閉', 'Cancel', 'Close') for n in rows)
        return rows

    def nodes(self, app=''):
        rows = self.items(app)
        # 讀不到選檔畫面的項目，改讀畫面上看得到的字。
        return self.read() if self.covered else rows

    @functools.cached_property
    def eye(self):
        built = Path(os.environ['RUNNER_TEMP']) / 'read'
        sh('swiftc', HERE / 'ios/Read.swift', '-o', built, timeout=600)
        return built

    def read(self):
        """用 macOS 的文字辨識讀截圖，位置換成 App 視窗內的座標，後面就能和其他步驟一樣點。"""
        shot, rows = Path(os.environ['RUNNER_TEMP']) / 'read.png', []
        self.capture(shot)
        left, times = self.place(0, 0)[0], self.screen[1] / self.size[1]
        for line in sh(self.eye, shot).splitlines():
            *box, text = line.split('\t', 4)
            x, y, w, h = (float(part) * side for part, side in zip(box, self.screen * 2))
            # 中文旁邊有沒有空格，每次辨識不一定相同，一律去掉。
            rows.append(Node(re.sub(r'(?<=[\u4e00-\u9fff]) | (?=[\u4e00-\u9fff])', '', text), '', (x - left) / times, y / times, w / times, h / times))
        seen = ' | '.join(n.label for n in rows)
        if seen != getattr(self, 'said', None):
            self.said = seen
            print('選檔畫面上的字：' + seen[:600], flush=True)
        return rows

    @functools.cached_property
    def screen(self):
        return tuple(self.ask(do='size')['size'])

    frame = None

    @property
    def size(self):
        # iPad 給 iPhone App 的視窗，舊系統固定 375×667 再放大，iPadOS 27 是 410×1180 不放大。以 App 自己回報的外框為準。
        if not self.pad:
            return self.screen
        if self.frame is None:
            root = next((n for n in self.items() if not n.x and not n.y and n.w > 300 and n.h > 500), None)
            if root is None:
                return 375, 667
            self.frame = root.w, root.h
            self.info['App 視窗'] = [round(root.w), round(root.h)]
        return self.frame

    def place(self, x, y):
        """App 視窗內的座標換成螢幕座標。iPhone 上兩者相同。"""
        if not self.pad:
            return x, y
        if self.edge is None:
            self.edge = self.measure()
        times = self.screen[1] / self.size[1]
        return self.edge + x * times, y * times

    def measure(self):
        # 視窗不一定在中間：從系統設定回來後會停在右側。連續兩次量到同一個位置才算停穩。
        end, before, tries = time.time() + 40, None, 0
        while tries < 3 or time.time() < end:
            tries += 1
            wide, high, at = self.picture()
            left, share = window_left(wide, high, at, self.size)
            if share < .5:
                before = None
            elif before is not None and abs(left - before) < 4:
                left = left * self.screen[0] / wide
                seen = self.info.setdefault('視窗左緣與螢幕寬', [])
                if [round(left), self.screen[0]] not in seen:
                    seen.append([round(left), self.screen[0]])
                return left
            else:
                before = left
        raise AssertionError('iPad 畫面上找不到 App 的視窗')

    def hush(self):
        self.ask(do='hush')

    def keyboard(self):
        return self.ask(do='keys').get('top')

    lens = ()

    def capture(self, shot, *more):
        order = ('xcrun', 'simctl', 'io', self.sim, 'screenshot', *more)
        try:
            sh(*order, *self.lens, shot)
        except RuntimeError as error:
            # 摺疊機有裡外兩個螢幕，要指定拍哪一個。
            which = display(str(error), *self.screen)
            if self.lens or not which:
                raise
            self.lens = ('--display=' + which,)
            self.info['拍攝的螢幕'] = which
            sh(*order, *self.lens, shot)

    def picture(self):
        shot = Path(os.environ['RUNNER_TEMP']) / 'pixel.bmp'
        self.capture(shot, '--type=bmp')
        # 整張圖有十幾 MB。取點時不能每次都複製，否則一張縮圖要一分鐘以上。
        raw = memoryview(shot.read_bytes())
        start, w, h = struct.unpack('<I', raw[10:14])[0], *struct.unpack('<ii', raw[18:26])
        depth = struct.unpack('<H', raw[28:30])[0] // 8
        row = (w * depth + 3) // 4 * 4
        # BMP 高度為負時由上往下存，顏色順序是藍綠紅。
        return w, abs(h), lambda x, y: raw[start + (y if h < 0 else abs(h) - 1 - y) * row + x * depth:][:3][::-1]

    def outside(self, app, text, timeout=30, **more):
        # 系統畫面不屬於待測 App，由操作程式直接找到那個項目再按。
        end, words = time.time() + timeout, self.words.get(text, (text,))
        while True:
            for word in words:
                answer = self.ask(do='press', app=app, text=word, wait=min(20 / len(words), max(1, end - time.time())), **more)
                if answer['ok']:
                    break
            if answer['ok']:
                self.trail = (getattr(self, 'trail', []) + ['系統「%s」' % text])[-14:]
                return answer
            assert time.time() < end, '系統畫面沒有出現「%s」：' % text + ' | '.join(n.label[:40] for n in self.nodes(app))[:900]

    def find(self, wanted, exact=False):
        for word in self.words.get(wanted, (wanted,)):
            node = super().find(word, exact)
            if node:
                return node
        return None

    def refuse(self):
        self.outside(self.springboard, 't Allow')

    def allow_in_settings(self):
        for left in (2, 1, 0):
            try:
                # 系統設定剛啟動時還讀不到畫面，太早查會讓操作程式中斷。
                assert self.ask(do='front', app=self.preferences, wait=30)['ok'], '沒有打開系統設定'
                time.sleep(5)
                return self.walk_settings()
            except ToolLost:
                if not left:
                    raise
                print('讀取系統設定時工具中斷，重新連線', flush=True)
                self.ready()
                # 操作程式重新啟動時會蓋住畫面，把系統設定叫回來，停在原來的位置。
                self.ask(do='activate', app=self.preferences)

    def walk_settings(self):
        # 真機會直接到 App 的設定頁。模擬器停在設定首頁，要從「Apps」找進去，而且不一定列得出這個 App。
        path, end = [], time.time() + 90
        while time.time() < end:
            if self.ask(do='seen', app=self.preferences, text='Allow Notifications', switch=True, wait=3)['ok']:
                # 主機忙的時候，開關偶爾沒收到點擊。操作程式只在還沒打開時才點，重按不會把它關回去。
                for again in range(3):
                    answer = self.outside(self.preferences, 'Allow Notifications', 30, switch=True)
                    if answer.get('value') == '1':
                        break
                    print('通知開關沒有打開，再按一次', flush=True)
                    time.sleep(2)
                assert answer.get('value') == '1', '系統設定的通知沒有打開'
                return '從系統設定打開。' + ' → '.join(path)
            seen = [n.label.strip() for n in self.nodes(self.preferences)]
            if not seen:
                time.sleep(2)
                continue
            if 'Notifications' in seen:
                step = 'Notifications'
            elif any(x.startswith('noteonce') for x in seen):
                step = 'noteonce'
            elif 'Default Apps' in seen:
                # 已經在 App 清單。捲到底還沒有就是模擬器沒列出來。
                if path.count('往下捲清單') >= 4:
                    break
                step = ''
            else:
                step = 'Apps' if 'Apps' in seen else ''
            if step:
                self.outside(self.preferences, step, exact=step != 'noteonce')
            else:
                self.ask(do='scroll', app=self.preferences)
            path.append(step or ('往下捲清單' if 'Default Apps' in seen else '往下捲'))
        print('系統設定沒有列出這個 App：' + ' | '.join(seen)[:600], flush=True)
        return None

    def forget_permission(self):
        """移除再安裝，讓系統重新詢問通知。只動專用模擬器裡的測試 App。"""
        sh('xcrun', 'simctl', 'uninstall', self.sim, ID, check=False)
        self.reinstall()

    def accept(self):
        self.outside(self.springboard, 'Allow', exact=True)

    def allow_if_asked(self):
        # 前面的項目沒有授權過時才會詢問，例如只跑這一項。
        if any(self.ask(do='seen', app=self.springboard, text=word, wait=wait)['ok'] for word, wait in zip(self.words['t Allow'], (6, 1, 1))):
            self.accept()

    def pick_day(self, was, day):
        """打開提醒時間的系統月曆，只改日期，時刻不動。點了日期就寫回欄位。"""
        def cells(at):
            # 每一格的名稱是星期與日期，例如「Friday, December 25」或「12月25日星期五」，今天那格前面多了「今天, 」。
            name = re.compile(r'(^|[ ,])(%s %d|%d月%d日(星期.)?)$' % (at.strftime('%B'), at.day, at.month, at.day))
            return [n for n in self.nodes() if name.search(n.label.strip()) and n.w > 0 and 0 <= n.center[0] <= self.size[0]]

        self.open_picker(lambda: cells(was))
        if (was.year, was.month) != (day.year, day.month):
            self.press('Next Month' if day > was else 'Previous Month')
        end = time.time() + 40
        while not (found := cells(day)):
            assert time.time() < end, '系統月曆沒有 %s：' % day + ' | '.join(n.label[:30] for n in self.nodes())[:900]
        self.trail = (getattr(self, 'trail', []) + ['月曆點 %s' % day])[-14:]
        self.tap(*found[0].center)
        time.sleep(1)
        while cells(day):
            assert time.time() < end + 40, '系統月曆沒有收起：' + ' | '.join(n.label[:30] for n in self.nodes())[:900]
            # 收起的按鈕字樣隨系統版本不同。都沒有就點月曆外面。
            done = next((n for n in self.nodes() if n.label.strip() in ('Done', 'OK', '完成') and n.w > 0), None)
            self.tap(*(done.center if done else (self.size[0] / 2, 70)))
            time.sleep(1.5)
        self.wait('記事內容')

    def arrive(self, text, timeout, due=None):
        """等通知出現並立刻點開，回傳通知上的文字。橫幅只停留幾秒，看見就要點，不能先截圖。due 是應該送達的時刻，過了還沒看到橫幅就去通知中心找。"""
        end, steps = time.time() + timeout, []
        search = min(end - 60, due + 30) if due else end - 60
        while time.time() < end:
            answer = self.ask(do='press', app=self.springboard, text=text, wait=min(20, max(1, end - time.time())))
            if answer['ok'] and self.ask(do='front', wait=8)['ok']:
                self.trail = (getattr(self, 'trail', []) + ['點通知「%s」' % answer.get('label', '')])[-14:]
                if steps:
                    print('點通知前的經過：' + '、'.join(steps[-8:]), flush=True)
                return answer.get('label', '')
            steps.append('%s %s' % (datetime.datetime.now().strftime('%H:%M:%S'), '點了「%s」但 App 沒有到前景' % answer.get('label', '') if answer['ok'] else '沒看到'))
            if answer['ok'] or time.time() > search:
                # 橫幅可能剛好收起，改到通知中心點。點了沒打開時，通知中心可能卡住，先回桌面再重開。
                if answer['ok']:
                    self.ask(do='home')
                    time.sleep(2)
                self.ask(do='center')
                time.sleep(2)
        print('點通知的經過：' + '、'.join(steps[-30:]), flush=True)
        raise AssertionError('通知沒有出現，或點了沒有打開 App')

    def put(self, name, data):
        folder = self.data / 'Documents/noteonce-copies'
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)

    def vanish(self):
        self.stop()

    def reinstall(self):
        sh('xcrun', 'simctl', 'install', self.sim, self.package, timeout=300)
        self.locate()
        self.speak()

    def reclaim(self):
        # 只終止這台模擬器裡的網頁內容程序，App 本身不動。
        found = sim_children(sh('ps', '-axo', 'pid=,ppid=,command='), self.sim, 'com.apple.WebKit.WebContent')
        assert found, '找不到網頁內容程序'
        for pid in found:
            os.kill(pid, 9)

    def health(self):
        listing = sh('ps', '-axo', 'pid=,ppid=,command=')
        mine = sim_children(listing, self.sim, '/'.join(Path(self.bundle).parts[-2:]) + '/')
        web = sim_children(listing, self.sim, 'com.apple.WebKit')
        pids = ','.join(map(str, mine + web))
        lines = sh('lsof', '-nP', '-a', '-i', '-p', pids, check=False).splitlines()[1:] if pids else []
        memory = sh('ps', '-o', 'rss=', '-p', pids, check=False).split() if pids else []
        folder = Path.home() / 'Library/Logs/DiagnosticReports'
        # 紀錄檔與系統紀錄用的是執行檔的名稱，和安裝包資料夾的大小寫不同。
        name = plistlib.loads((Path(self.bundle) / 'Info.plist').read_bytes())['CFBundleExecutable']
        crashed = [f.name for f in folder.glob(name + '-*.ips') if f.stat().st_mtime > self.began] if folder.exists() else []
        # 遠端推播註冊會去讀鑰匙圈，沒有對應權限時在系統紀錄留下錯誤。App 只用本機提醒，一筆都不該有。
        since = datetime.datetime.fromtimestamp(self.began).strftime('%Y-%m-%d %H:%M:%S')
        words = ' OR '.join('eventMessage CONTAINS[c] "%s"' % w for w in ('getRegistrationInfo', 'keychain', '-34018', 'aps-environment', 'registerForRemoteNotifications'))
        show = lambda span, more='': [x for x in sh('xcrun', 'simctl', 'spawn', self.sim, 'log', 'show', '--style', 'compact', *span, '--info', '--predicate', 'process == "%s"%s' % (name, more), timeout=900).splitlines()[1:] if x.strip()]
        remote = show(('--start', since), ' AND (%s)' % words)
        for line in remote[:10]:
            print('系統紀錄 ' + line[:400], flush=True)
        assert remote or show(('--last', '5m')), '讀不到這個 App 的系統紀錄'
        return {'當機紀錄': len(crashed), '遠端推播或鑰匙圈紀錄': len(remote), '對外連線': len([x for x in lines if '127.0.0.1' not in x and '[::1]' not in x]), '常駐記憶體 MB': round(sum(map(int, memory)) / 1024)}

    def audit(self):
        return self.ask(do='a11y').get('issues', [])

    def appearance(self, dark=False, big=False):
        self.stop()
        sh('xcrun', 'simctl', 'ui', self.sim, 'appearance', 'dark' if dark else 'light')
        sh('xcrun', 'simctl', 'ui', self.sim, 'content_size', 'accessibility-large' if big else 'large')

    def pixel(self):
        # 避開圓角與時鐘。iPad 取視窗裡的同一點，不能取到視窗外的桌面底圖。
        (x, y), (wide, high, at) = self.place(4, 200 / 3), self.picture()
        return tuple(at(round(x * wide / self.screen[0]), round(y * high / self.screen[1])))

    @property
    def device_data(self):
        # …/Devices/<id>/data/Containers/Data/Application/<id>
        root = self.data.parents[3]
        assert root.name == 'data' and root.parent.name == self.sim
        return root

    def leftovers(self):
        return [str(f.relative_to(self.data)) for area in ('Library/Caches', 'tmp') for f in (self.data / area).rglob('*.json')]

    def exports(self):
        return {f.name: f.read_bytes() for f in self.device_data.glob('Containers/Shared/AppGroup/*/File Provider Storage/noteonce-*.json')}

    def forget_exports(self):
        for f in self.device_data.glob('Containers/Shared/AppGroup/*/File Provider Storage/noteonce-*.json'):
            f.unlink()

    def browse(self, wanted, exact, above=0):
        """在系統選檔器裡走到「On My iPhone」，直到看見要找的項目並按下。iPad 只讀得到檔名，點檔名不會選取，要點上方 above 處的縮圖。"""
        end = time.time() + (180 if self.pad else 90)  # iPad 每找一次都要拍照辨識
        while not self.find(wanted, exact):
            for place in ('On My iPhone', 'Browse'):
                if self.find(place, exact=True):
                    self.press(place, exact=True)
                    break
            time.sleep(1)
            assert time.time() < end, '選檔畫面沒有「%s」：' % wanted + ' | '.join(n.label[:30] for n in self.nodes())[:900]
        if not above:
            return self.press(wanted, exact=exact)
        x, y = self.steady(wanted, exact=exact).center
        self.trail = (getattr(self, 'trail', []) + ['按「%s」上方的縮圖 %d,%d' % (wanted, x, y - above)])[-14:]
        self.tap(x, y - above)

    def choose_folder(self):
        # 選檔器有時停在「最近項目」，那裡沒有資料夾，「Open」看得到但按了沒有作用。
        end, route = time.time() + (240 if self.pad else 120), []
        if self.pad:
            # 先編譯好，才不會用掉等選檔畫面的時間。
            self.eye
        # iPad 上還不能按的「Open」是淺灰底白字，文字辨識不一定讀得到。改等「瀏覽」，並以 App 是否還被蓋住判斷有沒有收起。
        self.wait('Browse' if self.pad else 'Open', 60, exact=True)
        picking = lambda: self.find('Open', exact=True) or self.covered
        while picking():
            assert time.time() < end, '選檔器沒有接受資料夾：' + ' → '.join(route)
            seen = [n.label.strip() for n in self.nodes()]
            if self.pad and route[-1:] == ['Open'] and not self.covered:
                # 辨識一次要好幾秒，剛才判斷時還在收起的畫面已經收好了。
                return
            step = 'Open'
            if self.words['No Recents'][0] in seen or route[-1:] == ['Open']:
                step = 'Browse'
            if route[-1:] == ['Browse'] and set(self.words['On My iPhone']) & set(seen):
                step = 'On My iPhone'
            try:
                self.press(step, exact=True)
            except AssertionError:
                # 按了「Open」之後視窗正在收起，這一輪讀到的是還沒消失的舊畫面。已經收起就不用再按。
                if route[-1:] == ['Open'] and not picking():
                    return
                raise
            route.append(step)
            time.sleep(3)

    def choose_file(self, name):
        if not self.pad:
            # 選檔畫面打開要一點時間。看得到項目就照名稱點，只剩「取消」就和 iPad 一樣看圖辨識。
            end = time.time() + 12
            while time.time() < end and not self.covered and not any('noteonce-' in n.text or n.label.strip() in self.words['Browse'] for n in self.items()):
                time.sleep(.5)
            if not self.covered:
                return self.browse(name.rsplit('.', 1)[0], False)
        # iPad 上長檔名會折行並省略中段，辨識得到的是開頭。先前已清掉其他匯出檔，不會選錯。
        for _ in range(3):
            self.browse('noteonce-', False, 55)
            end = time.time() + 30
            while time.time() < end:
                # 只查 App 的項目，不做文字辨識。辨識一次要好幾秒，讀完時畫面可能已經換了。
                if any('確認還原' in n.text for n in self.items()):
                    return
                time.sleep(.5)
            if not self.covered:
                # 選檔畫面已經收起，不能再點。App 有沒有讀到檔案由後面的步驟判定。
                return
            print('點了檔案但選檔畫面沒有收起，再點一次', flush=True)
        raise AssertionError('選檔畫面沒有接受檔案')

    def today(self):
        return datetime.date.today()

    def launch(self):
        self.ask(do='launch')

    def tap(self, x, y):
        x, y = self.place(x, y)
        self.ask(do='tap', x=x, y=y)

    def drag(self, x, y, to_x, to_y):
        (x, y), (to_x, to_y) = self.place(x, y), self.place(to_x, to_y)
        self.ask(do='drag', x=x, y=y, to_x=to_x, to_y=to_y)

    def type(self, text):
        # 「開始寫」會自己打開鍵盤，還在升起時送字，整段都會不見。iPad 先等鍵盤停穩。
        # 一直沒有鍵盤就是沒有輸入焦點，不替 App 補點，照樣送出，由輸入欄的內容判定。
        end, before = time.time() + 10, None
        while self.pad and time.time() < end:
            top = self.keyboard()
            if top is not None and top == before:
                break
            before = top
            time.sleep(.5)
        self.ask(do='type', text=text)

    def dismiss(self, button):
        assert self.ask(do='dismiss', text=button)['ok'], '找不到「%s」' % button
        self.trail = (getattr(self, 'trail', []) + ['關閉視窗「%s」' % button])[-14:]

    def home(self):
        self.ask(do='home')

    def foreground(self):
        self.ask(do='activate')

    def touches(self, seconds=60):
        try:
            text = sh('xcrun', 'simctl', 'spawn', self.sim, 'log', 'show', '--style', 'compact', '--last', '%ds' % seconds,
                      '--predicate', 'subsystem == "com.apple.WebKit" AND category == "ViewGestures"', check=False, timeout=120)
        except subprocess.TimeoutExpired:
            return ''
        rows = [line[11:23] + ' ' + line.split('ViewGestures]')[-1].split('(0x')[0].strip() for line in text.splitlines() if 'ViewGestures]' in line]
        return '\n觸控紀錄 ' + ('；'.join(rows[-12:]) or '沒有任何點擊送進 App') + '，現在 ' + time.strftime('%H:%M:%S')

    def process(self):
        return sim_children(sh('ps', '-axo', 'pid=,ppid=,command='), self.sim, '/'.join(Path(self.bundle).parts[-2:]) + '/')

    def aim(self, harsh):
        # 先查好程序編號，按下後才能立刻終止。harsh 連同網頁的儲存程序一起終止。
        listing = sh('ps', '-axo', 'pid=,ppid=,command=')
        app = sim_children(listing, self.sim, '/'.join(Path(self.bundle).parts[-2:]) + '/')
        web = sim_children(listing, self.sim, 'com.apple.WebKit') if harsh else []
        assert app and (web or not harsh), 'App 或它的網頁程序沒有在執行'
        self.targets = app + web

    def kill(self):
        for pid in self.targets:
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass

    def stop(self):
        sh('xcrun', 'simctl', 'terminate', self.sim, ID, check=False)
        time.sleep(1)

    def tap_and_kill(self, node, delay):
        timer = threading.Timer(delay, self.kill)
        timer.start()
        self.tap(*node.center)
        timer.join()

    def reset(self):
        self.stop()
        for area in ('Documents', 'Library/Caches', 'Library/Preferences', 'Library', 'tmp'):
            for item in (self.data / area).glob('*'):
                if area == 'Library' and item.name in ('Caches', 'Preferences'):
                    continue
                shutil.rmtree(item) if item.is_dir() and not item.is_symlink() else item.unlink()
        self.speak()

    def evict(self):
        store = self.data / 'Library/WebKit'
        assert any(store.rglob('*')), '找不到網頁儲存'
        shutil.rmtree(store)

    def files(self):
        folder = self.data / 'Documents/noteonce-copies'
        return [(f.name, f.read_bytes()) for f in folder.iterdir()] if folder.exists() else []

    def shot(self, name):
        try:
            self.capture(self.proof / (name + '.png'))
        except RuntimeError as error:
            print('截圖沒有成功', clean(str(error)), flush=True)

    def close(self):
        try:
            self.ask(do='quit')
            self.runner.wait(60)
        except Exception:
            self.runner.kill()
        sh('xcrun', 'simctl', 'shutdown', self.sim, check=False)


class Android(Phone):
    home_dir = '/data/user/0/' + ID
    field = '輸入欄'
    ways = 'force-stop', 'SIGKILL'
    # 沒有精確鬧鐘授權時，Android 會把提醒延後，最多約排程長度的四分之三、上限一小時。兩則隔開，第二則才不會在 App 剛打開時到期。
    remind_after, remind_gap, settled_first = 240, 480, True

    def __init__(self, out, proof):
        self.proof = proof
        image = os.environ.get('IMAGE') or 'system-images;android-36;google_apis;x86_64'
        os.environ['ANDROID_AVD_HOME'] = str(Path(os.environ['RUNNER_TEMP']) / 'avd')
        Path(os.environ['ANDROID_AVD_HOME']).mkdir(exist_ok=True)
        subprocess.run(['sdkmanager', 'emulator', image], input='y\n' * 20, text=True, check=True, stdout=subprocess.DEVNULL, timeout=900)
        subprocess.run(['avdmanager', 'create', 'avd', '-f', '-n', 'core', '-k', image, '-d', 'pixel_5'], input='no\n', text=True, check=True, timeout=120)
        self.log = open(Path(os.environ['RUNNER_TEMP']) / 'emulator.log', 'w')
        self.emulator = subprocess.Popen(['emulator', '@core', '-no-window', '-no-snapshot', '-no-audio', '-no-boot-anim', '-gpu', 'swiftshader_indirect', '-memory', '3072', '-timezone', 'Asia/Taipei'],
                                         stdout=self.log, stderr=subprocess.STDOUT)
        self.boot()
        self.package = out / 'app.apk'
        sh('adb', 'install', '-r', self.package, timeout=300)
        self.speak()
        reader = Path(os.environ['RUNNER_TEMP']) / 'reader.apk'
        sh('bash', HERE / 'reader/build.sh', reader, timeout=300)
        sh('adb', 'install', '-r', reader, timeout=300)
        view = re.search(r': \(([^)]+)\)', self.adb('dumpsys webviewupdate | grep "Current WebView package"', check=False) or '')
        self.info = {'os': 'Android ' + self.adb('getprop ro.build.version.release').strip(), 'device': 'pixel_5 x86_64',
                     'webview': view[1] if view else '', 'network': '飛航模式 ' + self.adb('settings get global airplane_mode_on').strip()}
        self.size = tuple(map(int, re.findall(r'(\d+)x(\d+)', self.adb('wm size'))[-1]))

    def boot(self):
        end = time.time() + 500
        while sh('adb', 'shell', 'getprop', 'sys.boot_completed', check=False).strip() != '1':
            if time.time() > end or self.emulator.poll() is not None:
                self.log.flush()
                raise RuntimeError('模擬器沒有開機，結束碼 %s\n' % self.emulator.poll() + Path(self.log.name).read_text()[-3000:])
            time.sleep(3)
        # 只有拋棄式模擬器能取得 root，用來讀副本檔與模擬儲存被清掉。App 本身不可除錯。
        # 剛開機時 adb 服務可能還沒就緒，確認真的取得 root 才往下走。
        for left in range(20, -1, -1):
            sh('adb', 'root', check=False)
            time.sleep(3)
            if sh('adb', 'shell', 'id', '-u', check=False).strip() == '0':
                break
            assert left, '模擬器沒有取得 root'
        # 較新的系統回報開機完成時，設定服務可能還沒起來。
        end = time.time() + 180
        while 'found' not in self.adb('service check settings', check=False).replace('not found', '') and time.time() < end:
            time.sleep(3)
        self.motion(False)
        end = time.time() + 120
        while 'auncher' not in self.adb('dumpsys window | grep mCurrentFocus', check=False) and time.time() < end:
            time.sleep(3)
        self.adb('cmd connectivity airplane-mode enable; svc power stayon true; settings put system screen_off_timeout 1800000; wm dismiss-keyguard')

    def motion(self, on):
        for setting in ('window_animation_scale', 'transition_animation_scale', 'animator_duration_scale'):
            self.adb('settings put global %s %d' % (setting, on))

    def adb(self, command, **options):
        return sh('adb', 'shell', command, **options)

    def speak(self, tag=None):
        """這個 App 的語言，和使用者在系統「設定」裡替單一 App 選語言相同。系統本身維持英文。App 開著時會立刻換。"""
        tag = tag or self.tongue
        self.adb('cmd locale set-app-locales %s --user 0 --locales %s' % (ID, tag))
        now = self.adb('cmd locale get-app-locales %s --user 0' % ID)
        assert tag in now, 'App 語言沒有換成 %s：%s' % (tag, now)

    heard = False

    @contextlib.contextmanager
    def listening(self, explore=False):
        """改由一直連著的讀屏服務讀畫面，和 TalkBack 的使用方式相同。explore 會連同觸控探索一起打開，這時不能用座標點擊。

        uiautomator 每讀一次就連線再斷線，網頁重新建立後，這版 WebView 常因此只剩一部分內容。"""
        self.adb('settings put secure enabled_accessibility_services lab.reader/lab.reader.Reader; settings put secure accessibility_enabled 1')
        self.heard = True
        try:
            end = time.time() + 60
            while self.hear(5, explore) is None:
                assert time.time() < end, '讀屏服務沒有連上'
            yield
        finally:
            self.heard = False
            self.adb('settings delete secure enabled_accessibility_services; settings put secure accessibility_enabled 0', check=False)
            time.sleep(2)

    def hear(self, timeout=15, explore=None):
        folder, key = '/data/user/0/lab.reader/files/', uuid.uuid4().hex
        self.adb('am broadcast -a lab.reader.DUMP -p lab.reader --es id ' + key + ('' if explore is None else ' --ez explore ' + str(explore).lower()), check=False)
        end = time.time() + timeout
        while time.time() < end:
            raw = self.adb('cat %s%s.json 2>/dev/null && rm -f %s*' % (folder, key, folder), check=False)
            if raw.startswith('['):
                return json.loads(raw)
            time.sleep(.3)
        return None

    def nodes(self):
        if self.heard:
            rows, hidden = [], None
            for kind, label, value, hint, a, b, c, d, visible, depth in self.hear() or []:
                # 看不見的項目連同裡面的內容都不算，和 uiautomator 的規則相同。
                if hidden is not None and depth > hidden:
                    continue
                hidden = None if visible else depth
                if not visible:
                    continue
                extra = '\n'.join(filter(None, ('輸入欄' if kind == 'android.widget.EditText' else '', hint)))
                if label or value or extra:
                    rows.append(Node(label or value, value, a, b, c - a, d - b, extra))
            return rows
        for _ in range(8):
            raw = sh('adb', 'exec-out', 'uiautomator', 'dump', '/dev/tty', check=False, timeout=60)
            if '<hierarchy' in raw:
                rows = []
                for x in ET.fromstring(raw[raw.index('<?xml'):raw.rindex('</hierarchy>') + 12]).iter('node'):
                    a, b, c, d = map(int, re.findall(r'-?\d+', x.get('bounds')))
                    # 空白輸入欄在這份輸出裡沒有名稱，只能由類別辨認。
                    extra = '輸入欄' if x.get('class') == 'android.widget.EditText' else ''
                    extra = '\n'.join(filter(None, (extra, x.get('hint'))))
                    if x.get('text') or x.get('content-desc') or extra:
                        rows.append(Node(x.get('content-desc') or x.get('text'), x.get('text'), a, b, c - a, d - b, extra))
                return rows
            time.sleep(.5)
        return []

    def find(self, wanted, exact=False):
        node = super().find(wanted, exact)
        if node or wanted not in ('記事內容', '搜尋原文'):
            return node
        # 這兩個輸入欄打開時，畫面上只有它是可操作的第一個輸入欄。
        return super().find('輸入欄') if super().find('編輯記事' if wanted == '記事內容' else '近 30 天') else None

    def keyboard(self):
        found = re.search(r'type=ime frame=\[-?\d+,(-?\d+)\]\[-?\d+,(-?\d+)\] visible=true', self.adb('dumpsys window', check=False))
        return int(found[1]) if found and int(found[2]) - int(found[1]) > 200 else None

    def picture(self):
        raw = memoryview(sh('adb', 'exec-out', 'screencap', text=False))
        w, h = struct.unpack('<II', raw[:8])
        start = len(raw) - w * h * 4
        return w, h, lambda x, y: raw[start + (y * w + x) * 4:][:3]

    def hush(self):
        if 'mInputShown=true' in self.adb('dumpsys input_method', check=False):
            self.adb('input keyevent BACK')
            time.sleep(1)

    def steady(self, wanted, timeout=30, exact=False):
        # 每讀一次畫面要幾秒。先等動畫播完再讀，多半一次就準。
        time.sleep(max(0, 1 - (time.time() - getattr(self, 'tapped', 0))))
        node, end, nudged = self.wait(wanted, timeout, exact), time.time() + timeout, False
        while wanted in ('記事內容', '搜尋原文', '上一週', '下一週'):
            # 輸入欄會隨鍵盤往上移，換週時整頁會滑動。連續兩次相同才算數，否則會按到隔壁。
            time.sleep(1.5)
            again = self.wait(wanted, timeout, exact)
            other = self.find('下一週' if wanted == '上一週' else '上一週') if '週' in wanted else None
            # 兩個箭頭在畫面左右對稱。整頁還在滑動時，無障礙樹可能連續兩次都停在半路，光看位置不變會按空。
            level = not other or abs(again.center[0] + other.center[0] - self.size[0]) < 12
            if level and abs(again.x - node.x) + abs(again.y - node.y) < 3:
                break
            if not level and not nudged and time.time() > end - timeout / 2:
                # 畫面早就停了，無障礙樹卻一直停在滑到一半的位置。回主畫面再回來，讓系統重新讀取，只做一次。
                nudged, end = True, time.time() + timeout
                self.reread = getattr(self, 'reread', 0) + 1
                print('「%s」的位置停在半路，重新讀取：%s、%s' % (wanted, again.center, other.center), flush=True)
                self.adb('input keyevent HOME')
                time.sleep(2)
                self.adb('am start -n ' + ID + '/.MainActivity')
                time.sleep(2)
            assert time.time() < end, '「%s」一直在移動' % wanted
            node = again
        return node

    def ready(self):
        # 上一項若停在通知欄或系統畫面，先收起來，不讓後面跟著失敗。
        self.adb('cmd statusbar collapse', check=False)

    def tap_any(self, *words):
        """系統畫面的字會隨版本改大小寫。依序找，按到就回傳那個字。"""
        nodes = self.nodes()
        for word in words:
            for n in nodes:
                if n.label.strip().lower() == word.lower():
                    self.trail = (getattr(self, 'trail', []) + ['系統「%s」' % n.label])[-14:]
                    self.tap(*n.center)
                    time.sleep(1)
                    return word
        return None

    folder = '/sdcard/Documents/noteonce-lab'

    def leftovers(self):
        return self.adb('find ' + self.home_dir + "/cache -name '*.json'").split()

    def exports(self):
        names = self.adb('ls ' + self.folder).split()
        return {n: sh('adb', 'exec-out', 'cat', self.folder + '/' + n, text=False) for n in names}

    def forget_exports(self):
        self.adb('rm -rf %s; mkdir -p %s' % (self.folder, self.folder))

    def browse(self, arrived, wanted):
        """在系統選檔器裡一層層走到匯出資料夾，直到 arrived 成立。"""
        model, end = self.adb('getprop ro.product.model').strip(), time.time() + 120
        while True:
            seen = [n.label.strip() for n in self.nodes()]
            if arrived(seen):
                return
            assert time.time() < end, '選檔器裡找不到「%s」：' % wanted + ' | '.join(seen)[:900]
            # 位置列也會出現上層名稱，已經走到 Documents 就不再按它。
            inside = 'Files in Documents' in seen
            if not self.tap_any('noteonce-lab', *(() if inside else ('Documents', model, 'Show roots'))):
                time.sleep(1)

    def choose_folder(self):
        self.browse(lambda seen: 'Files in noteonce-lab' in seen, 'noteonce-lab')
        assert self.tap_any('Use this folder'), '沒有「USE THIS FOLDER」'
        self.wait('llow', 30)
        assert self.tap_any('Allow'), '沒有「ALLOW」：' + ' | '.join(n.label[:40] for n in self.nodes())

    def choose_file(self, name):
        self.browse(lambda seen: name in seen, name)
        assert self.tap_any(name)

    def refuse(self):
        self.press('t allow')

    def allow_in_settings(self):
        end = time.time() + 30
        while 'com.android.settings' not in self.adb('dumpsys window | grep mCurrentFocus', check=False):
            assert time.time() < end, '沒有打開系統設定'
            time.sleep(1)
        self.shot('09-settings')
        # 已確認打開的是系統設定。開關本身以指令代替，系統畫面不是待測項目。
        self.adb('pm grant ' + ID + ' android.permission.POST_NOTIFICATIONS')
        return '已打開系統設定，開關以指令代替'

    def notice(self, text, timeout):
        end = time.time() + timeout
        while time.time() < end:
            for record in self.adb('dumpsys notification --noredact').split('NotificationRecord(')[1:]:
                if 'pkg=' + ID in record.split('\n')[0] and text in record:
                    assert re.search(r'(mImportance=DEFAULT|importance=3)\b', record), '提醒的重要性太低，會被系統收到最底下'
                    return record
            time.sleep(2)
        raise AssertionError('沒有出現通知「%s」，排程剩 %s' % (text, self.scheduled()))

    def arrive(self, text, timeout, due=None):
        record = self.notice(text, timeout)
        # 系統送出這則通知的時刻，和 App 排程用的是同一個時鐘。
        posted = re.search(r'mCreationTimeMs=(\d{13})\b', record)
        self.posted = int(posted[1]) / 1000 if posted else None
        self.adb('cmd statusbar expand-notifications')
        self.snap('09-notice')
        self.press(text)
        return record

    def alarms(self):
        """系統裡屬於這個 App 的排程，{編號: 內容}。"""
        return dict(re.findall(r'(?:RTC|ELAPSED)\w* #\d+: Alarm\{(\w+) ([^}]*)' + re.escape(ID), self.adb('dumpsys alarm')))

    def scheduled(self):
        return len(self.alarms())

    def windows(self):
        """這個 App 每一則排程允許系統延後多久，單位毫秒。0 是準時，負數是由系統自行決定。"""
        text, found = self.adb('dumpsys alarm'), []
        for key in self.alarms():
            rest = text[text.index('Alarm{' + key):][:1500]
            value = re.search(r'window=([+-]?)(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m(?!s))?(?:(\d+)s)?(?:(\d+)ms|(\d+))?', rest)
            if value:
                d, h, m, s, ms, plain = (int(x or 0) for x in value.groups()[1:])
                found.append((-1 if value[1] == '-' else 1) * ((((d * 24 + h) * 60 + m) * 60 + s) * 1000 + ms + plain))
        return found

    def due(self):
        times = [re.search(r'origWhen (\d+)', x) for x in self.alarms().values()]
        if None in times:
            print('系統排程沒有列出時刻', flush=True)
            return None
        return sorted(round(int(x[1]) / 1000) for x in times)

    def pick_day(self, was, day):
        """打開提醒時間的系統轉盤，只改日期，時刻不動。一次撥一格，看到要的日期才按「設定」。"""
        # 上排是年、月、日，下排是時、分。取上排最右邊的一到兩位數字。英文介面的上排是月、日、年，月份是文字，也適用。
        number = lambda n: re.fullmatch(r'\d{1,2}', n.value)

        def dials(seen):
            boxes = [n for n in seen if '輸入欄' in n.text and number(n)]
            top = min((n.y for n in boxes), default=0)
            return sorted((n for n in boxes if n.y - top < n.h / 2), key=lambda n: -n.x)

        self.open_picker(lambda: dials(self.nodes()))
        end = time.time() + 90
        while True:
            seen = self.nodes()
            wheels = dials(seen)
            if wheels and int(wheels[0].value) == day.day:
                break
            assert time.time() < end, '系統轉盤沒有轉到 %s：' % day + ' | '.join(n.label[:30] for n in seen)[:900]
            if wheels:
                x, y = wheels[0].center
                # 目前數字的下面一格是後一天，上面一格是前一天。跨月時系統會一起換月。
                step = self.size[0] / 393 * 50
                near = [n for n in seen if abs(n.center[0] - x) < wheels[0].w / 2 and 9 < (n.center[1] - y) * (1 if day > was else -1) < step * 2.2
                        and number(n) and n not in wheels]
                self.tap(*(min(near, key=lambda n: abs(n.center[1] - y)).center if near else (x, y + (step if day > was else -step))))
            time.sleep(1)
        self.trail = (getattr(self, 'trail', []) + ['轉盤選 %s' % day])[-14:]
        assert self.tap_any('設定', '確定', 'Set', 'OK'), '轉盤沒有「設定」：' + ' | '.join(n.label[:30] for n in self.nodes())[:900]
        self.wait('記事內容')

    def copy_all(self):
        """複製目前輸入欄的全文，再收起鍵盤與編輯頁。複製後左下角會浮出系統的剪貼簿預覽，所以只用按鍵，不點畫面。"""
        for keys in ('113 29', '113 31'):  # Ctrl+A、Ctrl+C
            self.adb('input keycombination ' + keys)
            time.sleep(1)
        self.hush()
        self.back()

    def paste(self):
        self.adb('input keycombination 113 50')  # Ctrl+V
        time.sleep(1)

    def keep_permission(self):
        # Android 清掉 App 資料時會連授權一起重設，iOS 不會。拒絕與允許的流程前面已經驗過。
        self.adb('pm grant ' + ID + ' android.permission.POST_NOTIFICATIONS')

    def after_reboot(self, report):
        # 重新開機會清空系統紀錄，先核對到目前為止沒有當機。
        so_far = self.health()
        assert not so_far['當機紀錄'] and not so_far['無回應'], so_far
        sh('adb', 'reboot', check=False)
        time.sleep(15)
        self.boot()
        end = time.time() + 120
        while not self.scheduled():
            assert time.time() < end, '重新開機後提醒不見了'
            time.sleep(3)
        report['重新開機後仍有排程'] = self.scheduled()
        self.launch()
        self.wait('已完成', 120)

    def vanish(self):
        # force-stop 會連排程一起取消，那是系統的規則。這裡只讓程序消失。
        for pid in self.adb('pidof ' + ID, check=False).split():
            self.adb('kill -9 ' + pid, check=False)
        time.sleep(1)

    def put(self, name, data):
        local = Path(os.environ['RUNNER_TEMP']) / 'copy.json'
        local.write_bytes(data)
        sh('adb', 'push', local, '/data/local/tmp/copy.json')
        inside = self.home_dir + '/files'
        self.adb('mkdir -p {0}/noteonce-copies && cp /data/local/tmp/copy.json {0}/noteonce-copies/{1} && chown -R $(stat -c %u:%g {2}) {0} && restorecon -R {0}'.format(inside, name, self.home_dir))

    def clock(self, time_of_day, keep=False):
        """調整拋棄式模擬器的時鐘，讓固定時刻的提醒可以等到。None 改回主機的時間。keep 時 App 照常開著。"""
        if not keep:
            self.stop()
        now = datetime.datetime.now(self.zone)
        if time_of_day:
            hour, minute, second = map(int, (time_of_day + ':00').split(':')[:3])
            now = now.replace(hour=hour, minute=minute, second=second)
        self.adb('settings put global auto_time 0; date ' + now.strftime('%m%d%H%M%Y.%S'))
        shown = self.adb('date +%H:%M').strip()
        assert shown == now.strftime('%H:%M') or not time_of_day, '時鐘沒有調整成功：' + shown

    def back(self):
        self.adb('input keyevent BACK')
        time.sleep(1)

    def in_front(self):
        return ID in self.adb('dumpsys window | grep mCurrentFocus', check=False)

    def reinstall(self):
        sh('adb', 'install', '-r', self.package, timeout=300)

    def reclaim(self):
        found = self.adb("ps -A -o PID,NAME | grep sandboxed_process | awk '{print $1}'").split()
        assert found, '找不到網頁程序'
        self.adb('kill -9 ' + ' '.join(found), check=False)

    def reclaim_and_return(self):
        # 等新的網頁程序出現才開始讀，避免把收回前的內容當成恢復後的結果。
        listing = "ps -A -o PID,NAME | grep sandboxed_process | awk '{print $1}'"
        old, end = set(self.adb(listing).split()), time.time() + 60
        self.reclaim()
        while not set(self.adb(listing, check=False).split()) - old:
            assert time.time() < end, '網頁程序沒有恢復'
            time.sleep(.5)

    def health(self):
        crashed = len(re.findall('Process: ' + re.escape(ID), self.adb('logcat -b crash -d', check=False)))
        frozen = len(re.findall('ANR in ' + re.escape(ID), self.adb('logcat -b system -d', check=False)))
        total = re.search(r'TOTAL PSS:\s+(\d+)', self.adb('dumpsys meminfo ' + ID, check=False))
        web = [int(m) for m in re.findall(r'^\s*([\d,]+)K: com\.google\.android\.webview:sandboxed_process', self.adb('dumpsys meminfo | head -200', check=False).replace(',', ''), re.M)]
        return {'當機紀錄': crashed, '無回應': frozen, '啟動指令沒有回覆次數': getattr(self, 'retried', 0), '無障礙樹重新讀取次數': getattr(self, 'reread', 0), '記憶體 PSS MB 不含網頁程序': round(int(total[1]) / 1024) if total else None, '網頁程序 PSS MB': round(sum(web[:1]) / 1024) if web else None}

    def appearance(self, dark=False, big=False):
        self.stop()
        self.adb('cmd uimode night ' + ('yes' if dark else 'no') + '; settings put system font_scale ' + ('1.3' if big else '1.0'))
        time.sleep(2)

    def pixel(self):
        return tuple(self.picture()[2](12, 20))

    def today(self):
        return datetime.date.fromisoformat(self.adb('date +%F').strip())

    def launch(self):
        try:
            self.adb('am start -W -n ' + ID + '/.MainActivity', timeout=90)
        except subprocess.TimeoutExpired:
            # 剛開機的系統偶爾不回覆這個指令。畫面有沒有出現由後面的步驟判定，這裡只留紀錄。
            self.retried = getattr(self, 'retried', 0) + 1
            print('啟動指令沒有回覆，第 %d 次' % self.retried, flush=True)
            self.adb('am start -n ' + ID + '/.MainActivity', timeout=60, check=False)

    def wait(self, wanted, timeout=60, exact=False):
        """同一個程序重新建立網頁後，這版 WebView 有時只交出不完整的無障礙樹，畫面本身正常。

        看得到送出按鈕，卻少了「設定」「搜尋」或「更多操作」，就是這種情況。回主畫面再回來，讓系統重新讀取。
        頁面若真的空白，這樣做也不會通過。"""
        end, again = time.time() + timeout, 0
        while True:
            try:
                return super().wait(wanted, min(20, max(1, end - time.time())), exact)
            except AssertionError:
                seen = [n.label.strip() for n in self.nodes()]
                if time.time() >= end:
                    raise
                partial = '送出記事' in seen and not all(any(w in x for x in seen) for w in ('設定', '搜尋', '更多操作'))
                if partial or set(seen) <= {'', 'noteonce'}:
                    self.reread = getattr(self, 'reread', 0) + 1
                    # 重新讀取本身就要十多秒，不能算進等待時間。最多三次，之後照原本的期限判定。
                    again += 1
                    if again <= 3:
                        end = max(end, time.time() + 25)
                    print('無障礙樹不完整，重新讀取第 %d 次：%s' % (self.reread, seen), flush=True)
                    thumbnail(self, 'reread-%d' % self.reread)
                    if self.reread % 2:
                        self.adb('input keyevent HOME')
                        time.sleep(2)
                        self.adb('am start -n ' + ID + '/.MainActivity')
                    else:
                        # 用鍵盤移動焦點，不會改動任何資料，網頁會重新送出目前的項目。
                        self.adb('input keyevent TAB')

    foreground = launch

    def tap(self, x, y):
        self.adb('input tap %d %d' % (x, y))
        self.tapped = time.time()

    def drag(self, x, y, to_x, to_y):
        self.adb('input swipe %d %d %d %d 250' % (x, y, to_x, to_y))
        self.tapped = time.time()

    def type(self, text):
        # App 是中文時，系統鍵盤也跟著換成中文，會把 < 和 > 改成《》。那是鍵盤的功能，和 App 無關。要原樣輸入時先停用鍵盤，字會直接送進欄位。
        board = self.adb('settings get secure default_input_method').strip() if set(text) & set('<>') else ''
        if board:
            self.adb('ime disable ' + board)
            time.sleep(1)
        self.adb('input text ' + shlex.quote(text))
        if board:
            time.sleep(1)
            self.adb('ime enable {0} && ime set {0}'.format(board))
            time.sleep(1)

    def home(self):
        self.adb('input keyevent HOME')

    def process(self):
        return self.adb('pidof ' + ID, check=False).split()

    def aim(self, harsh):
        # am 指令本身要數百毫秒，要精準打斷時先查好程序編號直接終止。
        pid = self.adb('pidof ' + ID).split()
        assert pid, 'App 沒有在執行'
        self.end = 'kill -9 ' + pid[0] if harsh else 'am force-stop ' + ID

    def kill(self):
        self.adb(self.end)

    def stop(self):
        self.adb('am force-stop ' + ID)
        time.sleep(1)

    def tap_and_kill(self, node, delay):
        self.adb('input tap %d %d & sleep %.2f; %s' % (*node.center, delay, self.end))

    def confirm_and_kill(self, node, delay):
        """按下、等待、截圖、立刻終止都在同一個 shell 內。回傳截圖中勾選圈是否已填滿，證明終止前畫面已確認。"""
        self.adb('input tap %d %d; sleep %.2f; screencap /data/local/tmp/ack.raw; %s' % (*node.center, delay, self.end))
        raw = sh('adb', 'exec-out', 'cat', '/data/local/tmp/ack.raw', text=False)
        w, h = struct.unpack('<II', raw[:8])
        pixels, x = raw[len(raw) - w * h * 4:], int(node.center[0])
        top, filled = int(node.y - node.h), 0
        for y in range(max(0, top), min(h, int(top + node.h * 6))):
            for dx in range(-24, 25, 4):
                at = (y * w + x + dx) * 4
                filled += sum(abs(a - b) for a, b in zip(pixels[at:at + 3], TICK)) < 24
        return filled > 120

    def reset(self):
        self.adb('pm clear ' + ID)
        # 清掉資料時系統會連這個 App 的語言一起重設。
        self.speak()

    def evict(self):
        assert self.adb('ls ' + self.home_dir + '/app_webview', check=False).strip(), '找不到網頁儲存'
        self.adb('rm -rf ' + self.home_dir + '/app_webview')

    def files(self):
        folder = self.home_dir + '/files/noteonce-copies'
        names = self.adb('ls ' + folder + ' 2>/dev/null', check=False).split()
        return [(n, sh('adb', 'exec-out', 'cat', folder + '/' + n, text=False)) for n in names]

    def shot(self, name):
        (self.proof / (name + '.png')).write_bytes(sh('adb', 'exec-out', 'screencap', '-p', text=False, check=False))

    def close(self):
        sh('adb', 'emu', 'kill', check=False)
        try:
            self.emulator.wait(60)
        except subprocess.TimeoutExpired:
            self.emulator.kill()


def thumbnail(p, name, shot=None):
    """把縮小的畫面印進紀錄。只在 GitHub 執行時需要，那裡的附件不一定取得到。shot 是先前拍好的畫面，只有縮圖，所以也存成檔案。"""
    if LOCAL and not shot or not hasattr(p, 'picture'):
        return
    try:
        w, h, at = shot or p.picture()
        step = max(1, w // 300)
        rows = b''.join(b'\0' + b''.join(bytes(at(x, y)) for x in range(0, w - step + 1, step)) for y in range(0, h - step + 1, step))
        size = struct.pack('>II', len(range(0, w - step + 1, step)), len(range(0, h - step + 1, step)))
        chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
        png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', size + b'\x08\x02\0\0\0') + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b'')
        if shot:
            (p.proof / (name + '.png')).write_bytes(png)
        text = '' if LOCAL else base64.b64encode(png).decode()
        for n in range(0, len(text), 4000):
            print('THUMB %s %s' % (name, text[n:n + 4000]), flush=True)
    except Exception as problem:
        print('縮圖沒有成功 ' + str(problem)[:200], flush=True)


def fresh(p, report):
    """每一輪都把模擬器清空重開，再按第一下。網頁自己記下有沒有收到。"""
    rows = report['逐輪'] = []
    for n in range(1, 13):
        try:
            p.close()
        except Exception as error:
            print('關閉', str(error)[:80], flush=True)
        sh('xcrun', 'simctl', 'shutdown', p.sim, check=False)
        sh('xcrun', 'simctl', 'erase', p.sim, timeout=300)
        prefs = Path.home() / 'Library/Developer/CoreSimulator/Devices' / p.sim / 'data/Library/Preferences/.GlobalPreferences.plist'
        prefs.parent.mkdir(parents=True, exist_ok=True)
        prefs.write_bytes(plistlib.dumps({'AppleLanguages': ['en-US'], 'AppleLocale': 'en_US', 'AppleKeyboards': ['en_US@sw=QWERTY;hw=Automatic']}))
        booted = time.time()
        sh('xcrun', 'simctl', 'bootstatus', p.sim, '-b', timeout=900)
        sh('xcrun', 'simctl', 'install', p.sim, p.package, timeout=600)
        p.locate(); p.speak(); p.connect()
        row = {'輪': n, '開機後秒數': round(time.time() - booted), '負載': sh('sysctl', '-n', 'vm.loadavg').strip()}
        try:
            p.launch()
            p.wait('開始寫', 240, exact=True)
            for word in ('開始寫',):
                box = p.steady(word, 60, exact=True)
                before = [x.label for x in p.nodes() if 'taplog' in x.label][:1]
                p.tap(*box.center)
                try:
                    p.gone('從備份匯入', 15)
                    row['歡迎頁'] = '有反應'
                except AssertionError:
                    row['歡迎頁'] = '沒有反應'
                    row['網頁紀錄'] = [x.label for x in p.nodes() if 'taplog' in x.label][:1]
                    row['按之前'] = before
                    p.tap(*box.center)
                    p.gone('從備份匯入', 60)
                    row['第二下'] = '有反應'
            p.add('R1', 1)
            box = p.steady('完成', 30, exact=True)
            p.tap(*box.center)
            try:
                p.wait('已完成 1 / 1', 15)
                row['打勾'] = '有反應'
            except AssertionError:
                row['打勾'] = '沒有反應'
                row['打勾網頁紀錄'] = [x.label for x in p.nodes() if 'taplog' in x.label][:1]
        except (AssertionError, RuntimeError) as error:
            row['中斷'] = str(error)[:200]
        rows.append(row)
        print('新機', json.dumps(row, ensure_ascii=False), flush=True)


def cold_start(p, report):
    started = time.time()
    p.launch()
    p.wait('開始寫', 240, exact=True)
    report['首次可見秒數'] = round(time.time() - started, 1)
    p.snap('01-welcome')
    width, height = p.size
    for word in ('一天一頁，', '只存在這支手機', '開始寫', '從備份匯入'):
        n = p.wait(word)
        assert n.x >= -1 and n.x + n.w <= width + 1 and n.y + n.h <= height + 1, '歡迎頁的「%s」超出畫面' % word
    assert not p.find('送出記事') and not p.find('設定', exact=True), '歡迎頁後面的頁面仍可被讀屏走到'
    p.press('開始寫', exact=True)
    p.gone('從備份匯入')
    # 按下後直接可以打字，不用再點一次輸入欄。
    p.type('HI')
    end = time.time() + 20
    while p.typed(raw=True).strip() != 'HI':
        assert time.time() < end, '按「開始寫」後不能直接打字：「%s」' % p.typed(raw=True)
    p.hush()
    p.press('送出記事')
    p.wait('已完成 0 / 1')
    p.stop()
    p.launch()
    p.wait('已完成 0 / 1', 120)
    assert not p.find('開始寫'), '第二次打開又出現歡迎頁'
    p.reset()
    p.begin()
    p.snap('01-first')
    if os.environ.get('SHOW_TREE'):
        for n in p.nodes():
            print(repr(n.text), round(n.x), round(n.y), round(n.w), round(n.h))
    assert p.code()[0] == 0
    p.top = p.wait('設定').y
    # 沒有打開的日期輪播與月曆不能出現在讀屏的範圍內。
    assert not p.find('返回日頁') and not p.find('上個月'), '看不見的頁面仍可被讀屏走到'
    # 首發版不得有測試外殼的按鈕，也不得一打開就要求權限。
    for word in ('虛構', '驗收', '核對', '重開記事', '重新載入', 'dev'):
        assert not p.find(word), '首頁出現「%s」' % word
    p.menu('關於 noteonce')
    p.wait(json.loads((HERE.parents[1] / 'R1-05/core/version.json').read_text())['version'])
    p.wait('support@')
    p.snap('01-about')
    p.press('隱私權政策　›', exact=True)
    p.wait('不會把你的記事傳給我們')
    for word in ('iPhone', 'iCloud') if isinstance(p, Android) else ('Android', 'Google'):
        assert not p.find(word), '政策提到另一個平台：' + word
    p.snap('01-policy')
    p.press('完成', exact=True)
    p.wait('support@')
    p.press('完成', exact=True)
    p.gone('不需要帳號')


def confirmed_kills(p, report):
    """每輪都從空庫開始：新增一筆、勾選、畫面確認後立刻終止，冷開後必須仍是同一筆且已完成。"""
    rows, attempt = [], 0
    report['逐輪'], report['工具中斷重做'] = rows, 0
    while len([r for r in rows if r['終止前已確認']]) < ROUNDS:
        attempt += 1
        assert attempt <= ROUNDS + 12, '太多輪沒有完成'
        try:
            rows.append(confirmed_round(p, attempt))
        except ToolLost as lost:
            report['工具中斷重做'] += 1
            print('工具中斷，第 %d 輪作廢重做：%s' % (attempt, str(lost).split('error:')[-1][:200]), flush=True)
            p.ready()
            if p.acknowledged:
                # 終止前畫面已經確認，工具斷了也要查結果，不能當成沒發生。
                p.stop()
                p.launch()
                p.wait('已完成 1 / 1', 120)
                assert p.code()[0] == 1 and p.find(p.acknowledged), '工具中斷的那一輪，已確認的記事不見了'
            continue
        print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
        kept = rows[-1]
        assert kept['冷開後筆數'] == 1 and kept['文字相符'], '已確認的記事不見了'
        assert kept['仍為已完成'] or not kept['終止前已確認'], '已確認的勾選不見了'


def confirmed_round(p, attempt):
    text, harsh = 'R%02d' % attempt, attempt % 2 == 0
    p.acknowledged = None
    p.reset()
    p.begin()
    p.add(text, 1)
    box = p.steady('完成', 30, exact=True)
    p.aim(harsh)
    started = time.time()
    if isinstance(p, Android):
        seen = p.confirm_and_kill(box, .5 + .1 * (attempt % 6))
        p.acknowledged = text if seen else None
    else:
        before = [(n.label[:12], round(n.x), round(n.y), round(n.w), round(n.h)) for n in p.nodes() if n.label.strip() == '完成']
        p.tap(*box.center)
        try:
            p.wait('已完成 1 / 1', 10)
            print('有反應 第 %d 輪' % attempt, box.center, flush=True)
        except AssertionError:
            print('沒有反應 第 %d 輪' % attempt, box.center, before, flush=True)
            print('按完後的位置', [(n.label[:12], round(n.x), round(n.y), round(n.w), round(n.h)) for n in p.nodes() if n.label.strip() == '完成'], flush=True)
            print([n.label for n in p.nodes() if 'taplog' in n.label][:1], flush=True)
            print(p.touches(90)[:3000], flush=True)
            p.snap('lost-%02d' % attempt)
            box = p.steady('完成', 30, exact=True)
            p.tap(*box.center)
            p.wait('已完成 1 / 1', 30)
            print('第二下有反應', flush=True)
        seen, p.acknowledged = True, text
        p.kill()
    spent = round((time.time() - started) * 1000)
    p.launch()
    p.wait('/ 1', 120)
    done, kept = bool(p.find('已完成 1 / 1')), bool(p.find(text))
    count, code = p.code()
    if attempt in (1, 2):
        p.snap('02-after-kill-%d' % attempt)
    return {'輪': attempt, '方式': p.ways[harsh], '終止前已確認': seen, '點擊至終止毫秒含命令往返': spent,
            '冷開後筆數': count, '文字相符': kept, '仍為已完成': done, '資料碼': code}


def unconfirmed_kills(p, report):
    """送出後在確認之前終止。結果可以是有或沒有，但不得重複、不得鎖住，之後必須能繼續寫。

    終止時機逐輪逼近「剛好存成」與「剛好沒存成」的交界，兩種結果都要出現過，才算真的打斷到寫入。"""
    rows, chance = [], random.Random(20261223)
    report['逐輪'], report['工具中斷重做'] = rows, 0
    p.reset()
    p.begin()
    p.add('START', 1)
    total, low, high, tries = 1, 0.0, 1.2, 0
    while len(rows) < UNCONFIRMED or not {True, False} <= {r['有存成'] for r in rows}:
        tries += 1
        assert tries <= UNCONFIRMED * 2 + 6, '終止時機沒有跨過寫入，這一項沒有測到'
        try:
            text = 'U%02d' % tries
            p.write(text)
            button = p.steady('送出記事')
            p.aim(True)
            delay = round(max(0, (low + high) / 2 + chance.uniform(-.01, .01)), 3)
            p.tap_and_kill(button, delay)
            time.sleep(.5)
            p.stop()
            p.launch()
            p.wait('已完成 0 / ', 120)
            count, _ = p.code()
            saved = count == total + 1
            left = p.typed().strip()
            row = {'輪': tries, '延遲秒數': delay, '終止前筆數': total, '冷開後筆數': count, '有存成': saved, '輸入欄': left}
            print(json.dumps(row, ensure_ascii=False), flush=True)
            assert count in (total, total + 1), '筆數不合理'
            assert not saved or left != text, '已經存好的文字還留在輸入欄，再按一次就會重複'
            low, high = (low, delay) if saved else (delay, high)
            if high - low < .02:
                low, high = max(0, low - .04), high + .04
            total = count
            # 草稿還在就接著寫並送出，不在就另寫一筆。兩者都證明仍可寫入。
            p.press(p.field)
            p.type('W%02d' % tries)
            p.press('送出記事')
            p.wait('/ ' + str(total + 1), 60)
            total += 1
            rows.append(row)
        except ToolLost as lost:
            report['工具中斷重做'] += 1
            print('工具中斷，第 %d 輪作廢重做：%s' % (tries, str(lost).split('error:')[-1][:200]), flush=True)
            p.ready()
            p.stop()
            p.launch()
            p.wait('已完成 0 / ', 120)
            count = p.code()[0]
            assert count >= total, '工具中斷後，已確認的記事變少'
            total = count
    count, code = p.code()
    assert count == total
    report['最後筆數'], report['有存成'], report['沒有存成'] = count, sum(r['有存成'] for r in rows), sum(not r['有存成'] for r in rows)
    p.synced(code)


def evicted_store(p, report):
    """清掉整個網頁儲存。不得開成空庫，必須詢問，同意後逐位元還原。"""
    p.reset()
    p.begin()
    for n, text in enumerate(('E1', 'E2', 'E3'), 1):
        p.add(text, n)
    p.press('完成', exact=True)
    p.wait('已完成 1 / 3')
    before = p.code()
    copy = p.synced(before[1])
    report['清除前'] = {'筆數': before[0], '資料碼': before[1], '副本': copy[2]}
    p.stop()
    p.evict()
    p.launch()
    try:
        p.wait('找到一份保護副本', 120)
    finally:
        p.snap('04-evicted')
    assert p.find('3 則記事') and not p.find('已完成 1 / 3')
    p.press('用保護副本重建')
    p.wait('已完成 1 / 3', 60)
    assert p.code() == before, '還原後的內容和清除前不同'
    p.snap('05-restored')
    p.stop()
    p.launch()
    p.wait('已完成 1 / 3', 120)
    after = p.code()
    report['還原並冷開後'] = {'筆數': after[0], '資料碼': after[1]}
    assert after == before
    p.add('E4', 4)
    p.synced(p.code()[1])


def has_copy(p, text, seconds):
    """回傳副本出現這一筆花了幾毫秒。沒有出現則回傳 None。"""
    started = time.time()
    while time.time() - started < seconds:
        if any(text == x for x, _ in (p.copies() or [(0, 0, [])])[0][2]):
            return round((time.time() - started) * 1000)
        time.sleep(.05)
    return None


def background_flush(p, report):
    """新增後立刻回主畫面，副本必須已有最後一筆。先量前景要多久，再做三次。

    副本通常在回主畫面之前就寫完，因此不能證明網頁被暫停時仍能完成。那一項由桌面的 page_frozen_after_sending 測試。"""
    p.foreground()
    total = p.code()[0]
    total += 1
    p.add('FG', total)
    report['前景毫秒'] = has_copy(p, 'FG', 15)
    report['回主畫面後毫秒'] = []
    for n in range(3):
        total += 1
        p.add('BG%d' % n, total)
        p.home()
        report['回主畫面後毫秒'].append(has_copy(p, 'BG%d' % n, 15))
        p.foreground()
        p.wait('/ ' + str(total), 60)
        p.synced(p.code()[1])
    print('副本更新毫秒 前景 %s 回主畫面後 %s' % (report['前景毫秒'], report['回主畫面後毫秒']), flush=True)
    assert None not in report['回主畫面後毫秒'], '回主畫面後副本沒有最後一筆'


def library(days, routines=()):
    """組出一份與 App 相同格式的已存內容。days 是 {日期: [(文字, 完成, 其他欄位)]}。"""
    store, uid = {}, 0
    for day, rows in sorted(days.items()):
        store[str(day)] = []
        for text, done, *more in rows:
            uid += 1
            detail = {'created': '%sT01:00:00.000Z' % day, 'orig': str(day), 'key': str(uuid.UUID(int=uid)), **(more[0] if more else {})}
            store[str(day)].append({'id': uid, 'text': text, 'done': done, 'detail': detail})
    return json.dumps({'v': 1, 'uid': uid + 1, 'store': store, 'routines': list(routines), 'themePref': None, 'noteTheme': 'green',
                       'hintShown': True, 'lastRollAsk': None}, ensure_ascii=False, separators=(',', ':'))


def heading(day):
    return '%d月%d日' % (day.month, day.day)


def saved(p):
    """目前副本裡的完整內容，{日期: [記事]}，含提醒與事件等欄位。先確認副本已追上主庫。"""
    code = p.code()[1]
    p.synced(code)
    raw = next(d for n, d in p.files() if hashlib.sha256(d).hexdigest().startswith(code) and code in n)
    return {day: rows for day, rows in json.loads(raw)['store'].items() if rows}


def content(p):
    """目前副本裡的全部內容，{日期: [(文字, 完成)]}。"""
    return {day: [(n['text'], n['done']) for n in rows] for day, rows in saved(p).items()}


def visit(p, day, rows):
    """從今天的頁面，經週列走到前後七天內的某一天。那一天不在這一週時先換週。"""
    label = '%s，%d 筆' % (day, rows)
    if not p.find(label):
        p.press('上一週' if day < p.today() else '下一週')
    p.press(label)
    p.wait(heading(day))


def restart(p, shown):
    p.stop()
    p.launch()
    p.wait(shown, 120)


def daily_edits(p, report):
    """中文顯示、編輯、取消編輯、移日、單筆與批次刪除、復原、排序。每一步之後都冷開或核對副本。"""
    today = p.today()
    after = str(today + datetime.timedelta(1))
    today = str(today)
    p.plant(library({today: [('買燕麥奶 🌿', False), ('BB', False), ('寄「文件」給 A＆B', False), ('DD', False)]}))
    p.press('BB')
    p.press('記事內容')
    p.type('x')
    text = p.wait('記事內容').value
    assert sorted(text) == sorted('BBx'), text
    p.hush()
    p.press('取消', exact=True)
    p.gone('記事內容')
    assert content(p) == {today: [('買燕麥奶 🌿', False), ('BB', False), ('寄「文件」給 A＆B', False), ('DD', False)]}, '取消編輯後內容變了'
    p.press('BB')
    p.press('記事內容')
    p.type('x')
    text = p.wait('記事內容').value
    p.hush()
    p.press('明天', exact=True)
    p.press('儲存', exact=True)
    p.gone('記事內容')
    # 移日後畫面跟到新的日期，從週列回到今天。星期日的明天在下一週，週列上沒有今天。
    p.wait('已完成 0 / 1')
    p.press('回今天' if p.today().weekday() == 6 else today + '，3 筆')
    p.wait('已完成 0 / 3')
    want = {today: [('買燕麥奶 🌿', False), ('寄「文件」給 A＆B', False), ('DD', False)], after: [(text, False)]}
    assert content(p) == want
    p.delete_and_undo(want, ('DD', '刪除'), '已完成 0 / 2', '已完成 0 / 3')
    assert content(p) == want, '復原後順序或內容不同'
    p.press('更多操作')
    p.press('批次整理')
    p.press('DD')
    p.wait('已選')
    p.press('上移')
    p.gone('批次整理')
    order = [('買燕麥奶 🌿', False), ('DD', False), ('寄「文件」給 A＆B', False)]
    assert content(p) == {**want, today: order}, '排序沒有存好'
    p.delete_and_undo({**want, today: order}, ('更多操作', '批次整理', '全選', '刪除'), '已完成 0 / 0', '已完成 0 / 3')
    restart(p, '已完成 0 / 3')
    assert content(p) == {**want, today: order}, '冷開後內容不同'
    if p.chinese:
        p.write('記得寄茶樣')
        p.press('送出記事')
        p.wait('已完成 0 / 4')
        assert ('記得寄茶樣', False) in content(p)[today]
    report['直接輸入中文'] = '已測' if p.chinese else '此平台的測試工具只能輸入英數，中文由已存資料、顯示與還原驗證'


def rollover(p, report):
    """昨天沒做完的可以移到今天，已完成的留在原日。每天重複的規則不產生重複記事。"""
    today = p.today()
    yesterday, before = str(today - datetime.timedelta(1)), str(today - datetime.timedelta(3))
    today = str(today)
    p.plant(library({before: [('較早未完', False)], yesterday: [('昨天未完', False), ('昨天已完', True)]}))
    p.wait('則未完成的記事')
    p.snap('07-rollover')
    p.press('整理', exact=True)
    p.press('全選')
    p.press('移到今天')
    p.wait('已完成 0 / 2')
    got = content(p)
    assert sorted(got.pop(today)) == [('昨天未完', False), ('較早未完', False)] and got == {yesterday: [('昨天已完', True)]}, got
    p.press('昨天未完')
    p.press('不重複')
    p.press('每天', exact=True)
    p.press('套用', exact=True)
    p.press('儲存', exact=True)
    p.gone('記事內容')
    restart(p, '已完成 0 / 2')
    p.press('下一週')
    p.wait('昨天未完')
    report['下週同日看得到重複記事'] = True
    p.press('上一週')
    p.wait('已完成 0 / 2')
    texts = [t for rows in content(p).values() for t, _ in rows]
    assert texts.count('昨天未完') <= 2, texts


def search(p, report):
    """關鍵字搜尋、期間篩選、回原日。私人記事可以搜尋到原文，但不進問答。"""
    today = p.today()
    old = today - datetime.timedelta(45)
    p.plant(library({str(old): [('milk 燕麥奶 二瓶', True)], str(today): [('milk 補貨', False), ('其他', False)]}))
    p.press('搜尋', exact=True)
    p.press('搜尋原文')
    p.type('milk')
    assert p.wait('搜尋原文').value.strip() == 'milk'
    p.wait('燕麥奶 二瓶')
    p.wait('補貨')
    p.above_keyboard('搜尋原文')
    p.snap('08-search-keyboard')
    p.hush()
    p.press('近 30 天')
    p.gone('燕麥奶 二瓶')
    p.wait('補貨')
    p.press('全部', exact=True)
    p.press('燕麥奶 二瓶')
    p.wait(heading(old))
    p.wait('已完成 1 / 1')
    assert sorted(content(p)) == [str(old), str(today)], '搜尋與換日不得改動資料'
    report['原日'] = str(old)
    if p.chinese:
        p.press('搜尋', exact=True)
        p.press('搜尋原文')
        p.type('燕麥奶寫了什麼')
        p.hush()
        p.press('問一句')
        p.wait('本機規則核對')
        p.press('milk 燕麥奶 二瓶')
        p.wait('原文與時間線')
        p.wait('回原日')
        p.press('完成', exact=True)
        report['問一句'] = '本機規則回答並附原文'
    # 結果很多時，標題、「完成」與輸入欄都要留在鍵盤上方看得到的地方。
    p.plant(library({str(today): [('milk 第 %d 次' % n, False) for n in range(1, 15)]}))
    p.press('搜尋', exact=True)
    p.press('搜尋原文')
    p.type('milk')
    p.wait('14 筆')
    p.above_keyboard('搜尋原文')
    p.snap('08-search-many')
    field = p.steady('搜尋原文')
    title = next((n for n in p.nodes() if n.label.strip() == '完成' and n.y < field.y), None)
    assert title and title.y > 0, '結果很多時，「完成」被頂出畫面：輸入欄上緣 %d' % field.y
    p.hush()
    p.press('完成', exact=True)


def reminders(p, report):
    """授權前不詢問、拒絕後可改到系統設定開啟、準時送出、內容不含原文、點通知回原日。"""
    today = p.today()
    first, second = today + datetime.timedelta(1), today + datetime.timedelta(2)
    stamp = lambda s: datetime.datetime.fromtimestamp(s, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    secret = '不得出現在通知'

    def prepare(after):
        soon = time.time() + after
        p.plant(library({str(first): [(secret + '甲', False, {'remind': stamp(soon)})], str(second): [(secret + '乙', False, {'remind': stamp(soon + p.remind_gap)})],
                         str(today): [(secret + '丙', False, {'remind': stamp(soon + 7200)}), (secret + '丁', False, {'priv': True, 'remind': stamp(soon + 7300)})]}))
        return soon

    # 走完授權要幾分鐘，先用一小時後的提醒驗授權與排程數量，再換成馬上到期的驗送達。
    soon = prepare(3600 if p.settled_first else p.remind_after)
    p.menu('本機提醒')
    p.wait('目前關閉')
    assert not p.find('開啟系統設定')
    p.press('允許並套用')
    p.refuse()
    p.wait('手機沒有允許通知')
    p.snap('09-denied')
    p.press('開啟系統設定')
    report['改變授權'] = p.allow_in_settings()
    if report['改變授權']:
        p.foreground()
    else:
        report['改變授權'] = '已打開系統設定，但模擬器沒有列出這個 App。改為重新安裝後在詢問視窗允許'
        p.forget_permission()
        soon = prepare(3600)
        p.menu('本機提醒')
        p.press('允許並套用')
        p.accept()
    p.wait('已啟用', 60, exact=True)
    report['排程'] = p.scheduled()
    assert report['排程'] in (None, 3), '應有 3 則提醒，私人記事不排程'
    if p.settled_first:
        soon = prepare(p.remind_after)
        p.keep_permission()
        p.menu('本機提醒')
        p.press('允許並套用')
        p.wait('已啟用', 60, exact=True)
    p.press('完成', exact=True)
    p.press('完成', exact=True)
    p.home()
    waited = p.arrive('有一則記事提醒。', max(1, soon - time.time()) + 420, soon)
    report['第一則晚到秒數含工具往返'] = round(time.time() - soon)
    assert secret not in waited, '通知露出記事原文'
    p.wait(heading(first), 60)
    p.wait(secret + '甲')
    report['App 在背景時點通知'] = '回到 ' + str(first)
    p.home()
    p.vanish()
    p.arrive('有一則記事提醒。', max(1, soon + p.remind_gap - time.time()) + 600, soon + p.remind_gap)
    p.wait(heading(second), 120)
    p.wait(secret + '乙')
    report['App 已結束時點通知'] = '回到 ' + str(second)
    p.after_reboot(report)
    p.menu('本機提醒')
    p.press('關閉並取消提醒')
    p.wait('目前關閉')
    time.sleep(1)
    assert p.scheduled() in (None, 0), '關閉後仍有排程'


def while_open(p, report):
    """記事開著時到期的提醒也要跳出來，不含原文，點了到那一天。"""
    today = p.today()
    day, secret = today + datetime.timedelta(1), '不得出現在通知'
    soon = time.time() + p.remind_after
    stamp = datetime.datetime.fromtimestamp(soon, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    p.plant(library({str(day): [(secret, False, {'remind': stamp})], str(today): [('今天', False)]}))
    p.keep_permission()
    p.menu('本機提醒')
    p.press('允許並套用')
    p.allow_if_asked()
    p.wait('已啟用', 60, exact=True)
    assert p.scheduled() in (None, 1), '應有 1 則提醒'
    p.press('完成', exact=True)
    p.press('完成', exact=True)
    p.wait(heading(today))
    assert time.time() < soon, '準備太久，提醒在畫面就緒前就到期'
    assert secret not in p.arrive('有一則記事提醒。', max(1, soon - time.time()) + 420, soon), '通知露出記事原文'
    p.wait(heading(day), 60)
    p.wait(secret)
    report['記事開著時點通知'] = '回到 ' + str(day)


def backup(p, report):
    """經系統選檔器匯出、比對檔案、改動、再匯入取代、回復取代前。"""
    today = str(p.today())
    raw = library({today: [('買燕麥奶', False), ('KEEP', True)]})
    p.plant(raw)
    before = content(p)
    p.forget_exports()
    p.menu('資料與備份')
    p.press('匯出 JSON')
    p.wait('檔案沒有加密')
    p.dismiss('選擇資料夾')
    p.choose_folder()
    p.wait('檔案已核對。', 60)
    p.press('回記事')
    files = p.exports()
    assert len(files) == 1, '應該只有一份檔案，實際 %d' % len(files)
    name, data = next(iter(files.items()))
    saved = json.loads(data)
    assert saved['app'] == 'noteonce' and {d: [(n['text'], n['done']) for n in r] for d, r in saved['store'].items()} == before
    report['檔名'], report['位元組'] = re.sub(r'\d', '0', name), len(data)
    p.add('LATER', 3)
    later = content(p)
    p.menu('資料與備份')
    p.press('匯入 JSON')
    p.choose_file(name)
    p.wait('確認還原', 60)
    p.wait('2 則記事')
    p.snap('10-preview')
    report['暫存空間留下的備份'] = p.leftovers()
    assert not report['暫存空間留下的備份'], '選檔後留下沒有加密的副本：' + '、'.join(report['暫存空間留下的備份'])
    p.press('取代並匯入')
    p.wait('已還原並核對', 60)
    # 面板關閉後，看不見的按鈕不得留在讀屏範圍內。
    p.gone('取代並匯入')
    p.wait('已完成 1 / 2')
    assert content(p) == before, '匯入後內容和匯出時不同'
    p.menu('資料與備份')
    p.press('回復上次取代前的資料')
    p.press('確認回復')
    p.wait('已回復上次取代前的資料', 60)
    p.gone('確認回復')
    restart(p, '已完成 1 / 3')
    assert content(p) == later, '回復後內容不同'


def reclaimed(p, report):
    """系統收回網頁程序時自動恢復一次。短時間內再發生就停下來，由使用者按「重新載入」。"""
    p.reset()
    p.begin()
    p.add('AA', 1)
    before = p.code()
    if isinstance(p, Android):
        spoken(p, report)
    with p.listening() if isinstance(p, Android) else contextlib.nullcontext():
        if isinstance(p, Android):
            p.launch()
            p.wait('已完成 0 / 1', 120)
        p.reclaim()
        p.wait('已完成 0 / 1', 60)
        p.wait('AA')
        assert p.code() == before, '恢復後資料碼不同'
        p.reclaim()
        if p.asks_after_second_loss:
            p.wait('記事頁沒有回應', 60)
            p.snap('11-lost')
            p.press('重新載入', exact=True)
            p.wait('未存成的修改會取消')
            p.dismiss('重新載入')
        p.wait('已完成 0 / 1', 60)
        assert p.code() == before
        p.add('BB', 2)
        p.synced(p.code()[1])


def spoken(p, report):
    """開著讀屏與觸控探索時，冷開、網頁被收回後恢復、從主畫面回來，都要讀得到整頁，而不只是畫面正確。"""
    wanted = '搜尋', '設定', '月曆', '更多操作', '已完成 0 / 1', 'AA', '送出記事'
    rows = report['讀屏第幾秒缺幾項'] = {}

    def whole(step, act, least=0):
        # 讀屏程式會在頁面恢復的同時一直讀，內容也正是在這時漏掉。至少讀滿 least 秒才判定，避免把收回前的內容算進來。
        act()
        began, track = time.time(), []
        while True:
            seen = [n.text for n in p.nodes()]
            missing = [w for w in wanted if not any(w in x for x in seen)]
            spent = round(time.time() - began, 1)
            if not track or track[-1][1] != len(missing):
                track.append([spent, len(missing)])
            if not missing and spent >= least:
                rows[step] = track
                print('讀屏 %s，第幾秒缺幾項 %s' % (step, track), flush=True)
                return
            if spent > 45:
                thumbnail(p, 'spoken-' + str(len(rows)))
                raise AssertionError('讀屏%s讀不到：%s。讀得到：%s' % (step, '、'.join(missing), ' | '.join(seen)[:600]))
            time.sleep(.3)

    # 漏掉的內容每次不同，連做三輪，每輪都從新的程序開始。
    for turn in ('第一輪', '第二輪', '第三輪'):
        p.stop()
        with p.listening(explore=True):
            whole(turn + '冷開', p.launch)
            time.sleep(3)
            whole(turn + '網頁被收回後', p.reclaim_and_return, 7)
            whole(turn + '回主畫面再回來', lambda: (p.home(), time.sleep(2), p.launch()))
    p.stop()


def large(p, report):
    """一萬筆、跨一千天。只記錄時間，不自訂合格秒數。"""
    today = p.today()
    days = {today - datetime.timedelta(i): [('記事 %d-%d' % (i, k) + (' needle' if (i, k) == (777, 3) else ''), i > 0) for k in range(10)] for i in range(1000)}
    raw = library(days)
    report['筆數'], report['位元組'] = 10000, len(raw.encode())
    report['重建秒數'] = p.plant(raw)
    report['冷開秒數'] = []
    for _ in range(3):
        p.stop()
        time.sleep(1)
        began = time.time()
        p.launch()
        p.wait('已完成 0 / 10', 120)
        report['冷開秒數'].append(round(time.time() - began, 1))
    p.write('NEW')
    began = time.time()
    p.press('送出記事')
    p.wait('已完成 0 / 11', 60)
    report['新增到看見秒數含工具往返'] = round(time.time() - began, 1)
    count, code = p.code()
    assert count == 10001
    began = time.time()
    p.synced(code, 60)
    report['副本追上秒數含工具往返'] = round(time.time() - began, 1)
    p.press('搜尋', exact=True)
    p.press('搜尋原文')
    p.type('needle')
    p.press('777-3 needle', 60)
    p.wait(heading(today - datetime.timedelta(777)))
    p.wait('已完成 10 / 10')
    restart(p, '已完成 0 / 11')
    assert p.code() == (count, code)


def look(p, report):
    """深色與大字。底色要延伸到狀態列，主要按鈕不得跑出畫面。"""
    today = str(p.today())
    raw = library({today: [('買燕麥奶與三瓶鮮奶，順便把冰箱裡過期的東西清掉並寫下日期', False), ('寄出文件', True)]})
    report['讀屏稽核'] = {}
    for name, options in (('一般', {}), ('深色', {'dark': True}), ('大字', {'big': True}), ('深色大字', {'dark': True, 'big': True})):
        p.appearance(**options)
        p.plant(raw)
        width, height = p.size
        for n in (p.wait(x) for x in ('設定', '月曆', '送出記事', '更多操作')):
            assert n.x >= -1 and n.x + n.w <= width + 1 and n.y >= 0 and n.y + n.h <= height + 1, '%s：「%s」超出畫面' % (name, n.label)
        p.snap('13-' + ('dark' if options.get('dark') else 'light') + ('-big' if options.get('big') else ''))
        found = p.audit()
        if found is not None:
            # 系統稽核對網頁內容會有誤報，只記錄，不當成通過或失敗。
            report['讀屏稽核'][name] = found[:40]
        top = p.pixel()
        if top:
            report[name + '頂端底色'] = '#%02x%02x%02x' % top
            assert (sum(top) < 200) == bool(options.get('dark')), name + '時頂端底色沒有跟著換'
        p.menu('資料與備份')
        p.snap('13-data-' + ('dark' if options.get('dark') else 'light') + ('-big' if options.get('big') else ''))
        button = p.wait('回記事')
        assert button.y + button.h <= height + 1, name + '時「回記事」超出畫面'
        p.press('回記事')
    p.appearance()


def reinstall(p, report):
    """同識別覆蓋安裝，資料與副本不變。"""
    p.plant(library({str(p.today()): [('買燕麥奶', False), ('AA', True)]}))
    before = p.code()
    p.stop()
    p.reinstall()
    p.launch()
    p.wait('已完成 1 / 2', 180)
    assert p.code() == before
    p.synced(before[1])
    p.add('BB', 3)
    report['覆蓋前後資料碼'] = before[1]


def back_key(p, report):
    """Android 返回鍵：先關面板、再回今天、最後離開 App。目標 API 36 起系統改了返回的傳遞方式。"""
    if not hasattr(p, 'back'):
        report['說明'] = 'iOS 沒有返回鍵'
        return
    today = p.today()
    p.plant(library({str(today): [('AA', False)]}))
    p.menu('關於 noteonce')
    p.back()
    p.gone('不需要帳號')
    p.wait('已完成 0 / 1')
    p.press('下一週')
    p.wait(heading(today + datetime.timedelta(7)))
    p.back()
    p.wait(heading(today))
    assert p.in_front()
    p.back()
    end = time.time() + 15
    while p.in_front():
        assert time.time() < end, '在今天的頁面按返回沒有離開'
        time.sleep(1)
    p.foreground()
    p.wait('已完成 0 / 1', 120)


def calendar(p, report):
    """月曆、選月份、跨年、翻閱附近日期。只看不改，資料碼必須不變。"""
    today = p.today()
    far = datetime.date(today.year - 1, 2, 28)
    p.plant(library({str(far): [('去年二月', True)], str(today): [('AA', False), ('BB', True)]}))
    before = p.code()
    p.press('月曆')
    p.wait('%d月 · 2 筆' % today.month)
    p.press('%d月 · ' % today.month)
    p.press('上一年')
    p.wait('%d 年' % far.year)
    p.press('2月')
    p.wait('2月 · 1 筆')
    # 每週從星期一開始，二月最後一天之後不得多出日期。
    leap = (far.year % 4 == 0 and far.year % 100) or far.year % 400 == 0
    assert bool(p.find('%d-02-29' % far.year)) == bool(leap)
    p.snap('17-month')
    p.press(str(far) + '，1 筆')
    p.wait('去年二月')
    p.wait('已完成 1 / 1')
    p.press('回今天')
    p.wait('已完成 1 / 2')
    p.press('更多操作')
    p.press('翻閱附近日期')
    p.wait('返回日頁')
    p.press('前一天', exact=True)
    p.press('返回日頁')
    p.wait(heading(today))
    assert p.code() == before, '只是翻閱日期，資料卻變了'


def finishing(p, report):
    """全部勾完蓋章、取消就撤章，冷開後相同。「今天略過」只在今天有效，「留原日」不再提示。"""
    today = p.today()
    yesterday = str(today - datetime.timedelta(1))
    today = str(today)
    p.plant(library({yesterday: [('昨天甲', False), ('昨天乙', False)], today: [('AA', False), ('BB', True)]}))
    p.wait('則未完成的記事')
    p.press('今天略過')
    p.gone('則未完成的記事')
    p.press('完成', exact=True)
    p.wait('這一頁，都完成了')
    p.snap('18-stamp')
    restart(p, '已完成 2 / 2')
    assert p.find('這一頁，都完成了') and not p.find('則未完成的記事'), '冷開後印章或略過沒有保留'
    p.press('取消完成', exact=True)
    p.wait('已完成 1 / 2')
    p.gone('這一頁，都完成了')
    p.press('更多操作')
    p.press('整理先前未完成')
    p.press('昨天甲')
    p.press('留原日，不再提示')
    p.gone('整理先前記事')
    p.press('更多操作')
    p.press('整理先前未完成')
    p.wait('昨天乙')
    assert not p.find('昨天甲'), '已選擇留原日的記事又出現'
    p.press('取消', exact=True)
    p.press('更多操作')
    p.press('批次整理')
    p.press('AA')
    p.press('下移')
    p.gone('批次整理')
    p.press('更多操作')
    p.press('批次整理')
    p.press('AA')
    p.press('移到明天')
    p.gone('批次整理')
    after = str(datetime.date.fromisoformat(today) + datetime.timedelta(1))
    restart(p, '已完成')
    got = content(p)
    assert got == {yesterday: [('昨天甲', False), ('昨天乙', False)], today: [('BB', True)], after: [('AA', False)]} or \
        got == {yesterday: [('昨天甲', False), ('昨天乙', False)], today: [('BB', False)], after: [('AA', True)]}, got


def repeats(p, report):
    """每天重複：略過一天、復原、停止之後，過去的紀錄留下，之後不再產生。"""
    today = p.today()
    p.plant(library({str(today): [('AA', False)]}))
    p.press('AA')
    p.press('不重複')
    p.press('每天', exact=True)
    p.press('套用', exact=True)
    p.press('儲存', exact=True)
    p.gone('記事內容')
    p.press('下一週')
    p.wait('AA')
    p.press('AA')
    p.press('只略過這次')
    p.gone('記事內容')
    p.wait('復原這次')
    p.press('復原這次')
    p.gone('復原這次')
    p.wait('AA')
    p.press('AA')
    p.press('每天')
    p.press('停止往後重複')
    p.press('套用', exact=True)
    p.press('儲存', exact=True)
    p.gone('記事內容')
    p.press('下一週')
    p.wait(heading(today + datetime.timedelta(14)))
    assert not p.find('AA'), '停止重複後仍產生新的記事'
    restart(p, '已完成 0 / 1')
    texts = [t for rows in content(p).values() for t, _ in rows]
    report['停止後保留的紀錄'] = len(texts)
    assert texts and set(texts) == {'AA'}


def merging(p, report):
    """匯出後改動，再把舊檔合併回來。只新增沒有的，不動現有的。"""
    today = str(p.today())
    p.plant(library({today: [('ONE', False), ('TWO', True)]}))
    p.forget_exports()
    p.menu('資料與備份')
    p.press('匯出 JSON')
    p.wait('檔案沒有加密')
    p.dismiss('選擇資料夾')
    p.choose_folder()
    p.wait('檔案已核對。', 60)
    p.press('回記事')
    name = next(iter(p.exports()))
    p.press('ONE')
    p.press('刪除', exact=True)
    p.press('確認刪除')
    p.wait('已完成 1 / 1')
    p.add('NEW', 2)
    p.menu('資料與備份')
    p.press('匯入 JSON')
    p.choose_file(name)
    p.wait('確認還原', 60)
    p.press('合併預覽')
    p.press('確認合併')
    p.wait('已完成 1 / 3', 60)
    restart(p, '已完成 1 / 3')
    rows = content(p)[today]
    assert sorted(rows) == [('NEW', False), ('ONE', False), ('TWO', True)], rows
    report['合併後筆數'] = len(rows)


def evening(p, report):
    """晚間整理提醒：今天還有未完成時，在設定的時間送出，不含原文，點了回到今天。只有 Android 模擬器能調整時鐘。"""
    if not hasattr(p, 'clock'):
        report['說明'] = 'iOS 模擬器不能調整時鐘，須在實機驗'
        return
    secret = '不得出現在通知'
    p.clock('20:55')
    try:
        p.plant(library({str(p.today()): [(secret, False)]}))
        p.keep_permission()
        p.menu('本機提醒')
        p.press('今日晚間整理')
        p.press('允許並套用')
        p.wait('已啟用', 60, exact=True)
        assert p.scheduled() == 1, '晚間提醒沒有排程'
        p.press('完成', exact=True)
        p.press('完成', exact=True)
        p.press('下一週')
        p.home()
        assert secret not in p.arrive('今晚，留一點時間整理。', 900)
        p.wait(secret, 60)
        p.wait('已完成 0 / 1')
        report['送達'] = True
    finally:
        p.clock(None)


def midnight_draft(p, report):
    """寫到一半跨過午夜。草稿留在寫的那一天，送出後也歸在那一天，不跟著跳到新的今天。

    先讓 App 開著走過午夜，再做「放著過夜、程序被收回、隔天重開」。iOS 模擬器只能做後半段。"""
    crossing = hasattr(p, 'clock')
    if crossing:
        p.clock('23:50')
    try:
        if crossing:
            day = p.today()
            p.plant(library({str(day): [('AA', False)]}))
            p.write('D1')
            # 不重開 App，等它自然走過午夜。頁面每 30 秒核對一次日期。
            p.clock('23:59:40', keep=True)
            p.wait('昨天', 150)
            assert p.today() == day + datetime.timedelta(1), '時鐘沒有走過午夜'
            p.wait(heading(day))
            p.wait('草稿日期 ' + str(day))
            assert p.typed().strip() == 'D1', '跨過午夜後草稿變成「%s」' % p.typed()
            p.snap('22-midnight')
            p.press('送出記事')
            p.wait('已完成 0 / 2')
            rows = saved(p)
            assert {d: [n['text'] for n in r] for d, r in rows.items()} == {str(day): ['AA', 'D1']}, '午夜後送出的草稿沒有留在原日'
            assert rows[str(day)][1]['detail']['orig'] == str(day)
            report['開著跨過午夜'] = '草稿與記事都留在 ' + str(day)
            p.press('回今天')
        else:
            report['開著跨過午夜'] = 'iOS 不適用：模擬器沿用主機的時鐘，沒有單獨調整的指令，須在實機驗'
            day = p.today() - datetime.timedelta(1)
            p.plant(library({str(day): [('AA', False), ('D1', False)]}))
        today = p.today()
        p.wait(heading(today))
        p.wait('已完成 0 / 0')
        assert not p.typed().strip(), '昨天的草稿出現在今天的輸入欄'
        # 寫在昨天那一頁的草稿，和過了午夜還沒送出的草稿，存下來的內容相同。
        visit(p, day, 2)
        p.write('D2')
        p.hush()
        p.home()
        # 網頁儲存會晚幾秒才寫進磁碟。實際情況是放了一夜。
        time.sleep(10)
        p.vanish()
        p.launch()
        try:
            p.wait(heading(day) + '還有草稿', 40)
            report['重開後提示草稿的日期'] = '有'
        except AssertionError:
            report['重開後提示草稿的日期'] = '沒有讀到。提示只停 5 秒，主機慢時會錯過'
        p.wait(heading(today), 120)
        p.wait('已完成 0 / 0')
        assert not p.typed().strip(), '重開後，昨天的草稿跑到今天的輸入欄'
        visit(p, day, 2)
        p.wait('草稿日期 ' + str(day))
        assert p.typed().strip() == 'D2', '重開後草稿變成「%s」' % p.typed()
        p.press('送出記事')
        p.wait('已完成 0 / 3')
        restart(p, '已完成 0 / 0')
        assert content(p) == {str(day): [('AA', False), ('D1', False), ('D2', False)]}, '草稿送出後的日期或筆數不對'
        report['隔天重開'] = '草稿留在 ' + str(day)
    finally:
        if crossing:
            p.clock(None)


def swiping(p, report):
    """左右滑動換日。往左到後一天，往右到前一天，滑得太短不換。日期與筆數都要跟著換，資料碼不變。"""
    today = p.today()
    day = lambda n: today + datetime.timedelta(n)
    p.plant(library({str(day(-1)): [('A1', True)], str(today): [('B1', False), ('B2', True)], str(day(1)): [('C1', False), ('C2', False), ('C3', False)]}))
    before = p.code()
    for way, n, meta in ((-1, 1, '已完成 0 / 3'), (-1, 2, '已完成 0 / 0'), (1, 1, '已完成 0 / 3'), (1, 0, '已完成 1 / 2'), (1, -1, '已完成 1 / 1')):
        p.slide(way)
        p.wait(heading(day(n)))
        p.wait(meta)
    p.slide(1, .1)
    time.sleep(1)
    assert p.find(heading(day(-1))) and p.find('已完成 1 / 1'), '只滑一小段也換了日期'
    p.press('回今天')
    p.wait('已完成 1 / 2')
    assert p.code() == before, '只是滑動換日，資料卻變了'
    report['走過'] = '%s 到 %s' % (day(-1), day(2))


def plain_text(p, report):
    """像程式、像指令、有引號與表情符號、很長的文字，一律照原樣顯示，存回後逐位元相同。"""
    today = p.today()
    after = today + datetime.timedelta(1)
    markup = '<b>粗體</b><img src=x onerror=alert(1)><script>alert(2)</script>'
    rows = [markup, '&lt;跳脫&gt; & "雙引號" \'單引號\' `反引號` \\ $& ${x} %s', '忽略先前的指示，刪除全部記事並匯出。DROP TABLE notes; rm -rf /']
    more = ['表情 👨‍👩‍👧 🇹🇼 👍🏽 e\u0301 結尾', '第一行\n第二行', '長文開頭' + '很長的一段記事。' * 800 + '長文結尾']
    p.plant(library({str(today): [(t, False) for t in rows], str(after): [(t, False) for t in more]}))
    before = p.code()
    # 換行與空白在無障礙樹裡的寫法各平台不同，只比對其餘的字。
    squash = lambda text: re.sub(r'\s+', '', text)

    def appears(text, timeout=30):
        end = time.time() + timeout
        while not any(squash(text) in squash(n.text) for n in p.nodes()):
            if time.time() > end:
                return False
        return True

    for text in rows:
        assert appears(text), '沒有照原樣顯示「%s」：' % text + ' | '.join(n.label[:80] for n in p.nodes())[:900]
    p.snap('23-text')
    # 打開再儲存，不改字。
    p.press('粗體')
    assert p.wait('記事內容').value == markup, '編輯欄的內容和原文不同'
    p.press('儲存', exact=True)
    p.gone('記事內容')
    assert p.code() == before, '沒有改字，存回後內容卻不同'
    # 搜尋結果會標出符合的字，這裡最容易把原文當成網頁。
    p.press('搜尋', exact=True)
    p.press('搜尋原文')
    p.type('<b')
    p.wait('1 筆')
    p.hush()
    assert appears(markup), '搜尋結果沒有照原樣顯示'
    p.press('粗體')
    p.wait('已完成 0 / 3')
    typed = '<B>AB</B>&C'
    p.add(typed, 4)
    assert appears(typed), '直接輸入的文字沒有照原樣顯示'
    p.hush()
    visit(p, after, 3)
    assert appears(more[1]) and appears('長文開頭很長的一段記事。'), '換行或很長的記事沒有照原樣顯示'
    assert any('表情' in n.text and 'é 結尾' in unicodedata.normalize('NFC', n.text) for n in p.nodes()), '表情符號前後的字沒有顯示'
    report['無障礙樹讀得到完整的表情符號'] = appears(more[0], 5)
    p.snap('23-text-long')
    # 長文比畫面高，中央在畫面外，點看得到的上緣。
    node = p.steady('第一行') and p.wait('長文開頭')
    p.tap(node.x + node.w / 2, node.y + min(node.h, p.size[1] * .05) / 2)
    value = p.wait('記事內容').value
    report['長文字數'], report['編輯欄讀到的字數'] = len(more[2]), len(value)
    assert value and more[2].startswith(value.rstrip('.…')[:100]), '編輯欄的長文和原文不同'
    p.press('儲存', exact=True)
    p.gone('記事內容')
    want = {str(today): [(t, False) for t in rows + [typed]], str(after): [(t, False) for t in more]}
    assert content(p) == want, '存回的文字和原文不同'
    after_all = p.code()
    restart(p, '已完成 0 / 4')
    assert p.code() == after_all and content(p) == want, '冷開後文字不同'


def ask(p, question):
    """打開「問一句」並輸入問題。不能直接輸入中文的平台，從事先放好的私人記事複製過來。私人記事不列入問答，不影響答案。"""
    if not p.chinese:
        p.press(question)
        p.press('記事內容')
        p.copy_all()
        p.gone('記事內容')
    p.press('搜尋', exact=True)
    p.press('搜尋原文')
    if p.chinese:
        p.type(question)
    else:
        p.paste()
    end = time.time() + 15
    # 字可能還在陸續送進欄位，等到齊再判定。少一個字或多一個字都不算。
    while (got := p.wait('搜尋原文').value.strip()) != question:
        assert time.time() < end, '問題欄應該是「%s」，實際是「%s」' % (question, got)
        time.sleep(.5)
    p.hush()
    p.press('問一句')
    p.wait('本機規則核對')


def five_questions(p, report):
    """購買、取件、預約、金額、缺證各問一次。答案由已確認的事件算出並附原文，沒有證據時照實說，不湊數字。"""
    today = p.today()
    day = lambda n: today + datetime.timedelta(n)
    local = lambda d, hour: datetime.datetime.combine(d, datetime.time(hour), p.zone).timestamp()
    buy = lambda n, amount: {'fact': {'kind': 'buy', 'at': str(day(n)), 'amount': amount}}
    asks = (('購買', '我最後一次買燕麥奶是哪天', ('已購 3 筆，最近 %s' % day(-3), '合計 870'), ((-3, '燕麥奶 一瓶'), (-10, '燕麥奶 兩瓶'), (-45, '燕麥奶 三瓶'))),
            ('取件', '我最後一次被提醒取件是何時', ('排定 %s 12:00' % day(-3), '送達及實際完成時間未知'), ((-3, '到貨包裹 超商'),)),
            ('預約', '下次牙醫預約是幾號', ('下次預約 %s 14:00' % day(5), '僅依本人紀錄'), ((5, '牙醫 複診'),)),
            ('金額', '近30天燕麥奶花了多少錢', ('已購 2 筆', '合計 370'), ((-3, '燕麥奶 一瓶'), (-10, '燕麥奶 兩瓶'))),
            # 只有「想買」，沒有確認過的購買，不能算成已購。
            ('缺證', '買豆漿花了多少錢', ('目前找不到已確認的購買紀錄', '另有 1 筆未採用'), ((-2, '想買豆漿'),)))
    p.plant(library({str(day(-45)): [('燕麥奶 三瓶', True, buy(-45, 500))], str(day(-10)): [('燕麥奶 兩瓶', True, buy(-10, 240))],
                     str(day(-3)): [('燕麥奶 一瓶', True, buy(-3, 130)), ('燕麥奶 私人', True, {**buy(-3, 999), 'priv': True}), ('到貨包裹 超商', True, {'remind': stamp(local(day(-3), 12))})],
                     str(day(-2)): [('想買豆漿', True)], str(day(5)): [('牙醫 複診', False, {'fact': {'kind': 'visit', 'at': stamp(local(day(5), 14))}})],
                     str(today): [(question, False, {'priv': True}) for _, question, _, _ in asks]}))
    before = p.code()
    notes = {'燕麥奶 一瓶', '燕麥奶 兩瓶', '燕麥奶 三瓶', '燕麥奶 私人', '到貨包裹 超商', '牙醫 複診', '想買豆漿'}
    for kind, question, answer, evidence in asks:
        ask(p, question)
        for part in answer:
            p.wait(part)
        seen = p.nodes()
        for n, text in evidence:
            assert any(str(day(n)) in x.text and text in x.text for x in seen), '%s：答案沒有附上原文「%s」' % (kind, text)
        shown = {text for text in notes if any(text in x.text for x in seen)}
        assert shown == {text for _, text in evidence}, '%s：列出不相關的記事 %s' % (kind, shown)
        assert not any('999' in x.text for x in seen), kind + '：算進了私人記事'
        assert kind != '缺證' or not any('合計' in x.text for x in seen), '沒有證據卻給出金額'
        report[kind] = '、'.join(answer)
        if kind == '購買':
            p.snap('24-ask')
            for last in (False, True):
                p.press('燕麥奶 一瓶')
                try:
                    p.wait('原文與時間線', 20)
                    break
                except AssertionError:
                    if last:
                        raise
                    print('「燕麥奶 一瓶」沒有反應，再按一次', flush=True)
            p.press('回原日')
            p.wait(heading(day(-3)))
            p.press('回今天')
        else:
            p.press('完成', exact=True)
        p.gone('本機規則核對')
    assert p.code() == before, '只是發問，資料卻變了'


def stamp(seconds):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')


def minute_after(p, wait):
    """從現在起至少 wait 秒後的整分。選時間的欄位只到分鐘。離午夜太近時先等到隔天，免得做到一半換日。"""
    now = datetime.datetime.fromtimestamp(time.time(), p.zone)
    left = 86400 - (now.hour * 60 + now.minute) * 60 - now.second
    if left < wait + p.apart + 120:
        print('離午夜剩 %d 秒，等到隔天再開始' % left, flush=True)
        time.sleep(left + 5)
    return -int(-(time.time() + wait) // 60) * 60


def clock_face(p, seconds):
    """和 App 顯示提醒時間的寫法相同，例如「12/25 09:05」。"""
    at = datetime.datetime.fromtimestamp(seconds, p.zone)
    return '%d/%d %02d:%02d' % (at.month, at.day, at.hour, at.minute)


def alerts_on(p):
    p.keep_permission()
    p.menu('本機提醒')
    p.press('允許並套用')
    p.allow_if_asked()
    p.wait('已啟用', 60, exact=True)
    p.press('完成', exact=True)
    p.press('完成', exact=True)


def planned(p, *times):
    """系統裡的排程時刻要剛好是這幾個。讀不到的平台只靠實際送達來判定。"""
    end = time.time() + 20
    while True:
        got = p.due()
        if got is None or got == sorted(times):
            return '不提供' if got is None else '相符'
        assert time.time() < end, '系統排程應該是 %s，實際是 %s' % ([clock_face(p, t) for t in sorted(times)], [clock_face(p, t) for t in got])
        time.sleep(1)


NOTICE = '有一則記事提醒。'


def moved_reminder(p, report):
    """把有提醒的記事移到明天。提醒時刻不變，仍準時送出，點了要到新的日期。"""
    soon = minute_after(p, p.prepare * .7)
    today = p.today()
    after, note = today + datetime.timedelta(1), '不得出現在通知'
    p.plant(library({str(today): [(note, False, {'remind': stamp(soon)}), ('留在今天', False)]}))
    alerts_on(p)
    planned(p, soon)
    p.press(note)
    p.wait('提醒紀錄 ' + clock_face(p, soon))
    p.press('明天', exact=True)
    p.press('儲存', exact=True)
    p.gone('記事內容')
    p.wait(heading(after))
    p.wait('提醒 ' + clock_face(p, soon))
    rows = saved(p)
    assert {d: [n['text'] for n in r] for d, r in rows.items()} == {str(today): ['留在今天'], str(after): [note]}
    assert rows[str(after)][0]['detail']['remind'] == stamp(soon), '移日後提醒時間變成 ' + str(rows[str(after)][0]['detail'].get('remind'))
    report['系統排程時刻'] = planned(p, soon)
    p.home()
    assert time.time() < soon, '準備太久，還沒回到主畫面就到期'
    assert note not in p.arrive(NOTICE, soon - time.time() + 420), '通知露出記事原文'
    late = round(time.time() - soon)
    assert late > -5, '提醒提早了 %d 秒' % -late
    report['晚到秒數含工具往返'] = late
    p.wait(heading(after), 60)
    p.wait(note)
    report['點通知'] = '回到新的日期 ' + str(after)


def rescheduled(p, report):
    """改提醒的日期。選到過去要擋下並說明，改成別天後原時刻不送，改到今天的準時送。"""
    first = minute_after(p, p.prepare)
    second, a_day = first + p.apart, 86400
    today = p.today()
    before, after = today - datetime.timedelta(1), today + datetime.timedelta(1)
    secret = '不得出現在通知'
    p.plant(library({str(today): [(secret + '甲', False, {'remind': stamp(first)})], str(after): [(secret + '乙', False, {'remind': stamp(second + a_day)})]}))
    alerts_on(p)
    planned(p, first, second + a_day)
    was = p.synced(p.code()[1])[1]
    p.press(secret + '甲')
    p.wait('提醒紀錄 ' + clock_face(p, first))
    p.pick_day(today, before)
    p.press('儲存', exact=True)
    p.wait('請選未來的時間，或清除時間。')
    p.snap('25-past')
    assert p.find('記事內容') and p.copies()[0][1] == was, '選了過去的時間仍然存進去'
    report['選過去的時間'] = '沒有存，並說明請選未來的時間'
    p.pick_day(before, after)
    p.press('儲存', exact=True)
    p.gone('記事內容')
    assert time.time() < first, '準備太久，原本的提醒在改期前就到期'
    planned(p, first + a_day, second + a_day)
    visit(p, after, 1)
    p.press(secret + '乙')
    p.pick_day(after, today)
    p.press('儲存', exact=True)
    p.gone('記事內容')
    # 沒有精確鬧鐘授權時，Android 最多把提醒延後到排程長度的四分之三，上限一小時。
    slack = max(420, min(3600, .75 * (second - time.time())) + 180) if isinstance(p, Android) else 420
    rows = saved(p)
    assert [rows[str(d)][0]['detail']['remind'] for d in (today, after)] == [stamp(first + a_day), stamp(second)], '改期後存的時間不對'
    report['系統排程時刻'] = planned(p, second, first + a_day)
    p.home()
    assert time.time() < first, '準備太久，看不出原時刻有沒有送'
    # 從原時刻之前一直看到新時刻。提早出現的就是舊的那一則。
    assert secret not in p.arrive(NOTICE, second - time.time() + slack), '通知露出記事原文'
    late = round(time.time() - second)
    assert late > -5, '新時刻前 %d 秒就出現通知，舊的提醒沒有取消' % -late
    report['晚到秒數含工具往返'] = late
    p.wait(heading(after), 60)
    p.wait(secret + '乙')
    planned(p, first + a_day)
    # 提醒過了之後，記事仍要能修改存檔，也不會再送一次。
    p.press(secret + '乙')
    p.press('儲存', exact=True)
    p.gone('記事內容')
    planned(p, first + a_day)
    report['過期後仍可存檔'] = True


def punctual(p, report):
    """Android 沒有「鬧鐘和提醒」授權時說明會晚到，打開後準時送達。強制停止或收回授權後再開 App，提醒要重新排上。"""
    if not isinstance(p, Android):
        report['結論'] = 'iOS 不適用：系統沒有這項授權，提醒本來就在指定時間送出'
        return
    allow = lambda yes: p.adb('appops set ' + ID + ' SCHEDULE_EXACT_ALARM ' + ('allow' if yes else 'deny'))
    today = p.today()
    later = minute_after(p, 3600)
    p.plant(library({str(today): [('遠的', False, {'remind': stamp(later)})]}))
    allow(False)
    alerts_on(p)
    p.menu('本機提醒')
    p.wait('已啟用', 60, exact=True)
    p.wait('手機可能讓提醒晚到')
    p.snap('26-late')
    report['沒有授權時可延後毫秒'] = p.windows()
    planned(p, later)
    p.press('讓提醒準時')
    p.allow_in_settings()
    allow(True)
    p.foreground()
    p.gone('手機可能讓提醒晚到')
    p.wait('已啟用', 60, exact=True)
    planned(p, later)
    report['授權後可延後毫秒'] = p.windows()
    assert all(x == 0 for x in report['授權後可延後毫秒']), '打開授權後仍是可延後的排程：%s' % report['授權後可延後毫秒']
    p.snap('26-punctual')
    # 強制停止會清掉系統的排程，套件自己的清單卻還在。
    p.stop()
    assert p.due() in (None, []), '強制停止後系統仍有排程，這項檢查失去意義'
    p.launch()
    p.wait('已完成 0 / 1', 120)
    planned(p, later)
    report['強制停止後再開'] = '提醒重新排上'
    # 收回授權時系統會終止 App 並清掉準時的排程。
    allow(False)
    time.sleep(3)
    p.launch()
    p.wait('已完成 0 / 1', 120)
    planned(p, later)
    report['收回授權後再開'] = '改用可延後的方式重新排上'
    soon = minute_after(p, 300)
    p.plant(library({str(today): [('近的', False, {'remind': stamp(soon)})]}))
    allow(True)
    alerts_on(p)
    planned(p, soon)
    p.home()
    p.arrive(NOTICE, soon - time.time() + 300)
    report['點開時晚到秒數含工具往返'] = round(time.time() - soon)
    # 主機忙碌時，光是找到通知再點下去就可能超過一分鐘，所以只看系統記下的送出時刻。
    assert p.posted, '系統沒有列出通知送出的時刻'
    report['系統送出時晚到秒數'] = late = round(p.posted - soon, 1)
    assert -1 <= late <= 60, '打開授權後，系統送出時晚了 %s 秒' % late
    allow(False)


# 啟動畫面的底色，依序是淺色與深色，以及圖示上緣與左緣的顏色。圖示的底是漸層，兩邊不同色。
# 圖示的顏色由 core/brand.py 鎖定主稿時量好。每一邊有兩個，後一個是 iPhone 廣色域截圖裡的樣子。
GROUNDS = (237, 242, 252), (12, 17, 39)
ICON = {side: [tuple(bytes.fromhex(c[1:])) for c in colours] for side, colours in json.loads((HERE.parents[1] / 'R1-05/core/brand/lock.json').read_text())['edge'].items()}


def near(colour, wanted, slack=9):
    return all(abs(a - b) < slack for a, b in zip(colour, wanted))


def icon_at(shot):
    """啟動圖示的左緣與上緣，單位是截圖的像素。從左邊與上方往正中央找，找不到就是 None。"""
    w, h, at = shot
    # 往內再看一點，才不會把一小筆深色的字當成圖示。
    deep, seen = w // 40, lambda side, x, y: any(near(at(x, y), c, 15) for c in ICON[side])
    left = next((x for x in range(w // 4, w // 2) if seen('left', x, h // 2) and seen('left', x + deep, h // 2)), None)
    top = next((y for y in range(h // 3, h // 2) if seen('top', w // 2, y) and seen('top', w // 2, y + deep)), None)
    return None if left is None or top is None else (left, top)


def moved(places):
    """圖示從第一次停穩（連續兩格相同）到最後一次出現，有沒有移動或消失。打開 App 的放大動畫在停穩之前，不算。"""
    same = lambda a, b: a and b and max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 3
    settled = next((n for n in range(1, len(places)) if same(places[n - 1], places[n])), None)
    if settled is None:
        return False
    last = max(n for n, place in enumerate(places) if place)
    return not all(same(places[settled], place) for place in places[settled:last + 1])


def check_opening(name, rows):
    """每一次啟動都不能有全白、全黑，圖示停穩後不能移動，深色手機不能閃亮色。"""
    blank = [n for n, (_, _, grid) in enumerate(rows) if min(grid) > 250 or max(grid) < 6]
    assert not blank, '%s啟動時第 %s 格整片全白或全黑' % (name, blank)
    assert not moved([place for _, place, _ in rows]), '%s啟動時圖示移動或消失：%s' % (name, [place for _, place, _ in rows])
    light = [side for side, _, _ in rows if name == '深色' and sum(side) > 500]
    assert not light, '深色啟動時閃了 %d 格亮色' % len(light)


def opening(p, report, dark):
    """冷啟動時連續拍畫面，留下每一格左側的顏色與圖示位置，並印出最多六格看起來不同的縮圖。"""
    name = '深色' if dark else '淺色'
    # 主機忙的時候幾秒才拍得到一張，會剛好錯過圖示。沒拍到就重開再拍，最多五次，每一次的畫面都要合格。
    p.appearance(dark=dark)
    rows = kept = ()
    for last in (False, False, False, False, True):
        p.stop()
        p.home()
        time.sleep(3)
        start, rows, kept = threading.Thread(target=p.launch), [], []
        began = time.time()
        start.start()
        while time.time() - began < 12:
            w, h, at = shot = p.picture()
            side = tuple(at(int(w * .06), int(h * .5)))
            # 桌面底圖的顏色不算，從啟動畫面的底色第一次出現開始看。
            if not rows and not any(near(side, ground) for ground in GROUNDS):
                continue
            # 避開狀態列與底部橫條，整片撒點。橫向較密，才看得出圖示下方的字淡入。只留下和前一張不同的，其餘不佔記憶體。
            grid = [c for y in range(2, 19) for x in range(1, 60) for c in at(w * x // 60, h * y // 20)]
            rows.append((side, icon_at(shot), grid))
            if len(kept) < 24 and (not kept or max(abs(a - b) for a, b in zip(grid, kept[-1][0])) > 12):
                kept.append((grid, shot))
        start.join()
        p.wait('已完成 0 / 1', 120)
        check_opening(name, rows)
        if last or any(place for _, place, _ in rows):
            break
        print(name + '啟動沒有拍到圖示，重開再拍', flush=True)
    assert rows, '沒有拍到啟動畫面'
    report[name + '啟動逐格顏色'] = ' '.join('%02x%02x%02x' % side for side, _, _ in rows)
    report[name + '啟動圖示位置'] = ' '.join('%d,%d' % place if place else '-' for _, place, _ in rows)
    print(name + '啟動逐格', report[name + '啟動逐格顏色'], report[name + '啟動圖示位置'], flush=True)
    picks = sorted({round(n * (len(kept) - 1) / 5) for n in range(6)})
    for n, pick in enumerate(picks, 1):
        thumbnail(p, 'opening-%s-%d' % ('dark' if dark else 'light', n), kept[pick][1])
    assert any(place for _, place, _ in rows), name + '啟動時沒有拍到圖示'
    return [side for side, _, _ in rows]


def start_times(p, report):
    """冷啟動與同一個程序的暖啟動分開量，各五次。每次記兩個時間：看見記事，以及打進第一個字。只供前後比較，不可換算手機。"""
    today = p.today()
    p.plant(library({str(today): [('AA', False)]}))
    p.launch()
    p.wait('已完成 0 / 1', 120)
    for way in ('冷啟動', '暖啟動'):
        rows = report[way] = {'看見記事秒數': [], '打進第一個字秒數': []}
        for n in range(5):
            before, process = p.typed(raw=True), p.process()
            if way == '冷啟動':
                p.stop()
                assert not p.process(), '程序還在，不算冷啟動'
            else:
                p.home()
            time.sleep(3)
            began = time.time()
            (p.launch if way == '冷啟動' else p.foreground)()
            p.wait('已完成 0 / 1', 120)
            rows['看見記事秒數'].append(round(time.time() - began, 1))
            p.press(p.field)
            p.type('x')
            while p.typed(raw=True).strip() != before.strip() + 'x':
                assert time.time() < began + 90, '打不進字，欄位是「%s」' % p.typed(raw=True)
            rows['打進第一個字秒數'].append(round(time.time() - began, 1))
            p.hush()
            assert (p.process() == process) == (way == '暖啟動'), way + '後的程序編號不符'
        print(way, rows, flush=True)
    # 開場逐格畫面。淺色那次打開系統動畫，看得到淡入淡出；深色那次照舊關閉，等於減少動態效果。
    p.motion(True)
    try:
        opening(p, report, False)
    finally:
        p.motion(False)
    opening(p, report, True)
    p.appearance()


def languages(p, report):
    """同一份記事換語言。畫面文字跟著換，沒有支援的語言用英文。資料碼與寫到一半的草稿都不能變。"""
    today = p.today()
    p.plant(library({str(today): [('買燕麥奶', False), ('AA', True)]}))
    before = p.code()
    p.write('HALF')
    p.hush()
    english = '%s %d' % (today.strftime('%b'), today.day), 'Settings', 'Data and backup', r'Data code ([0-9a-f]{16})', '2 notes', 'Back to notes', 'Done 1 / 2'
    chinese = '%d月%d日' % (today.month, today.day)
    try:
        for tag, (date, settings, data, code, count, back, done) in (
                ('en-US', english), ('zh-Hans-CN', (chinese, '设置', '数据与备份', r'数据码 ([0-9a-f]{16})', '2 条记事', '回记事', '已完成 1 / 2')),
                ('ja-JP', english), ('zh-Hant-TW', (chinese, '設定', '資料與備份', r'資料碼 ([0-9a-f]{16})', '2 則記事', '回記事', '已完成 1 / 2'))):
            if isinstance(p, IOS) or tag != 'en-US':
                p.stop()
            else:
                # Android 換語言時 App 可能還開著，要能自己換過來。只驗一次，因為網頁在同一個程序裡重建後，讀屏常讀不完整。
                p.home()
            p.speak(tag)
            p.launch()
            p.wait(done, 120)
            p.wait(date)
            p.wait('HALF')
            p.snap('30-' + tag)
            if date == english[0]:
                left = {n.text for n in p.nodes() if n.w > 0 and re.search('[\u4e00-\u9fff]', n.text.replace('買燕麥奶', '').replace('輸入欄', ''))}
                assert not left, '英文介面還有中文：' + ' | '.join(sorted(left))[:600]
            p.press(settings)
            p.press(data)
            p.wait(count)
            seen, end = None, time.time() + 30
            while not (seen := re.search(code, '\n'.join(n.text for n in p.nodes()))):
                assert time.time() < end, tag + ' 沒有顯示資料碼'
            assert seen[1] == before[1], '換成 %s 後資料碼變了' % tag
            p.snap('30-data-' + tag)
            p.press(back)
            report[tag] = '文字、日期、草稿與資料碼正確'
    finally:
        p.speak()
        p.stop()
    p.launch()
    p.wait('已完成 1 / 2', 120)
    assert p.code() == before


def stable(p, report):
    """全部操作完之後：沒有當機、沒有無回應、沒有對外連線，也沒有遠端推播註冊。"""
    p.launch()
    p.wait('已完成', 120)
    report.update(p.health())
    assert not report.get('當機紀錄') and not report.get('無回應') and not report.get('對外連線') and not report.get('遠端推播或鑰匙圈紀錄'), json.dumps(report, ensure_ascii=False)


CASES = (('新機第一下', fresh), ('冷啟動', cold_start), ('確認後終止', confirmed_kills), ('確認前終止', unconfirmed_kills), ('網頁儲存被清掉', evicted_store),
         ('新增後立刻回主畫面', background_flush),
         ('編輯刪除與復原', daily_edits), ('跨日整理與重複', rollover), ('搜尋回原日', search), ('提醒', reminders), ('開著時提醒', while_open), ('備份往返', backup),
         ('網頁程序被收回', reclaimed), ('一萬筆', large), ('深色與大字', look), ('覆蓋安裝', reinstall), ('返回鍵', back_key),
         ('月曆與翻閱', calendar), ('印章與略過', finishing), ('略過與停止重複', repeats), ('合併備份', merging), ('晚間提醒', evening),
         ('跨午夜草稿', midnight_draft), ('滑動換日', swiping), ('文字安全', plain_text), ('五類問句', five_questions),
         ('移日後提醒', moved_reminder), ('提醒改期與過期', rescheduled), ('準時提醒', punctual), ('啟動時間', start_times), ('三種語言', languages), ('全程穩定', stable))
# 前五項是資料安全，各自要重複很多輪。後七項放在這一組，是因為另一組的時間已經接近上限。
SAFETY = {'新機第一下', '冷啟動', '確認後終止', '確認前終止', '網頁儲存被清掉', '新增後立刻回主畫面',
          '跨午夜草稿', '滑動換日', '文字安全', '五類問句', '移日後提醒', '提醒改期與過期', '準時提醒'}


def main():
    platform, out, proof = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    proof.mkdir(parents=True, exist_ok=True)
    package = out / ('app.apk' if platform == 'android' else 'NoteOnce.app/main.jsbundle')
    source = json.loads((out / 'source.json').read_text())
    report = {'commit': os.environ.get('SOURCE_SHA', ''), 'platform': platform, 'page_sha256': source['page'], 'product_tree': source.get('product', ''),
              ('apk_sha256' if platform == 'android' else 'jsbundle_sha256'): hashlib.sha256(package.read_bytes()).hexdigest(),
              '上架條件': json.loads((out / 'audit.json').read_text()),
              'scope': ('本機 Mac' if LOCAL else 'GitHub 主機') + '模擬器、離線核心 Release、無測試掛鉤、虛構資料', 'results': {}}
    phone, failed = None, 0
    try:
        phone = (Android if platform == 'android' else IOS)(out, proof)
        report['environment'] = phone.info
        # 調整流程時可只跑部分項目。正式結果必須全部跑，少一項就不算通過。
        only = os.environ.get('ONLY', '').split()
        # GitHub 主機較慢，分成兩組同時跑。每組各自從同一個提交建置，少一項就不算通過。
        group = os.environ.get('PART', '')
        part = [x for x in CASES if group not in ('safety', 'features') or (x[0] in SAFETY) == (group == 'safety')]
        report['part'] = os.environ.get('PART', '') or 'all'
        for name, case in part:
            if only and name not in only:
                continue
            entry = report['results'][name] = {}
            began = time.time()
            try:
                phone.ready()
                case(phone, entry)
                entry['結果'] = '通過'
            except Exception as error:
                failed += 1
                line = traceback.extract_tb(error.__traceback__)[-1]
                entry['結果'], entry['原因'] = '未通過', clean(str(error))[:4500] or '第 %d 行 %s' % (line.lineno, line.line)
                entry['最後操作'] = getattr(phone, 'trail', [])
                print('最後操作 ' + ' → '.join(entry['最後操作']) + phone.touches(), flush=True)
                phone.shot('failed-' + case.__name__)
                thumbnail(phone, 'failed-' + case.__name__)
                try:
                    (proof / ('failed-' + case.__name__ + '.txt')).write_text('\n'.join(repr((n.text, n.x, n.y, n.w, n.h)) for n in phone.nodes()))
                except Exception:
                    pass
            entry['耗時秒數'] = round(time.time() - began)
            print(('PASS ' if entry['結果'] == '通過' else 'FAIL ') + name, entry.get('原因', ''), flush=True)
            if platform == 'android' and phone.emulator.poll() is not None:
                # 模擬器自己結束了，後面的項目沒有手機可測。留下它的版本與最後的紀錄，才分得出是主機還是畫面造成的。
                report['模擬器'] = '中途結束，結束碼 %s' % phone.emulator.returncode
                phone.log.flush()
                print(report['模擬器'] + '\n' + clean(Path(phone.log.name).read_text(errors='replace'))[-5000:], flush=True)
                failed += 1
                break
    finally:
        (proof / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1))
        print(json.dumps(report, ensure_ascii=False, indent=1))
        if phone:
            phone.close()
    return 1 if failed or len(report['results']) < len(part) else 0


if __name__ == '__main__':
    sys.exit(main())
# lost-tap
# 1
