"""在模擬器上操作未修改的離線核心 Release 包，核對強制關閉與儲存被清掉後的結果。

畫面操作與判讀都走系統無障礙樹，App 內沒有任何測試掛鉤。資料全部虛構。
結果只代表 GitHub 主機上的模擬器，不是使用者的 Mac，也不是實機。
用法：python3 ci/native/run.py ios|android <build.sh 的輸出目錄> <證據目錄>
"""
import atexit
import hashlib
import json
import os
import plistlib
import random
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ID = 'invalid.noteonce.lab.r110'
HERE = Path(__file__).resolve().parent
LOCAL = os.environ.get('NOTEONCE_LOCAL') == '1'
ROUNDS = int(os.environ.get('KILL_ROUNDS', '20'))
UNCONFIRMED = int(os.environ.get('UNCONFIRMED_ROUNDS', '10'))


def sh(*args, timeout=120, check=True, text=True):
    done = subprocess.run([str(a) for a in args], capture_output=True, timeout=timeout, text=text)
    if check and done.returncode:
        raise RuntimeError(' '.join(map(str, args))[:200] + ' → ' + str(done.stderr)[-600:])
    return done.stdout


def clean(text):
    # 證據不留裝置識別碼與個人資料夾路徑。
    return re.sub(r'[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}', '<id>', text).replace(str(Path.home()), '~')


