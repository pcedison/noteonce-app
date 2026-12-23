"""不需要 Mac。核對只會選到自己的模擬器，以及空間與記憶體的停止條件。"""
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


if __name__ == '__main__':
    unittest.main()
