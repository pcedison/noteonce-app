"""不需要 Mac。核對只會選到自己的模擬器，以及空間與記憶體的停止條件。"""
import contextlib
import importlib.util
import io
import types
import unittest
from pathlib import Path
from unittest import mock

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

    def test_opening_frames(self):
        def frame(ground, left=154, top=354, words=False, w=400, h=800):
            def at(x, y):
                if left is not None and left <= x < left + 92 and top <= y < top + 92:
                    return bytes((246, 249, 233) if left + 18 <= x < left + 74 and top + 13 <= y < top + 77 else (27, 69, 55))
                return bytes((22, 67, 49) if words and 464 <= y < 484 and 150 <= x < 250 and x % 4 < 2 else ground)
            return w, h, at

        pale, night, desk = (238, 243, 233), (21, 35, 32), (90, 120, 200)
        self.assertEqual(run.icon_at(frame(pale)), (154, 354))
        self.assertEqual(run.icon_at(frame(night)), (154, 354))
        self.assertIsNone(run.icon_at(frame(pale, None, words=True)))
        a, b = (154, 354), (154, 366)
        for places, wanted in (((a, a, a), False), ((None, a, (155, 354), None, None), False), ((a, a, b, b), True), ((a, a, None, a), True),
                               (((120, 300), (140, 330), a, a, None), False), ((None, None), False), ((a, b), False)):
            self.assertEqual(run.moved(places), wanted, places)

        class Fake:
            appearance = home = launch = wait = lambda self, *a, **k: None
            picture = lambda self: clock.append(1) or next(self.frames)

        def play(*frames, dark=False):
            phone, report = Fake(), {}
            clock.clear()
            phone.frames = iter(frames + frames[-1:] * 12)
            sides = run.opening(phone, report, dark)
            return sides, report, [name for name, _ in shown]

        clock, shown = [], []
        page = frame((238, 245, 233), None)
        with mock.patch.object(run, 'time', types.SimpleNamespace(time=lambda: len(clock), sleep=lambda _: None)), \
                mock.patch.object(run, 'thumbnail', lambda p, name, shot: shown.append((name, shot))), contextlib.redirect_stdout(io.StringIO()):
            sides, report, names = play(frame(desk, None), frame(desk, None), frame(pale), frame(pale), frame(pale, words=True), page)
            self.assertEqual((len(sides), names), (10, ['opening-light-1', 'opening-light-2', 'opening-light-3']))
            self.assertTrue(report['淺色啟動圖示位置'].startswith('154,354 154,354 154,354 - '))
            shown.clear()
            self.assertEqual(play(frame(night), frame(night), dark=True)[0][0], night)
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


if __name__ == '__main__':
    unittest.main()
