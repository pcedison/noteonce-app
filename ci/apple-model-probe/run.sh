#!/usr/bin/env bash
# Synthetic on-device diagnostics. Does not modify Apple Intelligence settings.
set -euo pipefail
mode=${1:-all}
case "$mode" in plain|raw|envelope|unseen|all) ;; *) echo 'Expected plain, raw, envelope, unseen, or all' >&2; exit 64 ;; esac
probe_source_dir=$(cd "$(dirname "$0")" && pwd)
repo_dir=$(cd "$probe_source_dir/../.." && pwd)
native_dir="$repo_dir/R1-05/NoteOnce-Expo-R105/modules/query/ios"
probe_dir=$(mktemp -d "${TMPDIR:-/tmp}/noteonce-foundationmodels.XXXXXX")
trap 'rm -rf "$probe_dir"' EXIT
python3 - "$repo_dir" "$probe_source_dir" <<'PY_CHECK'
import pathlib, re, sys
repo, probe = map(pathlib.Path, sys.argv[1:])
query = (repo / 'R1-05/NoteOnce-Expo-R105/src/query.js').read_text()
source = (probe / 'Probe.swift').read_text()
query_prefix = re.search(r"const prompt='(.*)'\+JSON.stringify", query)
probe_prefix = re.search(r'let prefix = #"(.*)"#', source)
if not query_prefix or not probe_prefix or query_prefix.group(1) != probe_prefix.group(1):
    sys.exit('Probe envelope differs from queryPort; update the synthetic fixture before testing.')
PY_CHECK
xcrun swiftc -sdk "$(xcrun --sdk macosx --show-sdk-path)" -D DEBUG -parse-as-library -target arm64-apple-macos26.0 "$native_dir/QueryDiagnostics.swift" "$native_dir/QueryAvailabilityDiagnostics.swift" "$native_dir/DevicePlan.swift" "$probe_source_dir/Probe.swift" -o "$probe_dir/probe"
python3 - "$probe_dir/probe" "$mode" <<'PY'
import json, subprocess, sys
mode = sys.argv[2]
runs = [('plain', 1)] if mode == 'plain' else [(mode, 2)]
if mode == 'all':
    runs = [('plain', 1), ('raw', 2), ('envelope', 2), ('unseen', 2)]
all_passed, unavailable = True, False
for kind, rounds in runs:
    for launch in range(1, rounds + 1):
        records = []
        argument = 'envelope-unseen' if kind == 'unseen' else kind
        try:
            process = subprocess.run([sys.argv[1], argument], capture_output=True, text=True, timeout=45)
            stdout = process.stdout
            result = {'event': 'process', 'exitCode': process.returncode, 'stderrByteCount': len(process.stderr.encode())}
        except subprocess.TimeoutExpired as error:
            stdout = error.stdout.decode() if isinstance(error.stdout, bytes) else error.stdout or ''
            stderr = error.stderr.decode() if isinstance(error.stderr, bytes) else error.stderr or ''
            result = {'event': 'process', 'timeoutSeconds': 45, 'stderrByteCount': len(stderr.encode())}
        for line in stdout.splitlines():
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            record.update({'mode': kind, 'launch': launch})
            records.append(record)
            print(json.dumps(record, ensure_ascii=False, sort_keys=True), flush=True)
        result.update({'mode': kind, 'launch': launch})
        print(json.dumps(result, sort_keys=True), flush=True)
        skipped = any(record.get('event') == 'skipped' for record in records)
        unavailable = unavailable or skipped
        checks = [record for record in records if record.get('event') == 'success']
        expected = 1 if kind == 'plain' else 3
        passed = len(checks) == expected and all(
            record.get('responseMatchesExpected') if kind == 'plain' else
            record.get('jsonValid') and record.get('intentMatchesExpected') and record.get('topicMatchesExpected')
            for record in checks
        )
        passed = passed and result.get('exitCode') == 0
        summary = {'event': 'verification', 'mode': kind, 'launch': launch, 'expected': expected,
                   'generated': len(checks), 'passed': passed,
                   'nativeFailures': sum(record.get('event') == 'failure' for record in records)}
        if kind != 'plain':
            summary.update({'intentMatches': sum(record.get('intentMatchesExpected', False) for record in checks),
                            'topicMatches': sum(record.get('topicMatchesExpected', False) for record in checks)})
        print(json.dumps(summary, sort_keys=True), flush=True)
        all_passed = all_passed and passed
sys.exit(2 if unavailable else 0 if all_passed else 1)
PY
