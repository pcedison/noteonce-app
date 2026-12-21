#!/usr/bin/env python3
"""Exercise smoke.sh functions in isolation; never run its CI gate or simulator."""
import os
import pathlib
import re
import signal
import subprocess
import tempfile
import unittest

SMOKE = pathlib.Path(__file__).resolve().parents[1] / "smoke.sh"


def function_source(name):
    match = re.search(r"(?ms)^" + name + r"\(\) \{\n.*?^\}", SMOKE.read_text())
    if not match:
        raise AssertionError(f"{name} function missing from smoke.sh")
    return match.group(0)


class SmokeCleanupTests(unittest.TestCase):
    def run_fixture(self, status, *, start=True, diagnostic=True, restore_fails=False, tail_fails=False, logger_exits=False):
        with tempfile.TemporaryDirectory(prefix="noteonce-smoke-cleanup-") as directory:
            folder = pathlib.Path(directory)
            (folder / "App.orig").write_text("ORIGINAL_SYNTHETIC_APP\n")
            (folder / "App.js").write_text("INSTRUMENTED_SYNTHETIC_APP\n")
            (folder / "metro.log").write_text("METRO_SENTINEL\n")
            harness = """set -euo pipefail
RUNNER_TEMP=$PWD
log="$RUNNER_TEMP/metro.log"
model_log="$RUNNER_TEMP/notequery-diagnostics.log"
model_log_pid=''
sim=TEST-SIM-UDID
""" + function_source("cleanup") + "\n" + function_source("start_model_log") + "\n" + """
xcrun() {
  printf '%s\n' "$@" > "$RUNNER_TEMP/xcrun.args"
  printf '%s\n' 'UNRELATED_UNIFIED_LOG PRIVATE_SENTINEL'
  if [[ "${TEST_DIAGNOSTIC}" == yes ]]; then
    printf '%s\n' 'NoteQueryDiagnostic {"errors":[{"code":-900001,"domain":"invalid.noteonce.synthetic","path":"root","depth":0}],"truncated":false}'
  fi
  printf '%s\n' 'PRIVATE_STDERR_SENTINEL' >&2
  touch "$RUNNER_TEMP/log.ready"
  if [[ "${TEST_LOGGER_EXIT}" == yes ]]; then return 91; fi
  exec sleep 60
}
kill() {
  printf '%s\n' "$@" >> "$RUNNER_TEMP/kill.args"
  builtin kill "$@"
}
trap cleanup EXIT
sleep 60 > /dev/null 2>&1 &
printf '%s\n' "$!" > "$RUNNER_TEMP/unrelated.pid"
"""
            if restore_fails:
                harness += "cp() { return 73; }\n"
            if tail_fails:
                harness += "tail() { printf '%s\\n' METRO_TAIL_ATTEMPT; return 74; }\n"
            if start:
                harness += """start_model_log
printf '%s\n' "$model_log_pid" > "$RUNNER_TEMP/model.pid"
for attempt in {1..100}; do
  if [[ -f "$RUNNER_TEMP/log.ready" ]]; then break; fi
  sleep 0.01
done
test -f "$RUNNER_TEMP/log.ready"
"""
                if logger_exits:
                    harness += 'wait "$model_log_pid" || true\n'
            if not start:
                (folder / "notequery-diagnostics.log").write_text("NoteQueryDiagnostic STALE_LOG_SENTINEL\n")
            harness += f"exit {status}\n"
            (folder / "fixture.sh").write_text(harness)
            env = os.environ.copy()
            env["TEST_LOGGER_EXIT"] = "yes" if logger_exits else "no"
            env["TEST_DIAGNOSTIC"] = "yes" if diagnostic else "no"
            child_pids = []
            try:
                completed = subprocess.run(["bash", "fixture.sh"], cwd=folder, env=env, capture_output=True, text=True, timeout=8)
                for pid_file in ["model.pid", "unrelated.pid"]:
                    if (folder / pid_file).exists():
                        child_pids.append(int((folder / pid_file).read_text()))
                unrelated_pid = int((folder / "unrelated.pid").read_text())
                os.kill(unrelated_pid, 0)
                self.assertEqual(completed.returncode, status, "cleanup must preserve the original exit status")
                self.assertNotIn("PRIVATE_SENTINEL", completed.stdout + completed.stderr)
                self.assertNotIn("PRIVATE_STDERR_SENTINEL", completed.stdout + completed.stderr)
                self.assertNotIn("UNRELATED_UNIFIED_LOG", completed.stdout + completed.stderr)
                self.assertIn("METRO_TAIL_ATTEMPT" if tail_fails else "METRO_SENTINEL", completed.stdout)
                self.assertEqual((folder / "App.js").read_text(), "INSTRUMENTED_SYNTHETIC_APP\n" if restore_fails else "ORIGINAL_SYNTHETIC_APP\n")
                if start:
                    arguments = (folder / "xcrun.args").read_text().splitlines()
                    self.assertEqual(arguments, ["simctl", "spawn", "TEST-SIM-UDID", "log", "stream", "--style", "compact", "--level", "debug", "--predicate", 'subsystem == "invalid.noteonce.lab.r110" AND category == "FoundationModels"'])
                    model_pid = int((folder / "model.pid").read_text())
                    with self.assertRaises(ProcessLookupError):
                        os.kill(model_pid, 0)
                    if logger_exits:
                        self.assertFalse((folder / "kill.args").exists(), "do not signal an already reaped PID")
                    else:
                        self.assertEqual((folder / "kill.args").read_text().splitlines(), [str(model_pid)])
                    self.assertEqual(completed.stdout.count("NoteQueryDiagnostic"), 1 if diagnostic else 0)
                else:
                    self.assertFalse((folder / "kill.args").exists())
                    self.assertNotIn("NoteQueryDiagnostic", completed.stdout)
            finally:
                for pid_file in ["model.pid", "unrelated.pid"]:
                    if (folder / pid_file).exists():
                        child_pids.append(int((folder / pid_file).read_text()))
                for pid in set(child_pids):
                    try:
                        os.kill(pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass

    def test_success_restores_app_filters_logs_and_stops_only_owned_child(self):
        self.run_fixture(0)

    def test_failure_status_is_preserved(self):
        self.run_fixture(37)

    def test_no_diagnostic_match_does_not_mask_failure(self):
        self.run_fixture(38, diagnostic=False)

    def test_early_failure_without_log_child(self):
        self.run_fixture(39, start=False)

    def test_logger_already_exited_is_not_signalled(self):
        self.run_fixture(41, logger_exits=True)

    def test_cleanup_failures_do_not_override_success(self):
        self.run_fixture(0, restore_fails=True, tail_fails=True)

    def test_cleanup_failures_do_not_override_original_failure(self):
        self.run_fixture(40, restore_fails=True, tail_fails=True)


if __name__ == "__main__":
    unittest.main()
