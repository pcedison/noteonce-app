"""只供實驗，不合併。直接看網頁裡的輸入欄：強制終止後草稿還在不在，以及打的字為什麼沒進去。"""
import json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
LIB = '/tmp/probe-lib'
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--target', LIB, 'websocket-client'], check=True)
sys.path.insert(0, LIB)
import websocket
import run, shots

class Page:
    def __init__(self, p):
        end = time.time() + 60
        while True:
            try:
                pid = p.adb('pidof ' + run.ID, check=False).strip().split()[0]
                subprocess.run(['adb', 'forward', 'tcp:9333', 'localabstract:webview_devtools_remote_' + pid], check=True, capture_output=True)
                pages = json.load(urllib.request.urlopen('http://127.0.0.1:9333/json', timeout=5))
                self.ws = websocket.create_connection(pages[0]['webSocketDebuggerUrl'], timeout=30, suppress_origin=True); break
            except Exception as error:
                if time.time() > end: raise
                time.sleep(.1)
        self.n = 0
    def js(self, code):
        self.n += 1; self.ws.send(json.dumps({'id': self.n, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'returnByValue': True, 'awaitPromise': True}}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get('id') == self.n:
                if 'exceptionDetails' in r['result']: raise RuntimeError(str(r['result'])[:300])
                return r['result']['result'].get('value')

KILL, HOW = (0, .1, .3, .7, 1.5), ('立刻', '等鍵盤', '螢幕鍵盤')

def main():
    out, proof = Path(sys.argv[2]), Path(sys.argv[3]); proof.mkdir(parents=True, exist_ok=True)
    p = run.Android(out, proof); p.say, p.counted = shots.speaker(p.tongue), shots.COUNTED.get(p.tongue, p.counted); busy = []; lost = {str(k): [0, 0, 0] for k in KILL}; keys = {h: [0, 0, 0] for h in HOW}; part = os.environ.get('PART', '')
    if part.endswith('busy'): busy = [subprocess.Popen(['sh', '-c', 'while :; do :; done']) for _ in range(5)]
    try:
        p.plant(run.library({str(p.today()): [('AA', False)]})); spot = None; want = None; delay = 0
        began = time.time()
        for n in range(150):
            if time.time() - began > 1800: break
            try:
                p.launch(); g = Page(p); end = time.time() + 60
                while g.js("typeof storageState==='undefined'?'':document.readyState+storageState") != 'completeready':
                    assert time.time() < end, '沒有準備好'; time.sleep(.05)
                v = g.js('input.value')
                if want is not None:
                    lost[str(delay)][0] += 1
                    if v != want:
                        lost[str(delay)][1 if v else 2] += 1
                        print('PROBE 草稿不同', n, '終止延遲', delay, '終止前', len(want), '重開後', len(v), '儲存區', g.js('localStorage.getItem(DRAFT_KEY)'), json.dumps(g.js('__log.slice(0,25)')), flush=True)
                if spot is None:
                    time.sleep(3); spot = p.find('輸入欄').center; print('PROBE 輸入欄', spot, flush=True)
                if len(v) >= 12:
                    g.js("(()=>{input.value='';input.dispatchEvent(new Event('input'))})()"); v = ''
                how = HOW[n % 3]; mark = g.js('__log.length')
                g.js('__log.length=0'); p.adb('input tap %d %d' % spot); t = time.time(); shown = None
                if how != '立刻':
                    while 'mInputShown=true' not in p.adb('dumpsys input_method', check=False): assert time.time() < t + 30, '沒有鍵盤'
                    shown = round(time.time() - t, 2)
                if how == '螢幕鍵盤':
                    time.sleep(.6); top = p.keyboard()
                    if top is None: time.sleep(1); top = p.keyboard()
                    high = p.size[1]; row = top + 130 + (high - 130 - top - 130) * (.3 if part.startswith('probe-zh') else .375)
                    p.adb('input tap 540 %d' % row)
                else: p.adb('input text x')
                end = time.time() + 5; now = v
                while len(now) != len(v) + 1 and time.time() < end: time.sleep(.02); now = g.js('input.value')
                keys[how][0] += 1
                if len(now) != len(v) + 1:
                    keys[how][1 if len(now) == len(v) else 2] += 1
                    print('PROBE 字不對', n, how, '前', len(v), '後', len(now), repr(now), '鍵盤秒', shown, '負載', round(os.getloadavg()[0], 1), json.dumps(g.js('__log')), flush=True); p.snap('probe-%d' % n)
                elif n < 6: print('PROBE 正常範例', how, repr(now), json.dumps(g.js('__log')), flush=True)
                want = now if how != '螢幕鍵盤' else None; delay = KILL[(n // 3) % 5]; time.sleep(delay)
                if how == '螢幕鍵盤': g.js('input.blur()'); time.sleep(.2); want = g.js('input.value')
                p.adb('am force-stop ' + run.ID)
            except Exception as error:
                print('PROBE 作廢', n, str(error)[:200], flush=True); want = None; p.adb('am force-stop ' + run.ID); time.sleep(1)
    finally:
        for b in busy: b.kill()
        print('PROBE 合計 草稿{終止延遲:[次數,少字,不見]}', json.dumps(lost), '打字{方式:[次數,沒進去,整段被換掉]}', json.dumps(keys, ensure_ascii=False), flush=True); p.close()
main()
