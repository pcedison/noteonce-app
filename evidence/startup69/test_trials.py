"""Synthetic trace checks, not device results."""
import unittest
from verify_trials import validate


class Trace(unittest.TestCase):
    def setUp(self):
        self.cold = dict(kind='cold', bootStable=True, foregroundBefore=False,
                         pidBefore=None, pidAfter=11, baseline='0'*64, after='0'*64,
                         launchReturn=50, homeVisible=400, tapStart=410, tapEnd=450,
                         settingsVisibleAt=700, settingsVisible=True, homeVerified=True)
        self.warm = dict(self.cold, kind='warm', pidBefore=11)

    def test_offsets(self):
        rows = validate([self.cold, self.warm])
        self.assertEqual(rows[1]['interactionUpperBoundMs'], 700)
        self.assertEqual(rows[1]['inputCommandMs'], 40)

    def test_reject_misclassified_or_incomplete_trials(self):
        for patch in [dict(bootStable=False), dict(pidAfter=12), dict(foregroundBefore=True),
                      dict(after='1'*64), dict(settingsVisible=False), dict(homeVerified=False),
                      dict(tapEnd=390), dict(settingsVisibleAt=-1)]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                validate([self.cold, dict(self.warm, **patch)])
        with self.assertRaises(ValueError):
            validate([self.cold])


if __name__ == '__main__':
    unittest.main()
