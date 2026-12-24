"""診斷用：網頁程序被收回並自動恢復後，Android 讀屏（無障礙樹）是否完整。不是驗收，不併入主線。"""
import os, sys, time, traceback
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run

ROUNDS = 3
READER_ROUNDS = 4
WANTED = 'AA', '設定', '搜尋', '更多操作'


def heard(p, label, fresh=False):
    """一直連著的讀屏服務此刻讀得到什麼。"""
    key = 'd%d' % (time.time() * 1000)
    p.adb('am broadcast -a lab.reader.DUMP -p lab.reader --es id %s --ez fresh %s' % (key, str(fresh).lower()), check=False)
    end, raw = time.time() + 15, ''
    while time.time() < end and key + ' END' not in raw:
        time.sleep(1)
        raw = p.adb('logcat -d -s LABREADER:I', check=False)
    seen = [line.split(key + ' NODE ', 1)[1].strip() for line in raw.splitlines() if key + ' NODE ' in line]
    tail = [line.split(key + ' ', 1)[1] for line in raw.splitlines() if key + ' END' in line]
    full = all(any(w in x for x in seen) for w in WANTED)
    print('讀屏 %s 完整=%s %s %s' % (label, full, tail, ' | '.join(seen)[-260:]), flush=True)
    return full


def reader_round(p, i):
    p.ready()
    p.reset()
    p.launch()
    p.wait('已完成 0 / 0', 120)
    p.add('AA', 1)
    p.code()
    p.stop()
    # 這一段不用任何測試參數，和真的手機一樣。
    p.adb('rm -f /data/local/tmp/webview-command-line; logcat -c', check=False)
    p.adb('settings put secure enabled_accessibility_services lab.reader/lab.reader.Reader; settings put secure accessibility_enabled 1')
    end = time.time() + 40
    while 'CONNECTED' not in p.adb('logcat -d -s LABREADER:I', check=False):
        assert time.time() < end, '讀屏服務沒有連上'
        time.sleep(1)
    try:
        p.launch()
        time.sleep(12)
        cold = heard(p, '第 %d 輪 冷開後' % i)
        p.reclaim()
        began, first = time.time(), None
        for wait in (4, 8, 15, 30, 45):
            time.sleep(max(0, wait - (time.time() - began)))
            if heard(p, '恢復後 %d 秒' % round(time.time() - began)):
                first = wait
                break
        extra = ''
        if not first:
            run.thumbnail(p, 'reader-partial-%d' % i)
            extra = '清快取後=%s' % heard(p, '清快取', True)
            p.adb('input keyevent HOME')
            time.sleep(3)
            p.launch()
            time.sleep(6)
            extra += ' 回前景後=%s' % heard(p, '回前景後')
        return 'reader', i, '冷開完整=%s' % cold, '恢復完整=%s' % (('%d 秒內' % first) if first else '否'), extra
    finally:
        p.adb('settings delete secure enabled_accessibility_services; settings put secure accessibility_enabled 0', check=False)
        p.stop()
        time.sleep(3)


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
    run.sh('adb', 'install', '-r', os.environ['READER'], timeout=120)
    flags = p.adb('cat /data/local/tmp/webview-command-line').strip()
    try:
        for i in range(1, READER_ROUNDS + 1):
            try:
                totals.append(reader_round(p, i))
            except Exception:
                traceback.print_exc()
                totals.append(('reader', i, '工具錯誤'))
            print('結果', totals[-1], flush=True)
        p.adb("echo '%s' > /data/local/tmp/webview-command-line; chmod 644 /data/local/tmp/webview-command-line" % flags)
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
                sample(p, '開關一次面板後')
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
