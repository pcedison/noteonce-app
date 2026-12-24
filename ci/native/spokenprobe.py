"""診斷用：讀屏程式在網頁恢復的當下持續讀取，哪一種修法能讓內容完整。"""
import os, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run

WANTED = '搜尋', '設定', '月曆', '更多操作', '已完成 0 / 1', 'AA', '送出記事'


def raw(p):
    rows = p.hear() or []
    for kind, label, value, hint, a, b, c, d, visible, depth in rows:
        print('  ' * min(depth, 24) + ('' if visible else '(看不見) ') + kind.split('.')[-1], (label or value or hint)[:40].replace('\n', ' '), (a, b, c, d), flush=True)


def whole(p, act, limit, least=0):
    """least 秒內持續讀取但不下結論，避免把收回前的內容當成恢復後的結果。"""
    act()
    began, track = time.time(), []
    while True:
        seen = [n.text for n in p.nodes()]
        missing = [w for w in WANTED if not any(w in x for x in seen)]
        spent = round(time.time() - began, 1)
        if not track or track[-1][1] != len(missing):
            track.append((spent, len(missing)))
        if spent >= least and not missing:
            return '完整 經過（秒，缺幾項）%s' % track
        if spent > limit:
            return '缺 ' + '、'.join(missing) + ' 經過 %s' % track
        time.sleep(.3)


p = run.Android(Path(sys.argv[1]), Path(sys.argv[2]))
print(p.info)
p.launch(); time.sleep(40); p.wait('已完成 0 / 0', 240); p.add('AA', 1)
totals = []
for i in range(1, 9):
    p.stop()
    try:
        with p.listening(explore=True):
            cold = whole(p, p.launch, 25)
            time.sleep(3)
            back = whole(p, p.reclaim_and_return, 20, 7)
            totals.append((i, '冷開 ' + cold, '恢復 ' + back))
            if back.startswith('缺') and i < 4:
                raw(p)
    except Exception:
        traceback.print_exc()
        totals.append((i, '工具錯誤'))
    print('結果', totals[-1], flush=True)
for row in totals:
    print('總結', os.environ.get('VARIANT'), row)
