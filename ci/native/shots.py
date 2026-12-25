"""用正式安裝包拍商店截圖。內容全部虛構，畫面照 App 原樣，不加字也不修圖。
用法：shots.py android|ios <安裝包資料夾> <輸出資料夾>。iPhone 機型由 SIM_DEVICE 指定。
GitHub 上會把原尺寸 PNG 印進紀錄，用 shots.py read <紀錄> <輸出資料夾> 取回。"""
import base64
import datetime
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run


def scenes(p, shoot):
    today = p.today()
    day = lambda n: today + datetime.timedelta(n)
    at = lambda d, hour, minute=0: run.stamp(datetime.datetime.combine(d, datetime.time(hour, minute), p.zone).timestamp())
    buy = lambda n, amount: {'fact': {'kind': 'buy', 'at': str(day(n)), 'amount': amount}}
    question = '我最後一次買燕麥奶是哪天'
    days = {day(0): [('寄回借來的書', True), ('訂生日蛋糕，草莓口味', False, {'remind': at(day(1), 10)}), ('晚餐後散步三十分鐘', False), ('問陳老師下週的上課時間', False)],
            day(-1): [('繳水費', True), ('陽台的薄荷換盆', True), ('打電話給奶奶', True)],
            day(-3): [('燕麥奶 一瓶', True, buy(-3, 130)), ('整理書桌抽屜', True)], day(-10): [('燕麥奶 兩瓶', True, buy(-10, 240))],
            day(2): [('和小安吃午餐', False)], day(5): [('牙醫 複診', False, {'fact': {'kind': 'visit', 'at': at(day(5), 14)}})]}
    # 月曆那張要看得到每天寫了幾則。只補過去的日子，全部已完成，開啟時才不會先問要不要帶到今天。
    daily = ['洗衣服', '讀二十頁書', '買青菜', '倒垃圾', '澆花', '回覆信件', '跑步三公里']
    for back in range(2, 40):
        rows = days.setdefault(day(-back), [])
        rows += [(text, True) for text in daily[back % 5:][:(back * 3) % 4]]
    if not p.chinese:
        # 不能直接輸入中文的平台，問句從一則私人記事複製。放在很久以前，不會出現在任何一張圖。
        days[day(0)].append((question, False, {'priv': True}))

    def pack():
        # 寫下的時間照模擬器的時區排成早上，一則比一則晚。
        return run.library({str(d): [(text, done, {'created': at(d, 8 + n // 3, 5 + 17 * (n % 3)), **(more[0] if more else {})}) for n, (text, done, *more) in enumerate(rows)]
                            for d, rows in days.items() if rows})

    raw = pack()
    p.appearance()
    p.plant(raw)
    if p.chinese:
        time.sleep(4)
        shoot('1-today')
    run.ask(p, question)
    p.wait('已購 2 筆')
    p.hush()
    time.sleep(2)
    shoot('3-ask')
    p.press('完成', exact=True)
    p.gone('本機規則核對')
    if not p.chinese:
        # 問完就把那則私人記事拿掉，重新放入乾淨的內容。
        days[day(0)].pop()
        raw = pack()
        # 時間欄位照台灣的習慣顯示。複製貼上要認英文選單，所以做完才把整台模擬器換成繁體中文。
        p.adb('setprop persist.sys.locale zh-TW')
        run.sh('adb', 'reboot', check=False)
        time.sleep(15)
        p.boot()
        p.adb('wm size 1080x1920; wm density 380')
        time.sleep(5)
        p.plant(raw)
        time.sleep(4)
        shoot('1-today')
    p.press('月曆')
    p.wait('%d月 · ' % today.month)
    time.sleep(2)
    shoot('4-month')
    p.press('今天', exact=True)
    p.wait('已完成 1 / 4')
    if isinstance(p, run.Android):
        p.adb('appops set ' + run.ID + ' SCHEDULE_EXACT_ALARM allow')
    run.alerts_on(p)
    p.menu('本機提醒')
    p.wait('已啟用', 60, exact=True)
    if isinstance(p, run.Android):
        # 中文系統的時間欄位只寫「9:00」。旁邊的文字要分得出早晚，每次拍都順便核對。
        p.wait('晚上 9:00')
    time.sleep(2)
    shoot('5-reminder')
    if isinstance(p, run.Android):
        p.press('完成', exact=True)
        p.press('完成', exact=True)
        p.press('訂生日蛋糕')
        p.wait('記事內容')
        p.wait('上午 10:00')
        time.sleep(2)
        shoot('check-edit')
    p.appearance(dark=True)
    p.plant(raw)
    time.sleep(4)
    shoot('6-dark')
    p.appearance()
    p.plant(raw)
    for done in (2, 3, 4):
        p.press('完成', exact=True)
        p.wait('已完成 %d / 4' % done)
    p.wait('這一頁，都完成了')
    time.sleep(3)
    shoot('2-stamp')


def bars(p):
    """狀態列固定成乾淨的樣子，時間 9:41、電量滿格。只影響拋棄式模擬器。"""
    if isinstance(p, run.IOS):
        run.sh('xcrun', 'simctl', 'status_bar', p.sim, 'override', '--time', '9:41', '--dataNetwork', 'wifi', '--wifiMode', 'active', '--wifiBars', '3',
               '--cellularMode', 'active', '--cellularBars', '4', '--batteryState', 'discharging', '--batteryLevel', '100')
        return
    p.adb('settings put global sysui_demo_allowed 1')
    demo = 'am broadcast -a com.android.systemui.demo -e command '
    for step in ('enter', 'clock -e hhmm 0941', 'battery -e level 100 -e plugged false', 'network -e airplane hide -e wifi hide -e mobile hide', 'notifications -e visible false'):
        p.adb(demo + step)


def main():
    platform, out, proof = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    proof.mkdir(parents=True, exist_ok=True)
    if platform == 'read':
        parts = {}
        for name, piece in re.findall(r'SHOT (\S+) (\S+)$', out.read_text(errors='replace'), re.M):
            parts.setdefault(name, []).append(piece)
        for name, pieces in parts.items():
            (proof / (name + '.png')).write_bytes(base64.b64decode(''.join(pieces)))
            print(name)
        return
    phone = (run.Android if platform == 'android' else run.IOS)(out, proof)
    try:
        if platform == 'android':
            # Google Play 要 9:16。模擬器原本的畫面比較長。
            phone.adb('wm size 1080x1920; wm density 380')
            time.sleep(5)

        def shoot(name):
            bars(phone)
            time.sleep(1)
            phone.shot(name)
            text = base64.b64encode((proof / (name + '.png')).read_bytes()).decode()
            for n in range(0, len(text), 8000):
                print('SHOT %s %s' % (name, text[n:n + 8000]), flush=True)
            print('拍好 ' + name, flush=True)

        try:
            scenes(phone, shoot)
        except Exception:
            shoot('failed')
            print('最後操作 ' + ' → '.join(getattr(phone, 'trail', [])), flush=True)
            raise
    finally:
        phone.close()


if __name__ == '__main__':
    main()
