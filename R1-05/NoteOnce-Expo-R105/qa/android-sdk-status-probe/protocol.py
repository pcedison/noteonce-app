"""Closed SDK-only instrumentation output. No subprocess, ADB, or file writes."""
import sys
if sys.flags.optimize:
    raise SystemExit('Refusing optimized Python before protocol import completes')

import json

FIELDS = frozenset(('schema', 'boundary', 'sdk', 'config', 'operation', 'outcome',
                    'featureStatus', 'featureStatusInt', 'genAiErrorCode',
                    'elapsedMs', 'closeOutcome', 'workerTerminated', 'requestCount'))
STATUSES = {0: 'UNAVAILABLE', 1: 'DOWNLOADABLE', 2: 'DOWNLOADING', 3: 'AVAILABLE'}
ERROR_CODES = frozenset((0, 4, 7, 8, 9, 11, 12, -100, 15, 16, 27, 30, 501, 604,
                         -101, -102, -103, -104, -105, -106, -107))
OUTCOMES = frozenset(('STATUS', 'OWN_TIMEOUT', 'GENAI_ERROR', 'OTHER_ERROR',
                      'CANCELLED', 'SDK_TOO_OLD', 'GUARD_REJECTED'))


def require(condition, code):
    if not condition:
        raise ValueError(code)


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def validate(record):
    require(type(record) is dict and set(record) == FIELDS, 'closed-fields')
    require(type(record['schema']) is int and record['schema'] == 1, 'schema')
    for key, expected in (('boundary', 'sdk-only'), ('sdk', 'genai-prompt:1.0.0-beta4'),
                          ('config', 'default'), ('operation', 'checkStatus')):
        require(record[key] == expected, key)
    require(type(record['outcome']) is str and record['outcome'] in OUTCOMES, 'outcome')
    require(type(record['closeOutcome']) is str and record['closeOutcome'] in
            ('NOT_CREATED', 'CLOSED', 'FAILED', 'UNCONFIRMED'), 'close-outcome')
    require(type(record['workerTerminated']) is bool, 'worker-terminated')
    require(integer(record['requestCount'], 0, 1), 'request-count')
    require(integer(record['elapsedMs'], 0, 15000), 'elapsed')
    status, feature, error = (record['featureStatusInt'], record['featureStatus'],
                              record['genAiErrorCode'])
    require(error is None or type(error) is int and error in ERROR_CODES, 'error-code')
    if record['outcome'] == 'STATUS':
        require(integer(status, -(2**31), 2**31-1), 'status-int')
        require(feature == STATUSES.get(status, 'UNRECOGNIZED'), 'status-pair')
        require(record['requestCount'] == 1 and error is None, 'status-request-error')
    else:
        require(status is None and feature is None, 'non-status-fields')
        require(error is None or record['outcome'] == 'GENAI_ERROR', 'error-namespace')
    if record['closeOutcome'] == 'NOT_CREATED':
        require(record['requestCount'] == 0, 'close-without-client')
    if not record['workerTerminated']:
        require(record['closeOutcome'] in ('UNCONFIRMED', 'FAILED'), 'worker-cleanup-pair')
    if record['outcome'] in ('SDK_TOO_OLD', 'GUARD_REJECTED'):
        require(record['requestCount'] == 0 and record['closeOutcome'] == 'NOT_CREATED'
                and record['workerTerminated'] and record['elapsedMs'] == 0,
                'skipped-did-work')
    return record


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate-json-key')
        result[key] = value
    return result


def parse(stdout, exit_code):
    require(type(exit_code) is int and exit_code == 0, 'instrumentation-exit')
    require(type(stdout) is str and len(stdout) <= 32768, 'bounded-stdout')
    require('INSTRUMENTATION_FAILED' not in stdout, 'instrumentation-failed')
    marker = 'INSTRUMENTATION_STATUS: sdkProbe='
    lines = stdout.splitlines()
    results = [line[len(marker):] for line in lines if line.startswith(marker)]
    terminal = [line for line in lines if line.startswith('INSTRUMENTATION_CODE:')]
    require(len(results) == 1 and terminal == ['INSTRUMENTATION_CODE: -1'], 'one-result-terminal')
    try:
        record = json.loads(results[0], object_pairs_hook=_unique_object,
                            parse_constant=lambda value: (_ for _ in ()).throw(ValueError('nonfinite-json')))
    except (TypeError, json.JSONDecodeError, RecursionError):
        raise ValueError('invalid-json') from None
    return validate(record)


def classify(record):
    validate(record)
    if not record['workerTerminated'] or record['closeOutcome'] in ('FAILED', 'UNCONFIRMED'):
        return 'INCOMPLETE'
    return {'STATUS': 'OBSERVED_STATUS', 'GENAI_ERROR': 'OBSERVED_ERROR',
            'OTHER_ERROR': 'OBSERVED_ERROR', 'OWN_TIMEOUT': 'TIMED_OUT',
            'CANCELLED': 'CANCELLED', 'SDK_TOO_OLD': 'UNSUPPORTED',
            'GUARD_REJECTED': 'BLOCKED'}[record['outcome']]
