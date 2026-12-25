"""不需要 Mac。核對只會選到自己的模擬器、iPad 上的座標換算，以及空間與記憶體的停止條件。"""
import importlib.util
import unittest
from pathlib import Path

here = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, here / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


run, local = load('run'), load('local')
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

    def test_limits(self):
        self.assertIsNone(local.verdict(15, 1, local.START))
        self.assertIn('空間', local.verdict(14.9, 1, local.START))
        self.assertIn('綠燈', local.verdict(30, 2, local.START))
        self.assertEqual((local.START, local.PAUSE, local.STOP), (15, 12, 10))


def fake(kind, left=0):
    """沒有模擬器的 IOS。iPad 的截圖是 1640×2360，App 視窗寬 1327，視窗外是深色底圖。"""
    phone, pad = object.__new__(run.IOS), kind == 'iPad'
    phone.pad, phone.info, phone.screen = pad, {}, (820, 1180) if pad else (402, 874)
    paper, back = (238, 243, 233), (15, 36, 90)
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
        for left in (0, 157, 313):
            phone = fake('iPad', left)
            phone.tap(328, 53)
            x, y = phone.asked[-1]['x'], phone.asked[-1]['y']
            self.assertAlmostEqual(x, left / 2 + 328 * 1180 / 667, delta=3)
            self.assertAlmostEqual(y, 53 * 1180 / 667, delta=.1)

    def test_no_window_is_an_error_not_a_guess(self):
        self.assertLess(run.window_left(1640, 2360, lambda x, y: (15, 36, 90), (375, 667))[1], .5)

    def test_the_status_bar_colour_is_read_inside_the_window(self):
        for left in (157, 313):
            self.assertEqual(fake('iPad', left).pixel(), (238, 243, 233))

    def test_iphone_is_untouched(self):
        phone = fake('iPhone')
        phone.tap(328, 53)
        phone.drag(1, 2, 3, 4)
        self.assertEqual(phone.asked, [dict(do='tap', x=328, y=53), dict(do='drag', x=1, y=2, to_x=3, to_y=4)])
        phone.pixel()
        self.assertEqual(phone.looked, [(12, 200)])

    def test_only_a_covered_ipad_app_is_read_from_the_picture(self):
        bare = {'nodes': [['noteonce', '', 0, 0, 375, 667], ['取消', '', 16, 60, 44, 44]]}
        for kind, wanted in (('iPad', ['Browse']), ('iPhone', ['noteonce', '取消'])):
            phone = fake(kind)
            phone.ask, phone.read = lambda **m: bare, lambda: [run.Node('Browse', '', 250, 600, 50, 20)]
            self.assertEqual([n.label for n in phone.nodes()], wanted)
        phone = fake('iPad')
        phone.ask = lambda **m: {'nodes': bare['nodes'] + [['設定', '', 300, 40, 50, 20], ['搜尋', '', 250, 40, 50, 20]]}
        self.assertEqual(len(phone.nodes()), 4)


if __name__ == '__main__':
    unittest.main()
