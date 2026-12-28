"""只供實驗，不合併。寫到一半的草稿，強制終止後還在不在；以及冷啟動後打的字會不會漏。兩件事分開量。
每輪：打一個字並確認畫面上有 → 依方式等待 → 強制終止 → 直接讀硬碟上的草稿 → 重開，先讀輸入欄，再點、再打字。"""
import json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run

WAYS = ('立刻終止', '等8秒', '回主畫面')

def main():
    out, proof = Path(sys.argv[2]), Path(sys.argv[3]); proof.mkdir(parents=True, exist_ok=True)
    p = run.Android(out, proof); busy = []; tally = {w: {'次數': 0, '少最後的字': 0, '整段不見': 0} for w in WAYS}; tally['打字'] = [0, 0]
    db = p.home_dir + '/app_webview/Default/Local\\ Storage/leveldb'
    def disk():
        raw = p.adb('cd ' + db + ' && for f in *.ldb *.log; do echo "== $f"; grep -a -o \'"x*",[0-9]*,[0-9]*\' $f | tail -1; done; ls -l | awk \'{print $5,$8}\' | tr "\\n" ";"', check=False)
        return ' '.join(re.sub(r'x+', lambda m: 'x%d' % len(m[0]), raw).split())
    def value():
        return p.typed(raw=True).strip()
    def until(want, seconds):
        end = time.time() + seconds
        while value() != want and time.time() < end: pass
        return value()
    try:
        p.plant(run.library({str(p.today()): [('AA', False)]})); p.launch(); p.wait('已完成 0 / 1', 120)
        if os.environ.get('PART') == 'draft-busy':
            busy = [subprocess.Popen(['sh', '-c', 'while :; do :; done']) for _ in range(4)]
        for n in range(60):
            way = WAYS[n % 3]
            try:
                had = value(); p.press(p.field); t = time.time()
                while 'mInputShown=true' not in p.adb('dumpsys input_method', check=False) and time.time() < t + 40: time.sleep(.2)
                p.type('x'); got = until(had + 'x', 12); tally['打字'][0] += 1; typed = got == had + 'x'
                if not typed: tally['打字'][1] += 1; print('DRAFT 打字漏了', n, len(had), len(got), flush=True)
                seen = time.time(); early = disk()
                if way == '等8秒': time.sleep(8)
                if way == '回主畫面': p.adb('input keyevent HOME'); time.sleep(1)
                p.stop(); age = round(time.time() - seen, 1); late = disk()
                p.launch(); p.wait('已完成 0 / 1', 120); back = until(got, 6)
                row = tally[way]; row['次數'] += 1
                if back != got: row['整段不見' if not back else '少最後的字'] += 1; p.snap('draft-%d' % n)
                print('DRAFT', n, way, 'OK' if back == got else '不同', '終止前', len(got), '重開後', len(back), '打完到終止秒', age, '負載', round(os.getloadavg()[0], 1), flush=True)
                if back != got or n < 6: print('DRAFT 硬碟 終止前', early, '| 終止後', late, flush=True)
            except AssertionError as e:
                print('DRAFT 作廢', n, str(e)[:160], flush=True)
                if "responding" in str(e):
                    p.stop(); p.launch(); p.wait('已完成 0 / 1', 180)
    finally:
        for b in busy: b.kill()
        print('DRAFT 合計', json.dumps(tally, ensure_ascii=False), flush=True); p.close()
main()
