"""用正式安裝包拍商店截圖。內容全部虛構，畫面照 App 原樣，不加字也不修圖。
用法：shots.py android|ios <安裝包資料夾> <輸出資料夾>。iPhone 機型由 SIM_DEVICE 指定，語言由 TONGUE 指定（zh-Hant-TW、zh-Hans-CN、en-US）。
GitHub 上會把原尺寸 PNG 印進紀錄，用 shots.py read <紀錄> <輸出資料夾> 取回。"""
import base64
import datetime
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run


# 記事內容、問句與搜尋字。順序：昨天前後的生活小事，和用來回答問句的購買。
SAMPLES = {
    'zh-Hant-TW': dict(today=('寄回借來的書', '訂生日蛋糕，草莓口味', '晚餐後散步三十分鐘', '問陳老師下週的上課時間'), before=('繳水費', '陽台的薄荷換盆', '打電話給奶奶'),
                       buy=('燕麥奶 一瓶', '燕麥奶 兩瓶'), other='整理書桌抽屜', ahead=('和小安吃午餐', '牙醫 複診'), ask='我最後一次買燕麥奶是哪天', find='燕麥奶',
                       daily=('洗衣服', '讀二十頁書', '買青菜', '倒垃圾', '澆花', '回覆信件', '跑步三公里')),
    'zh-Hans-CN': dict(today=('寄回借来的书', '订生日蛋糕，草莓口味', '晚饭后散步三十分钟', '问陈老师下周的上课时间'), before=('交水费', '阳台的薄荷换盆', '给奶奶打电话'),
                       buy=('燕麦奶 一瓶', '燕麦奶 两瓶'), other='整理书桌抽屉', ahead=('和小安吃午饭', '牙医 复诊'), ask='我最后一次买燕麦奶是哪天', find='燕麦奶',
                       daily=('洗衣服', '读二十页书', '买青菜', '倒垃圾', '浇花', '回复邮件', '跑步三公里')),
    'en-US': dict(today=('Return the borrowed book', 'Order the birthday cake, strawberry', 'Walk for 30 minutes after dinner', 'Ask Ms. Chen about next week’s class'),
                  before=('Pay the water bill', 'Repot the mint on the balcony', 'Call Grandma'), buy=('Oat milk, one bottle', 'Oat milk, two bottles'), other='Tidy the desk drawer',
                  ahead=('Lunch with Ann', 'Dentist follow-up'), ask='', find='oat milk', daily=('Do the laundry', 'Read 20 pages', 'Buy vegetables', 'Take out the trash', 'Water the plants', 'Reply to emails', 'Run 3 km')),
}
COUNTED = {'zh-Hans-CN': r'([\d,]+) 条记事', 'en-US': r'([\d,]+) notes?'}
# 畫面上由幾段文字組成、對照表裡沒有單獨列出的字樣。
PIECES = {'zh-Hans-CN': {'已完成': '已完成', '已購': '已购', '筆': '条', '問一句': '问一句', '本機規則核對': '本机规则核对', '晚上': '晚上', '上午': '上午'}, 'en-US': {'已完成': 'Done'}}


def speaker(tag):
    """把流程裡的繁體字樣換成這個語言畫面上的字。對照表就是 App 打包時用的那一份。"""
    if tag == 'zh-Hant-TW':
        return lambda text: text
    table = json.loads((run.HERE.parents[1] / 'R1-05/core/lang' / ({'en-US': 'en', 'zh-Hans-CN': 'hans'}[tag] + '.json')).read_text())['text']
    known = {k.strip('　 '): v.strip('　 ') for k, v in table.items()}

    def say(text):
        if text in known:
            return known[text]
        for old, new in PIECES[tag].items():
            text = text.replace(old, new)
        return text
    return say