def sim_children(listing, sim, name):
    """只挑出屬於這一台模擬器的程序。每台模擬器各有一個 launchd_sim，其餘程序都是它的子程序。"""
    rows = [m.groups() for m in re.finditer(r'^\s*(\d+)\s+(\d+)\s+(.*)$', listing, re.M)]
    roots = {pid for pid, _, command in rows if 'launchd_sim' in command and '/Devices/' + sim + '/' in command}
    return [int(pid) for pid, parent, command in rows if parent in roots and name in command]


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
    def ready(self):
        pass

    def find(self, wanted, exact=False):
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
        while True:
            node = self.wait(wanted, max(1, end - time.time()), exact)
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
        end = time.time() + 15
        # 前後空白不計：Android 鍵盤回到前景後會自動補空格，App 送出時會去掉。存進去的文字另外要求完全相同。
        while self.typed().strip() != text:
            # 只要多一個字就不算。建議字或殘留草稿混進來時，後面的判定都會失準。
            assert time.time() < end, '輸入欄應該是「%s」，實際是「%s」' % (text, self.typed())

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
        """App 自己的「核對」畫面：已存筆數與資料碼。資料碼是主庫 SHA-256 的前 16 碼。"""
        for last in (False, False, True):
            self.press('核對', exact=True)
            try:
                shown = self.wait('資料碼', 12).text
                break
            except AssertionError:
                # 主機忙碌時偶有點擊沒有送達。狀態列沒有變成錯誤才再按一次。
                if last or self.find('無法核對'):
                    raise
                print('「核對」沒有反應，再按一次', flush=True)
        count, code = re.search(r'已存 (\d+) 筆', shown), re.search(r'資料碼 ([0-9a-f]{16})', shown)
        self.dismiss('OK')
        end = time.time() + 15
        while self.find('資料碼'):
            assert time.time() < end, '「核對」視窗沒有關閉'
        return int(count[1]), code[1]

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

    def __init__(self, out, proof):
        self.proof = proof
        runtimes = json.loads(sh('xcrun', 'simctl', 'list', 'runtimes', 'available', '-j'))['runtimes']
        runtime = max((r for r in runtimes if r['platform'] == 'iOS'), key=lambda r: [int(x) for x in r['version'].split('.')])
        kind = next(t for t in runtime['supportedDeviceTypes'] if t['name'] in ('iPhone 16', 'iPhone 17'))
        # 只用自己建立的專用裝置。本機重跑時沿用同一台，不累積。
        name = 'noteonce-core-lab'
        owned = [d['udid'] for d in json.loads(sh('xcrun', 'simctl', 'list', 'devices', 'available', '-j'))['devices'].get(runtime['identifier'], []) if d['name'] == name]
        self.sim = owned[0] if owned else sh('xcrun', 'simctl', 'create', name, kind['identifier'], runtime['identifier']).strip()
        atexit.register(lambda: sh('xcrun', 'simctl', 'shutdown', self.sim, check=False))
        if not owned:
            # 固定英文鍵盤，輸入測試文字時才不會進入注音組字。只寫這台新裝置自己的設定檔。
            prefs = Path.home() / 'Library/Developer/CoreSimulator/Devices' / self.sim / 'data/Library/Preferences/.GlobalPreferences.plist'
            prefs.parent.mkdir(parents=True, exist_ok=True)
            prefs.write_bytes(plistlib.dumps({'AppleLanguages': ['en-US'], 'AppleLocale': 'en_US', 'AppleKeyboards': ['en_US@sw=QWERTY;hw=Automatic']}))
        sh('xcrun', 'simctl', 'bootstatus', self.sim, '-b', timeout=600)
        sh('xcrun', 'simctl', 'uninstall', self.sim, ID, check=False)
        sh('xcrun', 'simctl', 'install', self.sim, out / 'NoteOnce.app', timeout=300)
        self.bundle = sh('xcrun', 'simctl', 'get_app_container', self.sim, ID).strip()
        self.data = Path(sh('xcrun', 'simctl', 'get_app_container', self.sim, ID, 'data').strip())
        # 之後會清空與刪除這個資料夾，先確認它屬於專用裝置。
        assert '/Devices/' + self.sim + '/' in str(self.data) and '/Containers/Data/Application/' in str(self.data)
        self.info = {'os': 'iOS ' + runtime['version'], 'device': kind['name'], 'xcode': sh('xcodebuild', '-version').split('\n')[0]}
        self.build = Path(os.environ['RUNNER_TEMP']) / 'driver'
        sh('xcodebuild', *self.driver, '-destination', 'id=' + self.sim, '-derivedDataPath', self.build, 'build-for-testing', '-quiet', timeout=1200)
        self.connect()

    driver = '-project', str(HERE / 'ios/Driver.xcodeproj'), '-scheme', 'Driver'

    def connect(self):
        server = socket.create_server(('127.0.0.1', 0))
        server.settimeout(5)
        self.log = open(Path(os.environ['RUNNER_TEMP']) / 'driver.log', 'w')
        self.runner = subprocess.Popen(['xcodebuild', *self.driver, '-destination', 'id=' + self.sim, '-derivedDataPath', str(self.build),
                                        '-parallel-testing-enabled', 'NO', '-test-timeouts-enabled', 'NO', 'test-without-building'],
                                       stdout=self.log, stderr=subprocess.STDOUT, env={**os.environ, 'TEST_RUNNER_DRIVER_PORT': str(server.getsockname()[1])})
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
        try:
            self.wire.sendall((json.dumps(message) + '\n').encode())
            line = self.reader.readline()
        except OSError:
            line = ''
        if not line:
            raise ToolLost('畫面操作程式已結束' + self.why())
        return json.loads(line)

    def nodes(self):
        return [Node(*row) for row in self.ask(do='nodes').get('nodes', [])]

    def launch(self):
        self.ask(do='launch')

    def tap(self, x, y):
        self.ask(do='tap', x=x, y=y)

    def type(self, text):
        self.ask(do='type', text=text)

    def dismiss(self, button):
        assert self.ask(do='dismiss', text=button)['ok'], '找不到「%s」' % button
        self.trail = (getattr(self, 'trail', []) + ['關閉視窗「%s」' % button])[-14:]

    def home(self):
        self.ask(do='home')

    def foreground(self):
        self.ask(do='activate')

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

    def evict(self):
        store = self.data / 'Library/WebKit'
        assert any(store.rglob('*')), '找不到網頁儲存'
        shutil.rmtree(store)

    def files(self):
        folder = self.data / 'Documents/noteonce-copies'
        return [(f.name, f.read_bytes()) for f in folder.iterdir()] if folder.exists() else []

    def shot(self, name):
        sh('xcrun', 'simctl', 'io', self.sim, 'screenshot', self.proof / (name + '.png'), check=False)

    def close(self):
        try:
            self.ask(do='quit')
            self.runner.wait(60)
        except Exception:
            self.runner.kill()
        sh('xcrun', 'simctl', 'shutdown', self.sim, check=False)


