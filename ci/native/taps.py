#!/usr/bin/env python3
"""只在測試分支用。連續多次首次開啟，每次只按一下「開始寫」，記錄有沒有反應與系統的觸控紀錄。"""
import os, sys, time
from pathlib import Path
import run


def log(p, seconds):
    text = run.sh('xcrun', 'simctl', 'spawn', p.sim, 'log', 'show', '--style', 'compact', '--info', '--debug', '--last', '%ds' % seconds, '--predicate',
                  'category == "ViewGestures" OR eventMessage CONTAINS[c] "singletap" OR eventMessage CONTAINS[c] "potential tap" OR eventMessage CONTAINS[c] "synthetic click" OR eventMessage CONTAINS[c] "single tap"',
                  check=False, timeout=240)
    return [l[:260] for l in text.splitlines()[-14:]]


def main():
    out, proof = Path(sys.argv[2]), Path(sys.argv[3]); proof.mkdir(parents=True, exist_ok=True)
    p = run.IOS(out, proof); missed = 0; rounds = 16
    try:
        for n in range(rounds):
            p.reset(); began = time.time(); p.launch(); p.wait('開始寫', 240, exact=True); seen = time.time() - began
            pause = (0, 0, 3, 8)[n % 4]; time.sleep(pause)
            load = os.getloadavg()[0]; pressed = time.time(); p.press('開始寫', exact=True); sent = time.time() - pressed; ok = None
            while time.time() - pressed < 20:
                if not p.find('從備份匯入'):
                    ok = time.time() - pressed; break
            print('第 %d 次 看見 %.1f 秒 等 %d 秒 送出 %.1f 秒 %s 負載 %.1f' % (n, seen, pause, sent, '有反應 %.1f 秒' % ok if ok else '沒有反應', load), flush=True)
            if not ok or n in (1, 5):
                print('觸控紀錄\n  ' + '\n  '.join(log(p, 45)), flush=True)
            if not ok:
                missed += 1; p.press('開始寫', exact=True); time.sleep(4)
                print('再按一次：' + ('沒有反應' if p.find('從備份匯入') else '有反應'), flush=True)
                print('觸控紀錄\n  ' + '\n  '.join(log(p, 15)), flush=True)
        print('共 %d 次，沒有反應 %d 次' % (rounds, missed), flush=True)
    finally:
        p.close()


if __name__ == '__main__':
    main()
