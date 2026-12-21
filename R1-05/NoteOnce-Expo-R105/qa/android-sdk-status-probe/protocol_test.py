import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ProtocolTest(unittest.TestCase):
    def setUp(self):
        try:
            self.protocol = importlib.import_module('protocol')
        except ModuleNotFoundError:
            self.fail('SDK-only closed protocol parser is not implemented yet')
        self.result = dict(schema=1, boundary='sdk-only',
                           sdk='genai-prompt:1.0.0-beta4', config='default',
                           operation='checkStatus', outcome='STATUS',
                           featureStatus='AVAILABLE', featureStatusInt=3,
                           genAiErrorCode=None, elapsedMs=50,
                           closeOutcome='CLOSED', workerTerminated=True,
                           requestCount=1)

    def stdout(self, record=None):
        return 'INSTRUMENTATION_STATUS: sdkProbe=' + json.dumps(record or self.result) + '\nINSTRUMENTATION_STATUS_CODE: 0\nINSTRUMENTATION_CODE: -1\n'

    def test_four_real_statuses_are_observations_not_inference_pass(self):
        for value, name in enumerate(['UNAVAILABLE', 'DOWNLOADABLE', 'DOWNLOADING', 'AVAILABLE']):
            record = {**self.result, 'featureStatusInt': value, 'featureStatus': name}
            parsed = self.protocol.parse(self.stdout(record), 0)
            self.assertEqual(parsed, record)
            self.assertEqual(self.protocol.classify(parsed), 'OBSERVED_STATUS')

    def test_unknown_integer_is_retained_without_inventing_a_status(self):
        record = {**self.result, 'featureStatusInt': 879, 'featureStatus': 'UNRECOGNIZED'}
        self.assertEqual(self.protocol.parse(self.stdout(record), 0), record)

    def test_closed_error_timeout_and_cancel_categories(self):
        for outcome, code, label in [('GENAI_ERROR', 604, 'OBSERVED_ERROR'),
                                     ('GENAI_ERROR', None, 'OBSERVED_ERROR'),
                                     ('OTHER_ERROR', None, 'OBSERVED_ERROR'),
                                     ('OWN_TIMEOUT', None, 'TIMED_OUT'),
                                     ('CANCELLED', None, 'CANCELLED')]:
            record = {**self.result, 'outcome': outcome, 'featureStatus': None,
                      'featureStatusInt': None, 'genAiErrorCode': code}
            self.assertEqual(self.protocol.classify(self.protocol.parse(self.stdout(record), 0)), label)

    def test_factory_error_can_have_zero_requests(self):
        record = {**self.result, 'outcome': 'OTHER_ERROR', 'featureStatus': None,
                  'featureStatusInt': None, 'requestCount': 0,
                  'closeOutcome': 'NOT_CREATED'}
        self.assertEqual(self.protocol.classify(record), 'OBSERVED_ERROR')

    def test_skipped_states_have_no_sdk_operation(self):
        for outcome, label in [('SDK_TOO_OLD', 'UNSUPPORTED'), ('GUARD_REJECTED', 'BLOCKED')]:
            record = {**self.result, 'outcome': outcome, 'featureStatus': None,
                      'featureStatusInt': None, 'requestCount': 0,
                      'closeOutcome': 'NOT_CREATED', 'elapsedMs': 0}
            self.assertEqual(self.protocol.classify(record), label)
            with self.assertRaises(ValueError):
                self.protocol.validate({**record, 'requestCount': 1})

    def test_incomplete_cleanup_never_becomes_observed_success(self):
        for change in [{'closeOutcome': 'FAILED'}, {'closeOutcome': 'UNCONFIRMED'},
                       {'closeOutcome': 'UNCONFIRMED', 'workerTerminated': False}]:
            self.assertEqual(self.protocol.classify({**self.result, **change}), 'INCOMPLETE')

    def test_rejects_extra_private_fields_and_unknown_enum(self):
        for change in [{'notes': 'fiction'}, {'message': 'exception text'},
                       {'outcome': 'READY'}, {'closeOutcome': 'LIKELY_CLOSED'}]:
            with self.assertRaises(ValueError):
                self.protocol.parse(self.stdout({**self.result, **change}), 0)

    def test_rejects_wrong_status_pairs_or_error_namespaces(self):
        for change in [{'featureStatus': 'UNAVAILABLE'}, {'featureStatusInt': None},
                       {'featureStatus': 'UNRECOGNIZED'}, {'genAiErrorCode': 0},
                       {'outcome': 'OWN_TIMEOUT'}, {'closeOutcome': 'NOT_CREATED'},
                       {'workerTerminated': False}]:
            with self.assertRaises(ValueError):
                self.protocol.validate({**self.result, **change})
        error = {**self.result, 'outcome': 'GENAI_ERROR', 'featureStatus': None,
                 'featureStatusInt': None, 'genAiErrorCode': 9999}
        with self.assertRaises(ValueError):
            self.protocol.validate(error)

    def test_rejects_bool_as_int_out_of_range_and_wrong_types(self):
        for change in [{'schema': True}, {'featureStatusInt': True},
                       {'requestCount': True}, {'elapsedMs': True},
                       {'elapsedMs': -1}, {'elapsedMs': 15001},
                       {'featureStatusInt': 2**31}, {'workerTerminated': 1},
                       {'requestCount': 2}]:
            with self.assertRaises(ValueError):
                self.protocol.validate({**self.result, **change})

    def test_rejects_duplicate_json_key(self):
        duplicate = self.stdout().replace('"schema": 1', '"schema": 1, "schema": 1')
        with self.assertRaises(ValueError):
            self.protocol.parse(duplicate, 0)

    def test_nonzero_exit_missing_or_duplicate_marker_not_success(self):
        marker = self.stdout().splitlines()[0]
        for stdout, code in [(self.stdout(), 1), ('INSTRUMENTATION_CODE: -1\n', 0),
                             (marker + '\n', 0), (self.stdout() + marker, 0),
                             (self.stdout() + 'INSTRUMENTATION_FAILED: bounded\n', 0),
                             (self.stdout() + 'INSTRUMENTATION_CODE: -1\n', 0),
                             (self.stdout().replace('CODE: -1', 'CODE: 0'), 0),
                             ('x' * 33000, 0)]:
            with self.assertRaises(ValueError):
                self.protocol.parse(stdout, code)

    def test_optimized_modes_reject_before_followup_file_mutation(self):
        directory = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            sentinel = Path(tmp) / 'import-completed'
            script = 'import protocol; from pathlib import Path; Path(' + repr(str(sentinel)) + ').write_text("bad")'
            for args, opt in [(['-O'], None), ([], '1')]:
                env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
                env.pop('PYTHONOPTIMIZE', None)
                if opt is not None:
                    env['PYTHONOPTIMIZE'] = opt
                result = subprocess.run([sys.executable, *args, '-c', script], cwd=directory,
                                        env=env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(sentinel.exists())
            env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
            env.pop('PYTHONOPTIMIZE', None)
            control = subprocess.run([sys.executable, '-c', script], cwd=directory,
                                     env=env, capture_output=True, text=True)
            self.assertEqual(control.returncode, 0, control.stderr)
            self.assertTrue(sentinel.is_file())


if __name__ == '__main__':
    unittest.main()
