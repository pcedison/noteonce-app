"""診斷用：網頁程序被收回並自動恢復後，Android 讀屏（無障礙樹）是否完整。不是驗收，不併入主線。"""
import os, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run

ROUNDS = 5


def sample(p, label):
    seen = [n.label.strip() for n in p.nodes()]
    full = all(any(w in x for x in seen) for w in ('AA', '設定', '搜尋', '更多操作'))
    print('取樣 %s 完整=%s %s' % (label, full, ' | '.join(seen)[:500]), flush=True)
    return full


def logs(p):
    print('--- logcat ---')
    print(p.adb("logcat -d | grep -iE 'command.?line|renderer-accessibility|AutoDisableAccessib|cr_Aw|cr_BrowserStartup|webview_zygote' | tail -30", check=False))
    print(p.adb('cat /data/local/tmp/webview-command-line', check=False))
    print(p.adb('getprop ro.build.type; settings get secure enabled_accessibility_services; settings get secure accessibility_enabled', check=False))


def main():
    out, proof = Path(sys.argv[1]), Path(sys.argv[2])
    proof.mkdir(parents=True, exist_ok=True)
    p = run.Android(out, proof)
    print(p.info)
    totals = []
    try:
        for i in range(1, ROUNDS + 1):
            try:
                p.ready()
                p.reset()
                p.launch()
                p.wait('已完成 0 / 0', 120)
                p.add('AA', 1)
                code = p.code()
                print('第 %d 輪' % i, flush=True)
                sample(p, '收回前')
                p.adb('logcat -c', check=False) if i > 1 else logs(p)
                p.reclaim()
                began, first = time.time(), None
                for wait in (3, 8, 15, 30, 45):
                    time.sleep(max(0, wait - (time.time() - began)))
                    if sample(p, '恢復後 %d 秒' % round(time.time() - began)):
                        first = wait
                        break
                how = '自己就完整（%s 秒）' % first if first else None
                if not how:
                    run.thumbnail(p, 'partial-%d' % i)
                    logs(p)
                    p.adb('input keyevent TAB')
                    time.sleep(3)
                    if sample(p, '按 TAB 後'):
                        how = 'TAB 後完整'
                if not how:
                    p.adb('input keyevent HOME')
                    time.sleep(3)
                    p.launch()
                    time.sleep(5)
                    how = '回主畫面再回來後完整' if sample(p, '回前景後') else '仍不完整'
                same = p.code() == code
                totals.append((i, how, '資料碼相同' if same else '資料碼不同'))
                print('結果', totals[-1], flush=True)
            except Exception:
                traceback.print_exc()
                totals.append((i, '工具錯誤', ''))
    finally:
        print('總結 ' + os.environ.get('VARIANT', ''))
        for row in totals:
            print('總結', row)


if __name__ == '__main__':
    main()
