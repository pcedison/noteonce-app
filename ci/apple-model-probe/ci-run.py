#!/usr/bin/env python3
"""One CI host comparison; never forwards raw child stdout/stderr or changes App gates."""
import json
import os
import pathlib
import re
import subprocess
import tempfile

STATES = {"available", "deviceNotEligible", "appleIntelligenceNotEnabled", "modelNotReady", "unknown"}
TYPED_FLAGS = {"jsonValid", "intentMatchesExpected", "topicMatchesExpected", "topicEqualsWholeQuestion",
               "topicEqualsExpectedPlusNoteFraming", "topicEqualsExpectedPlusAppointment",
               "topicContainsExpected", "questionContainsTopic"}


def require(condition):
    if not condition:
        raise ValueError("invalid-safe-diagnostic")


def version(text):
    require(isinstance(text, str) and re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3}){0,2}", text) is not None)
    parts = [int(part) for part in text.split(".")]
    return parts + [0] * (3 - len(parts))


def integer(value, minimum=0, maximum=1000000):
    return type(value) is int and minimum <= value <= maximum


def safe_record(value, stage):
    require(isinstance(value, dict))
    event = value.get("event")
    if event == "environment":
        require(set(value) == {"event", "availability", "osVersion", "supportsZhHantTW", "supportsEnUS"})
        require(value["availability"] in STATES)
        require(isinstance(value["osVersion"], list) and len(value["osVersion"]) == 3 and all(integer(x, maximum=65535) for x in value["osVersion"]))
        require(type(value["supportsZhHantTW"]) is bool and type(value["supportsEnUS"]) is bool)
    elif event == "skipped":
        require(set(value) == {"event", "reason"} and value["reason"] in {"modelUnavailable", "languageUnsupported"})
    elif event == "success":
        require(value.get("stage") == stage and integer(value.get("elapsedMs")))
        if stage == "plain":
            require(set(value) == {"event", "stage", "elapsedMs", "responseNonempty", "responseMatchesExpected", "responseUtf16Count"})
            require(type(value["responseNonempty"]) is bool and type(value["responseMatchesExpected"]) is bool)
            require(integer(value["responseUtf16Count"]))
        else:
            require(set(value) == {"event", "stage", "sampleIndex", "elapsedMs", "topicUtf16Count"} | TYPED_FLAGS)
            require(integer(value["sampleIndex"], maximum=2) and integer(value["topicUtf16Count"], minimum=-1))
            require(all(type(value[key]) is bool for key in TYPED_FLAGS))
    elif event == "failure":
        require(set(value) == {"event", "stage", "diagnostics"})
        require(value["stage"] in ({"plain"} if stage == "plain" else {"typed-0", "typed-1", "typed-2"}))
        diagnostics = value["diagnostics"]
        require(isinstance(diagnostics, dict) and set(diagnostics) == {"errors", "truncated"})
        require(type(diagnostics["truncated"]) is bool and isinstance(diagnostics["errors"], list) and 1 <= len(diagnostics["errors"]) <= 8)
        for item in diagnostics["errors"]:
            require(isinstance(item, dict) and set(item) == {"domain", "code", "depth", "path"})
            require(isinstance(item["domain"], str) and re.fullmatch(r"[A-Za-z0-9._-]{1,256}", item["domain"]) is not None)
            require(integer(item["code"], -(2 ** 63), 2 ** 63 - 1) and integer(item["depth"], maximum=8))
            require(isinstance(item["path"], str) and re.fullmatch(r"root(?:\.underlying|\.multiple\[[0-7]\])*", item["path"]) is not None)
    else:
        raise ValueError("invalid-safe-diagnostic")
    return dict(value, comparisonStage=stage)


