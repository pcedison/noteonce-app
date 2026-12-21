#!/usr/bin/env python3
"""No model, Swift build, or simulator: synthetic child-process output only."""
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

RUNNER = pathlib.Path(__file__).resolve().parents[1] / "apple-model-probe" / "ci-run.py"


def environment(state="available"):
    return {"event": "environment", "availability": state, "osVersion": [26, 7, 3],
            "supportsZhHantTW": True, "supportsEnUS": True}


def success(stage, index=0):
    if stage == "plain":
        return {"event": "success", "stage": "plain", "elapsedMs": 1, "responseNonempty": True,
                "responseMatchesExpected": True, "responseUtf16Count": 2}
    return {"event": "success", "stage": "typed", "sampleIndex": index, "elapsedMs": 1,
            "jsonValid": True, "intentMatchesExpected": True, "topicMatchesExpected": True,
            "topicUtf16Count": 2, "topicEqualsWholeQuestion": False,
            "topicEqualsExpectedPlusNoteFraming": False, "topicEqualsExpectedPlusAppointment": False,
            "topicContainsExpected": True, "questionContainsTopic": True}


def output(records):
    return "".join(json.dumps(record) + "\n" for record in records)


class AppleHostProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not RUNNER.is_file():
            cls.runner = None
            return
        spec = importlib.util.spec_from_file_location("noteonce_ci_host_probe", RUNNER)
        cls.runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.runner)

    def setUp(self):
        self.assertIsNotNone(self.runner, "CI-only safe host runner is not implemented")

    def compare(self, plain=None, typed=None, *, timeout_mode=None):
        plain = output([environment(), success("plain")]) if plain is None else plain
        typed = output([environment()] + [success("typed", i) for i in range(3)]) if typed is None else typed
        with tempfile.TemporaryDirectory(prefix="noteonce-ci-host-fixture-") as directory:
            calls = pathlib.Path(directory) / "calls"
            code = "import json,pathlib,sys,time\n"
            code += f"pathlib.Path({str(calls)!r}).open('a').write(sys.argv[1]+'\\n')\n"
            code += "sys.stderr.write('PRIVATE_STDERR_SENTINEL')\n"
            code += f"data=json.loads({json.dumps({'ci-plain':plain,'ci-envelope':typed})!r})\n"
            code += "sys.stdout.write(data[sys.argv[1]])\n"
            code += "sys.stdout.flush(); sys.stderr.flush()\n"
            code += f"time.sleep(30) if sys.argv[1]=={timeout_mode!r} else None\n"
            records, passed = self.runner.run_comparison([sys.executable, "-c", code], "26.5", "26.7.3",
                                                          timeout=0.2 if timeout_mode else 3)
            self.assertEqual(calls.read_text().splitlines(), ["ci-plain", "ci-envelope"], "exactly two processes, no retries")
            self.assertNotIn("PRIVATE", json.dumps(records))
            return records, passed

    def test_exactly_one_plain_and_one_three_sample_typed_process(self):
        records, passed = self.compare()
        self.assertTrue(passed)
        results = [x for x in records if x["event"] == "success"]
        self.assertEqual(len(results), 4)
        meta = next(x for x in records if x["event"] == "host-toolchain")
        self.assertEqual(meta["hostSDKVersion"], [26, 5, 0])
        self.assertEqual(meta["hostOSVersion"], [26, 7, 3])

    def test_stdout_and_stderr_are_not_forwarded(self):
        plain = "PRIVATE_STDOUT_SENTINEL\n" + output([environment(), success("plain")])
        records, passed = self.compare(plain=plain)
        self.assertFalse(passed)
        report = next(x for x in records if x["event"] == "process" and x["stage"] == "plain")
        self.assertEqual(report["rejectedLineCount"], 1)
        self.assertGreater(report["stderrByteCount"], 0)

    def test_arbitrary_environment_fields_are_rejected(self):
        value = environment()
        value["preferredLanguages"] = ["PRIVATE_LANGUAGE_SENTINEL"]
        records, passed = self.compare(plain=output([value, success("plain")]))
        self.assertFalse(passed)
        self.assertEqual(self.summary(records, "plain")["status"], "invalid-output")

    def test_availability_absent_is_not_generation_success(self):
        records, passed = self.compare(plain=output([success("plain")]))
        self.assertFalse(passed)
        summary = self.summary(records, "plain")
        self.assertFalse(summary["availabilityObserved"])
        self.assertEqual(summary["status"], "invalid-output")

    def test_unavailable_records_skip_with_zero_generations(self):
        skipped = output([environment("modelNotReady"), {"event":"skipped", "reason":"modelUnavailable"}])
        records, passed = self.compare(plain=skipped, typed=skipped)
        self.assertFalse(passed)
        for stage in ("plain", "typed"):
            summary = self.summary(records, stage)
            self.assertEqual(summary["status"], "unavailable")
            self.assertEqual(summary["generated"], 0)

    def test_unknown_availability_text_is_never_forwarded(self):
        records, passed = self.compare(plain=output([environment("PRIVATE_REASON_SENTINEL")]))
        self.assertFalse(passed)
        self.assertEqual(self.summary(records, "plain")["status"], "invalid-output")

    def test_unsupported_locale_cannot_claim_generation_success(self):
        for stage, flag in [("plain", "supportsEnUS"), ("typed", "supportsZhHantTW")]:
            with self.subTest(stage=stage):
                value = environment()
                value[flag] = False
                results = [success("plain")] if stage == "plain" else [success("typed", i) for i in range(3)]
                records, passed = self.compare(**{stage:output([value]+results)})
                self.assertFalse(passed)
                self.assertEqual(self.summary(records, stage)["status"], "invalid-output")
                self.assertEqual(len([x for x in records if x["event"] == "success" and x["stage"] == stage]), len(results))

    def test_timeout_is_bounded_and_does_not_retry(self):
        records, passed = self.compare(timeout_mode="ci-plain")
        self.assertFalse(passed)
        self.assertEqual(self.summary(records, "plain")["status"], "timeout")
        self.assertTrue(self.summary(records, "plain")["availabilityObserved"])
        self.assertEqual(self.summary(records, "plain")["generated"], 1, "retain validated partial stdout without treating timeout as success")
        self.assertEqual(self.summary(records, "typed")["status"], "exact-match")
        process = next(x for x in records if x["event"] == "process" and x["stage"] == "plain")
        self.assertTrue(process["timedOut"])

    def test_complete_six_node_error_chain_is_retained(self):
        chain = [{"domain":"invalid.noteonce.synthetic", "code":-1026-i, "depth":i,
                  "path":"root"+".underlying"*i} for i in range(6)]
        failure = {"event":"failure", "stage":"typed-0", "diagnostics":{"errors":chain,"truncated":False}}
        records, passed = self.compare(typed=output([environment(), failure, success("typed",1), success("typed",2)]))
        self.assertFalse(passed)
        retained = next(x for x in records if x["event"] == "failure")
        self.assertEqual(retained["diagnostics"]["errors"], chain)
        self.assertFalse(retained["diagnostics"]["truncated"])
        self.assertEqual(self.summary(records,"typed")["status"], "generation-failure")

    def test_error_description_and_userinfo_cannot_escape(self):
        failure = {"event":"failure", "stage":"plain", "diagnostics":{
            "errors":[{"domain":"invalid.synthetic","code":-1,"depth":0,"path":"root"}],
            "truncated":False,"localizedDescription":"PRIVATE_ERROR_SENTINEL"}}
        records, passed = self.compare(plain=output([environment(), failure]))
        self.assertFalse(passed)
        self.assertFalse(any(x["event"]=="failure" for x in records))

    def test_extra_generation_or_duplicate_sample_is_invalid(self):
        for samples in [[success("typed",i) for i in (0,1,2,2)], [success("typed",i) for i in (0,0,2)]]:
            with self.subTest(count=len(samples)):
                records, passed = self.compare(typed=output([environment()]+samples))
                self.assertFalse(passed)
                self.assertEqual(self.summary(records,"typed")["status"], "invalid-output")

    def test_mismatch_stays_diagnostic_not_app_success(self):
        samples=[success("typed",i) for i in range(3)]
        samples[1]["topicMatchesExpected"]=False
        records, passed = self.compare(typed=output([environment()]+samples))
        self.assertFalse(passed)
        self.assertEqual(self.summary(records,"typed")["status"], "exact-mismatch")
        self.assertEqual(self.summary(records,"typed")["topicMatches"], 2)

    def test_invalid_sdk_does_not_start_children(self):
        with self.assertRaises(ValueError):
            self.runner.run_comparison(["MUST_NOT_EXECUTE"], "PRIVATE_SDK", "26.7.3")

    @staticmethod
    def summary(records, stage):
        return next(x for x in records if x["event"]=="verification" and x["stage"]==stage)


if __name__ == "__main__":
    unittest.main()
