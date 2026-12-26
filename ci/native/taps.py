#!/usr/bin/env python3
"""只在測試分支用。連續多次開啟，每次只按一下，記錄有沒有反應。漏掉時把系統的觸控紀錄全部倒出來。
TONGUE=zh-Hant-TW 固定。PART 含 fresh 是首次開啟按「開始寫」，含 again 是有記事時按「設定」。"""
import os, sys, time
from pathlib import Path
import run


def log(p, seconds):
    text = run.sh('xcrun', 'simctl', 'spawn', p.sim, 'log', 'show', '--style', 'compact', '--info', '--debug', '--last', '%ds' % seconds, '--predicate',
                  'process == "noteonce" AND (category == "ViewGestures" OR category == "ViewState" OR category CONTAINS[c] "gesture" OR category CONTAINS[c] "touch" OR category CONTAINS[c] "event" '
                  'OR eventMessage CONTAINS[c] "touch" OR eventMessage CONTAINS[c] "gesture" OR eventMessage CONTAINS[c] "didCommitLoad" OR eventMessage CONTAINS[c] "unresponsive" OR eventMessage CONTAINS[c] "active")',
                  check=False, timeout=240)
    return [l[11:300] for l in text.splitlines() if 'log run noninteractively' not in l][-110:]


def main():
    out, proof = Path(sys.argv[2]), Path(sys.argv[3]); proof.mkdir(parents=True, exist_ok=True)
    p = run.IOS(out, proof); missed, rounds, fresh, shown = 0, int(os.environ.get('ONLY') or 50), 'fresh' in os.environ['PART'], 0
    try:
        if not fresh:
            p.reset(); p.begin(); p.add('AA', 1)
        for n in range(rounds):
            if fresh:
                p.reset(); button, before, after = '開始寫', '從備份匯入', None
            else:
                p.stop(); button, before, after = '設定', None, '閱讀與外觀'
            began = time.time(); p.launch(); p.wait(button, 240, exact=True); seen = time.time() - began
            load = os.getloadavg()[0]; pressed = time.time(); p.press(button, exact=True); sent = time.time() - pressed; ok = None
            stamp = time.strftime('%H:%M:%S')
            while time.time() - pressed < 20:
                if (not p.find(before)) if before else p.find(after):
                    ok = time.time() - pressed; break
            print('第 %d 次 看見 %.1f 送出 %.1f %s 負載 %.0f 按完 %s' % (n, seen, sent, '有反應 %.1f' % ok if ok else '沒有反應', load, stamp), flush=True)
            if not ok or n == 1:
                rows = log(p, 60 if not ok else 25); print('觸控紀錄\n  ' + '\n  '.join(rows), flush=True)
            if not ok:
                missed += 1; run.thumbnail(p, 'miss-%d' % n)
                p.press(button, exact=True); time.sleep(4)
                print('再按一次：' + ('有反應' if ((not p.find(before)) if before else p.find(after)) else '沒有反應') + ' ' + time.strftime('%H:%M:%S'), flush=True)
                if missed >= 5:
                    break
        print('共 %d 次，沒有反應 %d 次' % (n + 1, missed), flush=True)
    finally:
        p.close()


if __name__ == '__main__':
    main()