def parse_stdout(stdout, stage):
    records, rejected = [], 0
    for line in stdout.decode("utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            records.append(safe_record(json.loads(line), stage))
        except (ValueError, TypeError, KeyError):
            rejected += 1
    return records, rejected


def run_comparison(command, sdk_version, host_os_version, *, timeout=45):
    sdk, host = version(sdk_version), version(host_os_version)
    records = [{"event": "host-toolchain", "hostSDKVersion": sdk, "hostOSVersion": host}]
    all_exact = True
    for stage, mode, expected in [("plain", "ci-plain", 1), ("typed", "ci-envelope", 3)]:
        # Exactly one invocation per stage; no retries, polling, or fallback model.
        timed_out, exit_code = False, None
        try:
            process = subprocess.run(command + [mode], capture_output=True, timeout=timeout)
            stdout, stderr, exit_code = process.stdout, process.stderr, process.returncode
        except subprocess.TimeoutExpired as error:
            stdout, stderr, timed_out = error.stdout or b"", error.stderr or b"", True
        child, rejected = parse_stdout(stdout, stage)
        records.extend(child)
        records.append({"event": "process", "stage": stage, "exitCode": exit_code, "timedOut": timed_out,
                        "timeoutSeconds": timeout, "stdoutByteCount": len(stdout), "stderrByteCount": len(stderr), "rejectedLineCount": rejected})
        environments = [x for x in child if x["event"] == "environment"]
        successes = [x for x in child if x["event"] == "success"]
        failures = [x for x in child if x["event"] == "failure"]
        skips = [x for x in child if x["event"] == "skipped"]
        state = environments[0]["availability"] if len(environments) == 1 else "unknown"
        language = "supportsEnUS" if stage == "plain" else "supportsZhHantTW"
        indices = [x["sampleIndex"] if x["event"] == "success" else int(x["stage"][-1])
                   for x in successes + failures] if stage == "typed" else [0 for x in successes + failures]
        valid_slots = sorted(indices) == list(range(expected))
        if timed_out:
            status = "timeout"
        elif rejected or len(environments) != 1:
            status = "invalid-output"
        elif exit_code != 0:
            status = "process-failure"
        elif skips:
            valid_skip = len(skips) == 1 and not successes and not failures
            unavailable = state != "available" and skips[0]["reason"] == "modelUnavailable"
            unsupported = not environments[0][language] and skips[0]["reason"] == "languageUnsupported"
            status = "unavailable" if valid_skip and unavailable else "language-unsupported" if valid_skip and unsupported else "invalid-output"
        elif state != "available" or not environments[0][language] or not valid_slots:
            status = "invalid-output"
        elif failures:
            status = "generation-failure"
        else:
            exact = all(x["responseNonempty"] and x["responseMatchesExpected"] for x in successes) if stage == "plain" else all(x["jsonValid"] and x["intentMatchesExpected"] and x["topicMatchesExpected"] for x in successes)
            status = "exact-match" if exact else "exact-mismatch"
        summary = {"event": "verification", "stage": stage, "status": status, "expected": expected,
                   "generated": len(successes), "nativeFailures": len(failures), "availabilityObserved": len(environments) == 1}
        if stage == "typed":
            summary.update({"intentMatches": sum(x["intentMatchesExpected"] for x in successes),
                            "topicMatches": sum(x["topicMatchesExpected"] for x in successes)})
        records.append(summary)
        all_exact = all_exact and status == "exact-match"
    return records, all_exact


def envelope_matches(repo):
    query = (repo / "R1-05/NoteOnce-Expo-R105/src/query.js").read_text()
    probe = (repo / "ci/apple-model-probe/Probe.swift").read_text()
    a = re.search(r"const prompt='(.*)'\+JSON.stringify", query)
    b = re.search(r'let prefix = #"(.*)"#', probe)
    return bool(a and b and a[1] == b[1])


def main():
    repo = pathlib.Path(__file__).resolve().parents[2]
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("GITHUB_REPOSITORY") != "pcedison/noteonce-app" or os.environ.get("RUNNER_OS") != "macOS":
        print('{"event":"host-setup","status":"ci-macos-only"}')
        return 1
    if not envelope_matches(repo):
        print('{"event":"host-setup","status":"envelope-mismatch"}')
        return 1
    try:
        def read_tool(arguments):
            result = subprocess.run(arguments, capture_output=True, timeout=15, check=True)
            return result.stdout.decode("utf-8").strip()
        sdk = read_tool(["xcrun", "--sdk", "macosx", "--show-sdk-version"])
        host = read_tool(["sw_vers", "-productVersion"])
        version(sdk), version(host)
        sdk_path = read_tool(["xcrun", "--sdk", "macosx", "--show-sdk-path"])
        require(sdk_path.startswith("/") and "\n" not in sdk_path and len(sdk_path) < 4096)
        with tempfile.TemporaryDirectory(prefix="noteonce-ci-host-", dir=os.environ.get("RUNNER_TEMP")) as directory:
            binary = str(pathlib.Path(directory) / "probe")
            native = repo / "R1-05/NoteOnce-Expo-R105/modules/query/ios"
            sources = [native / "QueryDiagnostics.swift", native / "QueryAvailabilityDiagnostics.swift", native / "DevicePlan.swift", repo / "ci/apple-model-probe/Probe.swift"]
            compiled = subprocess.run(["xcrun", "swiftc", "-sdk", sdk_path, "-D", "DEBUG", "-parse-as-library", "-target", "arm64-apple-macos26.0"] + [str(x) for x in sources] + ["-o", binary], capture_output=True, timeout=120)
            print(json.dumps({"event": "host-compile", "exitCode": compiled.returncode, "stdoutByteCount": len(compiled.stdout), "stderrByteCount": len(compiled.stderr)}), flush=True)
            if compiled.returncode:
                return 1
            records, exact = run_comparison([binary], sdk, host)
            for record in records:
                print(json.dumps(record, sort_keys=True), flush=True)
            return 0 if exact else 1
    except (OSError, ValueError, subprocess.SubprocessError):
        print('{"event":"host-setup","status":"toolchain-failure"}')
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