class Android(Phone):
    home_dir = '/data/user/0/' + ID
    # uiautomator 本身會等畫面靜止才輸出，不必再讀一次。
    steady = Phone.wait
    field = '輸入欄'
    ways = 'force-stop', 'SIGKILL'

    def __init__(self, out, proof):
        self.proof = proof
        image = 'system-images;android-35;google_apis;x86_64'
        os.environ['ANDROID_AVD_HOME'] = str(Path(os.environ['RUNNER_TEMP']) / 'avd')
        Path(os.environ['ANDROID_AVD_HOME']).mkdir(exist_ok=True)
        subprocess.run(['sdkmanager', 'emulator', image], input='y\n' * 20, text=True, check=True, stdout=subprocess.DEVNULL, timeout=900)
        subprocess.run(['avdmanager', 'create', 'avd', '-f', '-n', 'core', '-k', image, '-d', 'pixel_5'], input='no\n', text=True, check=True, timeout=120)
        self.log = open(Path(os.environ['RUNNER_TEMP']) / 'emulator.log', 'w')
        self.emulator = subprocess.Popen(['emulator', '@core', '-no-window', '-no-snapshot', '-no-audio', '-no-boot-anim', '-gpu', 'swiftshader_indirect', '-memory', '3072'],
                                         stdout=self.log, stderr=subprocess.STDOUT)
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
        for setting in ('window_animation_scale', 'transition_animation_scale', 'animator_duration_scale'):
            self.adb('settings put global ' + setting + ' 0')
        self.adb('cmd connectivity airplane-mode enable; svc power stayon true; settings put system screen_off_timeout 1800000; wm dismiss-keyguard')
        sh('adb', 'install', '-r', out / 'app.apk', timeout=300)
        self.adb('pm grant ' + ID + ' android.permission.POST_NOTIFICATIONS', check=False)
        view = re.search(r': \(([^)]+)\)', self.adb('dumpsys webviewupdate | grep "Current WebView package"', check=False) or '')
        self.info = {'os': 'Android ' + self.adb('getprop ro.build.version.release').strip(), 'device': 'pixel_5 x86_64',
                     'webview': view[1] if view else '', 'network': '飛航模式 ' + self.adb('settings get global airplane_mode_on').strip()}

    def adb(self, command, **options):
        return sh('adb', 'shell', command, **options)

    def nodes(self):
        for _ in range(8):
            raw = sh('adb', 'exec-out', 'uiautomator', 'dump', '/dev/tty', check=False, timeout=60)
            if '<hierarchy' in raw:
                rows = []
                for x in ET.fromstring(raw[raw.index('<?xml'):raw.rindex('</hierarchy>') + 12]).iter('node'):
                    a, b, c, d = map(int, re.findall(r'-?\d+', x.get('bounds')))
                    # 空白輸入欄在這份輸出裡沒有名稱，只能由類別辨認。
                    extra = '輸入欄' if x.get('class') == 'android.widget.EditText' else ''
                    if x.get('text') or x.get('content-desc') or extra:
                        rows.append(Node(x.get('content-desc') or x.get('text'), x.get('text'), a, b, c - a, d - b, extra))
                return rows
            time.sleep(.5)
        return []

    def launch(self):
        self.adb('am start -W -n ' + ID + '/.MainActivity', timeout=180)

    foreground = launch

    def tap(self, x, y):
        self.adb('input tap %d %d' % (x, y))

    def type(self, text):
        self.adb('input text ' + text)

    def home(self):
        self.adb('input keyevent HOME')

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
                filled += sum(abs(a - b) for a, b in zip(pixels[at:at + 3], (33, 99, 58))) < 24
        return filled > 120

    def reset(self):
        self.adb('pm clear ' + ID)
        self.adb('pm grant ' + ID + ' android.permission.POST_NOTIFICATIONS', check=False)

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


