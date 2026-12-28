"""只供實驗，不合併。冷啟動後點輸入欄，一半立刻送字，一半等鍵盤出現再送字，看哪一種會少字。"""
import json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run

def main():
    platform, out, proof = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]); proof.mkdir(parents=True, exist_ok=True)
    p = run.Android(out, proof); busy = []; tally = {'立刻': [0, 0], '等鍵盤': [0, 0]}
    try:
        p.plant(run.library({str(p.today()): [('AA', False)]})); p.launch(); p.wait('已完成 0 / 1', 120)
        if os.environ.get('PART') == 'race-busy':
            busy = [subprocess.Popen(['sh', '-c', 'while :; do :; done']) for _ in range(6)]
        for n in range(60):
            way = ('立刻', '等鍵盤')[n % 2]; before = p.typed(raw=True).strip()
            p.stop(); time.sleep(2); p.launch(); p.wait('已完成 0 / 1', 120); p.press(p.field); t = time.time()
            shown = None
            if way == '等鍵盤':
                while 'mInputShown=true' not in p.adb('dumpsys input_method', check=False):
                    assert time.time() < t + 40, '鍵盤沒有出現'
                shown = round(time.time() - t, 2)
            p.type('x'); ok, end = False, time.time() + 15
            while time.time() < end and not ok:
                ok = p.typed(raw=True).strip() == before + 'x'
            tally[way][0] += 1; tally[way][1] += not ok
            again = None
            if not ok:
                now = p.typed(raw=True).strip(); p.type('x'); time.sleep(3); again = [before, now, p.typed(raw=True).strip()]
                p.snap('lost-%d' % n)
            print('RACE', n, way, '有' if ok else '少字', '鍵盤秒', shown, '負載', os.getloadavg()[0], again, flush=True)
            p.hush()
    finally:
        for b in busy: b.kill()
        print('RACE 合計 [次數, 少字]', json.dumps(tally, ensure_ascii=False), flush=True); p.close()
main()
