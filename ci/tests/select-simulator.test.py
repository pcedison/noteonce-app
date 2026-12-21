#!/usr/bin/env python3
"""Synthetic simctl JSON fixtures only; never invoke Xcode or a simulator."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SELECTOR = pathlib.Path(__file__).resolve().parents[1] / "select-simulator.py"
UDIDS = [f"00000000-0000-4000-8000-{n:012d}" for n in range(1, 8)]


def runtime(version, available=True):
    return {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-" + version.replace(".", "-"),
            "version": version, "isAvailable": available}


def phone(udid, available=True):
    return {"name": "iPhone SYNTHETIC_PRIVATE_SENTINEL", "udid": udid,
            "deviceTypeIdentifier": "com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro",
            "isAvailable": available, "dataPath": "/PRIVATE_PATH_SENTINEL"}


class SimulatorSelectionTests(unittest.TestCase):
    def invoke(self, versions, *, sdk="26.5", mutate=None, success=True):
        runtimes = {"runtimes": [runtime(v) for v in versions]}
        devices = {"devices": {r["identifier"]: [phone(UDIDS[i])]
                               for i, r in enumerate(runtimes["runtimes"])}}
        if mutate:
            mutate(devices, runtimes)
        with tempfile.TemporaryDirectory(prefix="noteonce-selector-") as directory:
            folder = pathlib.Path(directory)
            for name, value in [("devices", devices), ("runtimes", runtimes)]:
                (folder / (name + ".json")).write_text(json.dumps(value))
            output = folder / "selected-udid"
            result = subprocess.run([sys.executable, str(SELECTOR),
                                     "--devices", str(folder / "devices.json"),
                                     "--runtimes", str(folder / "runtimes.json"),
                                     "--sdk-version", sdk, "--os-version", "26.4.1",
                                     "--selection-output", str(output)],
                                    capture_output=True, text=True, timeout=5)
            if success:
                self.assertEqual(result.returncode, 0, result.stderr)
            else:
                self.assertNotEqual(result.returncode, 0)
            self.assertTrue(result.stdout.strip(), "selector must report a safe inventory even when selection fails")
            report = json.loads(result.stdout)
            self.assertNotIn("PRIVATE", result.stdout + result.stderr)
            self.assertEqual(report["hostOSVersion"], [26, 4, 1])
            if success:
                self.assertEqual(output.read_text().strip(), report["selected"]["udid"])
            else:
                self.assertFalse(output.exists())
            return report

    def test_numeric_minor_sort_26_10_beats_26_9(self):
        report = self.invoke(["26.9", "26.10"])
        self.assertEqual(report["selected"]["runtimeVersion"], [26, 10, 0])
        self.assertEqual(report["reason"], "latest-available-sdk-mismatch")
        self.assertFalse(report["selected"]["sdkMatch"])

    def test_numeric_patch_sort(self):
        report = self.invoke(["26.5.2", "26.5.12", "26.5.9"])
        self.assertEqual(report["selected"]["runtimeVersion"], [26, 5, 12])

    def test_runtime_identifier_can_omit_patch_but_version_controls_sort(self):
        def mutate(devices, runtimes):
            old = runtimes["runtimes"][0]["identifier"]
            new = "com.apple.CoreSimulator.SimRuntime.iOS-26-5"
            runtimes["runtimes"][0]["identifier"] = new
            devices["devices"][new] = devices["devices"].pop(old)
        report = self.invoke(["26.5.12"], mutate=mutate)
        self.assertEqual(report["selected"]["runtimeVersion"], [26, 5, 12])

    def test_matching_sdk_major_minor_preferred_over_newer_runtime(self):
        report = self.invoke(["26.4.1", "27.0", "26.5.1"])
        self.assertEqual(report["selected"]["runtimeVersion"], [26, 5, 1])
        self.assertEqual(report["reason"], "sdk-major-minor-match")
        self.assertTrue(report["selected"]["sdkMatch"])

    def test_unavailable_runtime_and_device_are_excluded(self):
        def mutate(devices, runtimes):
            runtimes["runtimes"][2]["isAvailable"] = False
            devices["devices"][runtimes["runtimes"][1]["identifier"]][0]["isAvailable"] = False
        report = self.invoke(["26.3", "26.5", "26.6"], mutate=mutate)
        self.assertEqual(report["selected"]["runtimeVersion"], [26, 3, 0])
        self.assertEqual(len(report["runtimes"]), 3)

    def test_invalid_version_and_identifier_and_udid_are_excluded(self):
        def mutate(devices, runtimes):
            runtimes["runtimes"][1]["version"] = "26.10 PRIVATE"
            runtimes["runtimes"][2]["identifier"] = "com.apple.CoreSimulator.SimRuntime.iOS-26-7"
            devices["devices"][runtimes["runtimes"][3]["identifier"]][0]["udid"] = "PRIVATE_INVALID_UDID"
        report = self.invoke(["26.2", "26.10", "26.9", "26.8"], mutate=mutate)
        self.assertEqual(report["selected"]["runtimeVersion"], [26, 2, 0])
        self.assertGreaterEqual(report["invalidRuntimeCount"], 2)
        self.assertGreaterEqual(report["invalidDeviceCount"], 1)

    def test_available_must_be_boolean_true(self):
        def mutate(devices, runtimes):
            runtimes["runtimes"][1]["isAvailable"] = "true"
            devices["devices"][runtimes["runtimes"][2]["identifier"]][0]["isAvailable"] = 1
        report = self.invoke(["26.1", "26.5", "26.6"], mutate=mutate)
        self.assertEqual(report["selected"]["runtimeVersion"], [26, 1, 0])

    def test_below_ios_26_is_not_selected(self):
        report = self.invoke(["18.7", "25.9"], success=False)
        self.assertIsNone(report["selected"])
        self.assertEqual(report["reason"], "no-available-ios26-iphone")

    def test_no_phone(self):
        def mutate(devices, runtimes):
            devices["devices"][runtimes["runtimes"][0]["identifier"]][0]["deviceTypeIdentifier"] = "com.apple.CoreSimulator.SimDeviceType.iPad-Pro"
        report = self.invoke(["26.5"], mutate=mutate, success=False)
        self.assertIsNone(report["selected"])

    def test_missing_runtime_metadata_cannot_select_device(self):
        def mutate(devices, runtimes):
            runtimes["runtimes"] = []
        report = self.invoke(["26.5"], mutate=mutate, success=False)
        self.assertIsNone(report["selected"])

    def test_device_tie_is_deterministic(self):
        def mutate(devices, runtimes):
            devices["devices"][runtimes["runtimes"][0]["identifier"]] = [phone(UDIDS[2]), phone(UDIDS[0])]
        report = self.invoke(["26.5"], mutate=mutate)
        self.assertEqual(report["selected"]["udid"], UDIDS[0])

    def test_inventory_is_closed_and_does_not_echo_arbitrary_metadata(self):
        report = self.invoke(["26.5"])
        self.assertEqual(set(report), {"event", "hostOSVersion", "sdkVersion", "runtimes", "devices",
                                      "invalidRuntimeCount", "invalidDeviceCount", "selected", "reason"})
        self.assertEqual(report["event"], "simulator-selection")
        self.assertEqual(report["sdkVersion"], [26, 5, 0])
        self.assertEqual(set(report["runtimes"][0]), {"version", "available"})
        self.assertEqual(set(report["devices"][0]), {"udid", "runtimeVersion", "available"})

    def test_invalid_sdk_fails_closed_with_safe_reason(self):
        report = self.invoke(["26.5"], sdk="26.PRIVATE", success=False)
        self.assertIsNone(report["selected"])
        self.assertEqual(report["reason"], "invalid-version-input")


if __name__ == "__main__":
    unittest.main()
