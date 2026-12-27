"""不需要 Mac。核對只會選到自己的模擬器、iPad 上的座標換算，以及空間與記憶體的停止條件。"""
import contextlib
import importlib.util
import io
import re
import types
import unittest
from pathlib import Path
from unittest import mock

here = Path(__file__).resolve().parent
product = here.parents[1] / 'R1-05'


def load(name, folder=here):
    spec = importlib.util.spec_from_file_location(name, folder / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run, local, brand = load('run'), load('local'), load('brand', product / 'core')
# 開場與記事頁的淺色與深色底。test_the_grounds_are_the_ones_in_the_app 會對著 App 核對。
PALE, NIGHT = (237, 242, 252), (12, 17, 39)


def look(mode, name):
    """記事頁實際的顏色。同一個顏色寫了幾次時，後面的才算數。"""
    rules = re.findall(r'\[data-theme=%s\]\[data-note-theme=green\]\{(.*?)\}' % mode, (product / 'index.html').read_text())
    return tuple(bytes.fromhex(re.findall(r'(?:^|;)--%s:#(\w{6})' % name, ';'.join(rules))[-1]))


MINE, OTHER = 'AAAAAAAA-0000-0000-0000-000000000001', 'BBBBBBBB-0000-0000-0000-000000000002'
PS = f"""
  100     1 launchd_sim /Users/x/Library/Developer/CoreSimulator/Devices/{MINE}/data/var/run/launchd_bootstrap.plist
  200     1 launchd_sim /Users/x/Library/Developer/CoreSimulator/Devices/{OTHER}/data/var/run/launchd_bootstrap.plist
  101   100 /Users/x/Library/Developer/CoreSimulator/Devices/{MINE}/data/Containers/Bundle/Application/C1/App.app/App
  102   100 /Library/Developer/CoreSimulator/Volumes/iOS/RuntimeRoot/com.apple.WebKit.Networking.xpc/com.apple.WebKit.Networking
  201   200 /Library/Developer/CoreSimulator/Volumes/iOS/RuntimeRoot/com.apple.WebKit.Networking.xpc/com.apple.WebKit.Networking
  300     1 /System/Library/Frameworks/WebKit.framework/com.apple.WebKit.WebContent.xpc/com.apple.WebKit.WebContent
"""


class Scope(unittest.TestCase):
    def test_only_the_dedicated_simulator_is_targeted(self):
        self.assertEqual(run.sim_children(PS, MINE, 'com.apple.WebKit'), [102])
        self.assertEqual(run.sim_children(PS, MINE, 'C1/App.app/'), [101])

    def test_an_unknown_simulator_targets_nothing(self):
        self.assertEqual(run.sim_children(PS, 'CCCCCCCC', 'com.apple.WebKit'), [])

    def test_evidence_hides_ids_and_home(self):
        self.assertEqual(run.clean(str(Path.home()) + '/x ' + MINE), '~/x <id>')

    def test_the_grounds_are_the_ones_in_the_app(self):
        self.assertEqual(run.GROUNDS, (PALE, NIGHT))
        cover, dark = (re.search(r"\n %s:\{.*?backgroundColor:'#(\w{6})'" % name, (product / 'NoteOnce-Expo-R105/src/opening.js').read_text())[1] for name in ('cover', 'night'))
        self.assertEqual((bytes.fromhex(cover), bytes.fromhex(dark)), (bytes(PALE), bytes(NIGHT)))
        self.assertEqual(look('dark', 'bg'), NIGHT)
        self.assertIn('--bg:#%s;' % bytes(PALE).hex().upper(), (product / 'index.html').read_text())
        self.assertEqual(run.TICK, look('light', 'accent'))

    def test_the_icon_edge_stands_out_from_both_grounds(self):
        # 找圖示時每個顏色容許差到 14。圖示邊緣和底色至少要有一個顏色差 15 以上，兩種截圖都一樣。
        apart = lambda a, b: max(abs(x - y) for x, y in zip(a, b))
        for shot, grounds in enumerate((run.GROUNDS, [brand.wide(g) for g in run.GROUNDS])):
            for side, edges in run.ICON.items():
                for ground in grounds:
                    for edge in edges:
                        self.assertGreaterEqual(apart(ground, edge), 15, (shot, side, ground, edge))
                # 圖示自己的顏色要認得出來。
                self.assertLess(apart(brand.wide(edges[0]) if shot else edges[0], edges[shot]), 2)

    def test_opening_frames(self):
        def frame(ground, left=154, top=354, words=False, w=400, h=800, shot=0, icon=None):
            # 圖示的底是由上到下的漸層。shot 是截圖的樣子，0 是一般，1 是 iPhone 的廣色域。
            upper, middle = icon or (run.ICON['top'][shot], run.ICON['left'][shot])

            def at(x, y):
                if left is not None and left <= x < left + 92 and top <= y < top + 92:
                    down = (y - top - 5) / 41
                    return bytes((246, 249, 233) if left + 18 <= x < left + 74 and top + 13 <= y < top + 77 else [max(0, round(a + (b - a) * down)) for a, b in zip(upper, middle)])
                return bytes((26, 42, 99) if words and 464 <= y < 484 and 150 <= x < 250 and x % 4 < 2 else ground)
            return w, h, at

        pale, night, desk = PALE, NIGHT, (90, 120, 200)
        self.assertEqual(run.icon_at(frame(pale)), (154, 354))
        self.assertEqual(run.icon_at(frame(night)), (154, 354))
        for ground in map(brand.wide, run.GROUNDS):
            self.assertEqual(run.icon_at(frame(ground, shot=1)), (154, 354))
        # 換了標誌卻沒有換到安裝包時，舊的深綠圖示不能算數。
        self.assertIsNone(run.icon_at(frame(pale, icon=((28, 70, 56), (27, 69, 55)))))
        self.assertIsNone(run.icon_at(frame(pale, None, words=True)))
        # 深色記事卡片和圖示左緣幾乎同色。整片都是卡片時不能當成圖示。
        for card in (look('dark', 'surface'), brand.wide(look('dark', 'surface'))):
            self.assertIsNone(run.icon_at(frame(card, None)))
        a, b = (154, 354), (154, 366)
        for places, wanted in (((a, a, a), False), ((None, a, (155, 354), None, None), False), ((a, a, b, b), True), ((a, a, None, a), True),
                               (((120, 300), (140, 330), a, a, None), False), ((None, None), False), ((a, b), False)):
            self.assertEqual(run.moved(places), wanted, places)

        class Fake:
            appearance = home = launch = stop = wait = lambda self, *a, **k: None
            picture = lambda self: clock.append(1) or next(self.frames)

        def play(*frames, dark=False):
            phone, report = Fake(), {}
            clock.clear()
            phone.frames = iter(frames + frames[-1:] * 90)
            sides = run.opening(phone, report, dark)
            return sides, report, [name for name, _ in shown]

        clock, shown = [], []
        page = frame(pale, None)
        with mock.patch.object(run, 'time', types.SimpleNamespace(time=lambda: len(clock), sleep=lambda _: None)), \
                mock.patch.object(run, 'thumbnail', lambda p, name, shot: shown.append((name, shot))), contextlib.redirect_stdout(io.StringIO()):
            sides, report, names = play(frame(desk, None), frame(desk, None), frame(pale), frame(pale), frame(pale, words=True), page)
            self.assertEqual((len(sides), names), (10, ['opening-light-1', 'opening-light-2', 'opening-light-3']))
            self.assertTrue(report['淺色啟動圖示位置'].startswith('154,354 154,354 154,354 - '))
            shown.clear()
            self.assertEqual(play(frame(night), frame(night), dark=True)[0][0], night)
            # 第一次啟動只拍到記事頁，重開後拍到圖示就算數。
            self.assertIn('154,354', play(*[page] * 11, frame(pale), frame(pale), page)[1]['淺色啟動圖示位置'])
            with self.assertRaisesRegex(AssertionError, '閃了'):
                play(frame(night), frame(night), frame(pale), frame(night), dark=True)
            for frames, wrong in (((frame(pale), frame((255, 255, 255), None), page), '全白或全黑'), ((frame(pale), frame((0, 0, 0), None), page), '全白或全黑'),
                                  ((page,), '沒有拍到圖示'), ((frame(desk, None),), '沒有拍到啟動畫面'),
                                  ((frame(pale), frame(pale), frame(pale, top=366), page), '移動或消失')):
                with self.assertRaisesRegex(AssertionError, wrong):
                    play(*frames)

    def test_limits(self):
        self.assertIsNone(local.verdict(15, 1, local.START))
        self.assertIn('空間', local.verdict(14.9, 1, local.START))
        self.assertIn('綠燈', local.verdict(30, 2, local.START))
        self.assertEqual((local.START, local.PAUSE, local.STOP), (15, 12, 10))


def fake(kind, left=0, paper=PALE):
    """沒有模擬器的 IOS。iPad 的截圖是 1640×2360，App 視窗寬 1327，視窗外是深色底圖。"""
    phone, pad = object.__new__(run.IOS), kind == 'iPad'
    phone.pad, phone.info, phone.screen = pad, {}, (820, 1180) if pad else (402, 874)
    back = (15, 36, 90)
    phone.asked, phone.looked = [], []
    phone.ask = lambda **m: phone.asked.append(m) or {}

    def picture():
        def at(x, y):
            phone.looked.append((x, y))
            return paper if not pad or left <= x < left + 1327 else back
        return (1640, 2360, at) if pad else (1206, 2622, at)
    phone.picture = picture
    return phone


class Pad(unittest.TestCase):
    def test_the_window_is_found_wherever_it_sits(self):
        for left, paper in ((0, PALE), (157, PALE), (313, PALE), (0, NIGHT), (157, NIGHT), (313, NIGHT)):
            phone = fake('iPad', left, paper)
            phone.tap(328, 53)
            x, y = phone.asked[-1]['x'], phone.asked[-1]['y']
            self.assertAlmostEqual(x, left / 2 + 328 * 1180 / 667, delta=3)
            self.assertAlmostEqual(y, 53 * 1180 / 667, delta=.1)

    def test_a_slow_host_still_gets_enough_tries(self):
        clock = iter(range(0, 100000, 60))
        with mock.patch.object(run.time, 'time', lambda: next(clock)):
            self.assertAlmostEqual(fake('iPad', 157).measure(), 78.5, delta=3)

    def test_words_read_from_the_picture_are_tapped_where_they_were_seen(self):
        phone = fake('iPad', 313)
        phone.sim, phone.eye = 'x', 'read'
        # 螢幕上 (700, 1080) 附近的「瀏覽」，以及有空格的「我的 iPad」。
        shown = '0.829\t0.907\t0.05\t0.017\t瀏覽\n0.5\t0.1\t0.1\t0.02\t我的 iPad\n'
        with mock.patch.object(run, 'sh', lambda *a, **k: shown), mock.patch.dict(run.os.environ, RUNNER_TEMP='/tmp'), contextlib.redirect_stdout(io.StringIO()):
            tab, title = phone.read()
        self.assertEqual((tab.label, title.label), ('瀏覽', '我的iPad'))
        phone.tap(*tab.center)
        self.assertAlmostEqual(phone.asked[-1]['x'], (.829 + .025) * 820, delta=.1)
        self.assertAlmostEqual(phone.asked[-1]['y'], (.907 + .0085) * 1180, delta=.1)

    def test_typing_waits_for_the_keyboard_to_settle(self):
        phone, tops = fake('iPad', 157), [None, 600, 480, 430, 430]
        phone.keyboard = lambda: phone.asked.append(dict(do='keys')) or tops.pop(0)
        with mock.patch.object(run.time, 'sleep'):
            phone.type('HI')
        self.assertEqual(([m['do'] for m in phone.asked], tops), (['keys'] * 5 + ['type'], []))

    def test_a_chosen_file_is_not_looked_for_again(self):
        # 選檔畫面收起要一段時間，之後是 App 的預覽。只能點一次檔案，等待時也不能做文字辨識。
        phone, clock = fake('iPad', 157), iter(range(0, 1000, 4))
        cover = [['noteonce', '', 0, 0, 375, 667], ['取消', '', 16, 60, 44, 44]]
        frames = [cover, cover, [['noteonce', '', 0, 0, 375, 667]], cover[:1] + [['確認還原', '', 10, 100 + n, 100, 20] for n in range(5)]]
        phone.ask, phone.browse, phone.read = lambda **m: {'nodes': frames.pop(0)}, mock.Mock(), mock.Mock()
        with mock.patch.object(run.time, 'time', lambda: next(clock)), mock.patch.object(run.time, 'sleep'):
            phone.choose_file('noteonce-x.json')
        self.assertEqual((phone.browse.call_count, phone.read.call_count, frames), (1, 0, []))

    def test_a_file_that_never_opens_is_a_failure(self):
        phone, clock = fake('iPad', 157), iter(range(0, 10000, 4))
        phone.ask = lambda **m: {'nodes': [['noteonce', '', 0, 0, 375, 667], ['取消', '', 16, 60, 44, 44]]}
        phone.browse = mock.Mock()
        with mock.patch.object(run.time, 'time', lambda: next(clock)), mock.patch.object(run.time, 'sleep'), contextlib.redirect_stdout(io.StringIO()):
            self.assertRaises(AssertionError, phone.choose_file, 'noteonce-x.json')
        self.assertEqual(phone.browse.call_count, 3)

    def test_a_missing_focus_is_not_repaired(self):
        phone, clock = fake('iPad', 157), iter(range(0, 1000, 4))
        phone.keyboard = lambda: None
        with mock.patch.object(run.time, 'time', lambda: next(clock)), mock.patch.object(run.time, 'sleep'):
            phone.type('HI')
        self.assertEqual([m['do'] for m in phone.asked], ['type'])

    def test_no_window_is_an_error_not_a_guess(self):
        self.assertLess(run.window_left(1640, 2360, lambda x, y: (15, 36, 90), (375, 667))[1], .5)

    def test_the_status_bar_colour_is_read_inside_the_window(self):
        for left in (157, 313):
            for paper in run.GROUNDS:
                self.assertEqual(fake('iPad', left, paper).pixel(), paper)

    def test_iphone_is_untouched(self):
        phone = fake('iPhone')
        phone.tap(328, 53)
        phone.drag(1, 2, 3, 4)
        phone.type('HI')
        self.assertEqual(phone.asked, [dict(do='tap', x=328, y=53), dict(do='drag', x=1, y=2, to_x=3, to_y=4), dict(do='type', text='HI')])
        phone.pixel()
        self.assertEqual(phone.looked, [(12, 200)])

    def test_only_a_covered_app_is_read_from_the_picture(self):
        # iOS 27 起 iPhone 的選檔畫面也讀不到項目，和 iPad 相同。
        bare = {'nodes': [['noteonce', '', 0, 0, 375, 667], ['取消', '', 16, 60, 44, 44]]}
        for kind in ('iPad', 'iPhone'):
            phone = fake(kind)
            phone.ask, phone.read = lambda **m: bare, lambda: [run.Node('Browse', '', 250, 600, 50, 20)]
            self.assertEqual([n.label for n in phone.nodes()], ['Browse'])
            phone.ask = lambda **m: {'nodes': bare['nodes'] + [['設定', '', 300, 40, 50, 20], ['搜尋', '', 250, 40, 50, 20]]}
            self.assertEqual(len(phone.nodes()), 4)

    def test_the_ipad_window_size_comes_from_the_app(self):
        # 舊系統是 375×667 再放大，iPadOS 27 是 410×1180。讀不到外框時先用舊的，不記住。
        phone = fake('iPad')
        phone.frame, phone.info = None, {}
        phone.ask = lambda **m: {'nodes': []}
        self.assertEqual(phone.size, (375, 667))
        phone.ask = lambda **m: {'nodes': [['noteonce', '', 0, 0, 410, 1180], ['noteonce', '', 0, 32, 410, 1128]]}
        self.assertEqual(phone.size, (410, 1180))

    def test_the_fold_phone_is_photographed_on_the_screen_in_use(self):
        two = 'Cannot choose between 2 displays. Specify one with --display:\n    --display=3  LCD-1 (primary-1) 2007x2853\n    --display=1  LCD (primary) 1398x2034\nInvalid argument\n'
        self.assertEqual(run.display(two, 382, 556), '1')
        self.assertEqual(run.display(two, 669, 951), '3')
        self.assertIsNone(run.display('Timeout waiting for screen surfaces', 382, 556))

    def test_named_pictures_still_reach_the_evidence_folder(self):
        # 測試項目用 snap 留下有名字的截圖。各平台只能改怎麼拍，不能蓋掉它。
        self.assertNotIn('snap', vars(run.IOS))
        self.assertNotIn('snap', vars(run.Android))


if __name__ == '__main__':
    unittest.main()