def scenes(p, shoot):
    tag, today = p.tongue, p.today()
    words, android = SAMPLES[tag], isinstance(p, run.Android)
    day = lambda n: today + datetime.timedelta(n)
    at = lambda d, hour, minute=0: run.stamp(datetime.datetime.combine(d, datetime.time(hour, minute), p.zone).timestamp())
    buy = lambda n, amount: {'fact': {'kind': 'buy', 'at': str(day(n)), 'amount': amount}}
    first, cake, walk, teacher = words['today']
    days = {day(0): [(first, True), (cake, False, {'remind': at(day(1), 10)}), (walk, False), (teacher, False)],
            day(-1): [(text, True) for text in words['before']],
            day(-3): [(words['buy'][0], True, buy(-3, 130)), (words['other'], True)], day(-10): [(words['buy'][1], True, buy(-10, 240))],
            day(2): [(words['ahead'][0], False)], day(5): [(words['ahead'][1], False, {'fact': {'kind': 'visit', 'at': at(day(5), 14)}})]}
    # 月曆那張要看得到每天寫了幾則。只補過去的日子，全部已完成，開啟時才不會先問要不要帶到今天。
    for back in range(2, 40):
        rows = days.setdefault(day(-back), [])
        rows += [(text, True) for text in words['daily'][back % 5:][:(back * 3) % 4]]

    def pack(more=()):
        # 寫下的時間照模擬器的時區排成早上，一則比一則晚。
        return run.library({str(d): [(text, done, {'created': at(d, 8 + n // 3, 5 + 17 * (n % 3)), **(extra[0] if extra else {})}) for n, (text, done, *extra) in enumerate(rows[:len(rows) - len(more)] + list(more) if d == today else rows)]
                            for d, rows in days.items() if rows})

    raw = pack()

    def fresh(dark=False):
        # 放入乾淨的內容並打開提醒，記事下方才會寫「提醒」和時間，而不是「未啟用」。
        p.appearance(dark=dark)
        p.plant(raw)
        if android:
            p.adb('appops set ' + run.ID + ' SCHEDULE_EXACT_ALARM allow')
        run.alerts_on(p)
        if not android:
            # 若剛才被系統提示帶去設定再回來，左上角會留著「◂ 設定」。回一次桌面就會清掉。
            p.home()
            time.sleep(2)
            p.foreground()
        time.sleep(4)

    fresh()
    shoot('1-today')
    if words['ask']:
        if not p.chinese:
            # 不能直接輸入中文的平台，問句從一則私人記事複製。它頂替今天最後一則，後面露出的則數才和其他圖一樣。拍完就放回乾淨的內容。
            p.plant(pack([(words['ask'], False, {'priv': True})]))
        run.ask(p, words['ask'])
        p.wait('已購 2 筆')
    else:
        p.press('搜尋', exact=True)
        p.press('搜尋原文')
        p.type(words['find'])
        p.wait(words['buy'][1])
    p.hush()
    time.sleep(2)
    shoot('3-ask' if words['ask'] else '3-search')
    fresh()
    p.press('月曆')
    p.wait({'en-US': today.strftime('%b') + ' · '}.get(tag, '%d月 · ' % today.month))
    time.sleep(2)
    shoot('4-month')
    p.press('今天', exact=True)
    p.wait('已完成 1 / 4')
    p.menu('本機提醒')
    p.wait('已啟用', 60, exact=True)
    # 中文 Android 的時間欄位只寫「9:00」。旁邊的文字要分得出早晚，每次拍都順便核對。英文的欄位本來就有 AM、PM。
    if android and tag != 'en-US':
        p.wait('晚上 9:00')
    time.sleep(2)
    shoot('5-reminder')
    if android:
        p.press('完成', exact=True)
        p.press('完成', exact=True)
        p.press(cake)
        p.wait('記事內容')
        if tag != 'en-US':
            p.wait('上午 10:00')
        time.sleep(2)
        shoot('check-edit')
    fresh(dark=True)
    shoot('6-dark')
    fresh()
    for done in (2, 3, 4):
        # 還沒完成的勾選圈，名稱也是「完成」。
        p.press('完成', exact=True)
        p.wait('已完成 %d / 4' % done)
    p.wait('這一頁，都完成了')
    time.sleep(3)
    shoot('2-stamp')


def bars(p):
    """狀態列固定成乾淨的樣子，時間 9:41、電量與訊號滿格。只影響拋棄式模擬器。"""
    if isinstance(p, run.IOS):
        run.sh('xcrun', 'simctl', 'status_bar', p.sim, 'override', '--time', '9:41', '--dataNetwork', 'wifi', '--wifiMode', 'active', '--wifiBars', '3',
               '--cellularMode', 'active', '--cellularBars', '4', '--batteryState', 'discharging', '--batteryLevel', '100')
        return
    p.adb('settings put global sysui_demo_allowed 1')
    demo = 'am broadcast -a com.android.systemui.demo -e command '
    for step in ('enter', 'clock -e hhmm 0941', 'battery -e level 100 -e plugged false', 'network -e airplane hide -e wifi show -e level 4 -e fully true', 'network -e mobile show -e datatype none -e level 4 -e fully true', 'notifications -e visible false'):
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
    run.IOS.system = run.IOS.tongue
    phone = (run.Android if platform == 'android' else run.IOS)(out, proof)
    phone.say, phone.counted = speaker(phone.tongue), COUNTED.get(phone.tongue, phone.counted)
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