def cold_start(p, report):
    started = time.time()
    p.launch()
    p.wait('已完成 0 / 0', 240)
    report['首次可見秒數'] = round(time.time() - started, 1)
    p.shot('01-first')
    if os.environ.get('SHOW_TREE'):
        for n in p.nodes():
            print(repr(n.text), round(n.x), round(n.y), round(n.w), round(n.h))
    assert p.code()[0] == 0
    # 沒有打開的日期輪播與月曆不能出現在讀屏的範圍內。
    assert not p.find('返回日頁') and not p.find('上個月'), '看不見的頁面仍可被讀屏走到'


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
    p.launch()
    p.wait('已完成 0 / 0', 120)
    p.add(text, 1)
    box = p.steady('完成', 30, exact=True)
    p.aim(harsh)
    started = time.time()
    if isinstance(p, Android):
        seen = p.confirm_and_kill(box, .5 + .1 * (attempt % 6))
        p.acknowledged = text if seen else None
    else:
        p.tap(*box.center)
        p.wait('已完成 1 / 1', 30)
        seen, p.acknowledged = True, text
        p.kill()
    spent = round((time.time() - started) * 1000)
    p.launch()
    p.wait('/ 1', 120)
    done, kept = bool(p.find('已完成 1 / 1')), bool(p.find(text))
    count, code = p.code()
    if attempt in (1, 2):
        p.shot('02-after-kill-%d' % attempt)
    return {'輪': attempt, '方式': p.ways[harsh], '終止前已確認': seen, '點擊至終止毫秒含命令往返': spent,
            '冷開後筆數': count, '文字相符': kept, '仍為已完成': done, '資料碼': code}


def unconfirmed_kills(p, report):
    """送出後在確認之前終止。結果可以是有或沒有，但不得重複、不得鎖住，之後必須能繼續寫。

    終止時機逐輪逼近「剛好存成」與「剛好沒存成」的交界，兩種結果都要出現過，才算真的打斷到寫入。"""
    rows, chance = [], random.Random(20261223)
    report['逐輪'], report['工具中斷重做'] = rows, 0
    p.reset()
    p.launch()
    p.wait('已完成 0 / 0', 120)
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
    p.launch()
    p.wait('已完成 0 / 0', 120)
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
        p.shot('04-evicted')
    assert p.find('3 則記事') and not p.find('已完成 1 / 3')
    p.press('用保護副本重建')
    p.wait('已完成 1 / 3', 60)
    assert p.code() == before, '還原後的內容和清除前不同'
    p.shot('05-restored')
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


def main():
    platform, out, proof = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    proof.mkdir(parents=True, exist_ok=True)
    package = out / ('app.apk' if platform == 'android' else 'NoteOnce.app/main.jsbundle')
    report = {'commit': os.environ.get('SOURCE_SHA', ''), 'platform': platform, 'page_sha256': json.loads((out / 'source.json').read_text())['page'],
              ('apk_sha256' if platform == 'android' else 'jsbundle_sha256'): hashlib.sha256(package.read_bytes()).hexdigest(),
              'scope': ('本機 Mac' if LOCAL else 'GitHub 主機') + '模擬器、離線核心 Release、無測試掛鉤、虛構資料', 'results': {}}
    phone, failed = None, 0
    try:
        phone = (Android if platform == 'android' else IOS)(out, proof)
        report['environment'] = phone.info
        for name, case in (('冷啟動', cold_start), ('確認後終止', confirmed_kills), ('確認前終止', unconfirmed_kills), ('網頁儲存被清掉', evicted_store), ('新增後立刻回主畫面', background_flush)):
            entry = report['results'][name] = {}
            began = time.time()
            try:
                phone.ready()
                case(phone, entry)
                entry['結果'] = '通過'
            except Exception as error:
                failed += 1
                entry['結果'], entry['原因'] = '未通過', clean(str(error))[:4500]
                entry['最後操作'] = getattr(phone, 'trail', [])
                print('最後操作 ' + ' → '.join(entry['最後操作']), flush=True)
                phone.shot('failed-' + case.__name__)
                try:
                    (proof / ('failed-' + case.__name__ + '.txt')).write_text('\n'.join(repr((n.text, n.x, n.y, n.w, n.h)) for n in phone.nodes()))
                except Exception:
                    pass
            entry['耗時秒數'] = round(time.time() - began)
            print(('PASS ' if entry['結果'] == '通過' else 'FAIL ') + name, entry.get('原因', ''), flush=True)
    finally:
        (proof / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1))
        print(json.dumps(report, ensure_ascii=False, indent=1))
        if phone:
            phone.close()
    return 1 if failed or len(report['results']) < 5 else 0


if __name__ == '__main__':
    sys.exit(main())
