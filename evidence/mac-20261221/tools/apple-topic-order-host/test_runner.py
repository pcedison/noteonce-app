"""Pure mocked logic tests. No native tools, VM, process spawn or inference."""
import contextlib
import ast
import io
import signal
import subprocess
import threading
import tempfile
import json
import sys
import errno
import hashlib
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import runner


def environment(available=True):
    return {"event": "environment", "availability": "available" if available else "deviceNotEligible",
            "isAvailable": available, "supportsZhHantTW": True, "osVersion": [27, 3, 0]}


def success(index):
    return dict({key: True for key in runner.FLAGS}, event="success", sampleIndex=index,
                elapsedMs=123, topicUtf16Count=3, actualIntent="buy")


def owned(process, pgid=777):
    child = runner.OwnedChild.__new__(runner.OwnedChild)
    child.process, child.pgid, child.registered = process, pgid, True
    if "returncode" not in process.__dict__:
        process.returncode = None
    process.poll.side_effect = lambda: process.returncode
    child.ownership, child.wait_started = "unreaped", False
    child.lock = threading.Lock()
    child.leader_exit_confirmed = False
    child.signal_capability_retired = False
    child.descendants_status = "unverified"
    child.signal_errors = []
    child.signal_denied = False
    child.signal_uncertain = False
    child.signal_inflight = False
    child.signal_attempts = {"TERM": False, "KILL": False}
    child.cleanup_fault_latched = False
    child.spawn_phase = "leased"
    child.spawn_exception = None
    child.poll_exception = None
    child.reap_exception = None
    child.operations = []
    child.operations_truncated = False
    return child


class PureLogicTests(unittest.TestCase):
    def setUp(self):
        self.signals = patch.object(runner.signal, "getsignal", return_value=signal.SIG_DFL)
        self.install = patch.object(runner.signal, "signal")
        self.disk = patch.object(runner, "disk_guard", return_value={"status": "clear", "reason": "clear"})
        self.cancel = patch.object(runner, "CANCEL_REQUESTED", False)
        self.sid = patch.object(runner.os, "getsid", return_value=888)
        self.signals.start()
        self.install.start()
        self.disk.start()
        self.cancel.start()
        self.sid.start()
        self.addCleanup(self.signals.stop)
        self.addCleanup(self.install.stop)
        self.addCleanup(self.disk.stop)
        self.addCleanup(self.cancel.stop)
        self.addCleanup(self.sid.stop)

    def test_reaped_leader_reused_foreign_group_must_never_be_signalled(self):
        process = Mock(pid=777, returncode=0)
        child = owned(process)
        child._group_exists = Mock(return_value=False)
        with patch.object(runner.os, "getpgrp", return_value=100), \
                patch.object(runner.os, "killpg") as kill:
            try:
                child.stop(grace=0)
            except runner.Stop:
                pass
        kill.assert_not_called()
        process.wait.assert_not_called()
        self.assertEqual(child.ownership, "lost")

    def test_nondefault_sigchld_refuses_signal(self):
        process = Mock(pid=777, returncode=None)
        child = owned(process)
        with patch.object(runner.signal, "getsignal", return_value=signal.SIG_IGN), \
                patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop):
                child.stop(grace=0)
        kill.assert_not_called()
        process.wait.assert_not_called()
        self.assertEqual(child.ownership, "lost")

    def test_constructor_refuses_auto_reaping_before_spawn(self):
        with patch.object(runner.signal, "getsignal", return_value=signal.SIG_IGN), \
                patch.object(runner.subprocess, "Popen") as popen, \
                patch.object(runner.signal, "signal") as install:
            with self.assertRaises(runner.Stop):
                runner.OwnedChild(["synthetic-not-executed"])
        popen.assert_not_called()
        install.assert_not_called()

    def test_constructor_resets_retention_before_spawn_and_holds_reference(self):
        order = []
        process = Mock(pid=777, returncode=None)
        def spawn(*_args, **kwargs):
            self.assertTrue(kwargs["start_new_session"])
            order.append("spawn")
            return process
        with patch.object(runner.signal, "signal", side_effect=lambda *_: order.append("sigchld-default")), \
                patch.object(runner.subprocess, "Popen", side_effect=spawn), \
                patch.object(runner, "OWNED_CHILDREN", []):
            child = runner.OwnedChild(["synthetic-not-executed"])
            self.assertIs(runner.OWNED_CHILDREN[0], child)
            self.assertIs(child.process, process)
        self.assertEqual(order, ["sigchld-default", "spawn"])
        process.poll.assert_not_called()
        process.wait.assert_not_called()

    def test_poll_only_in_owned_locked_protocol_and_wait_only_after_retirement(self):
        tree = ast.parse((runner.BASE / "runner.py").read_text())
        poll_owners = []
        wait_owners = []
        for func in [x for x in ast.walk(tree) if isinstance(x, ast.FunctionDef)]:
            for node in ast.walk(func):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                    if node.func.attr == "poll": poll_owners.append(func.name)
                    if node.func.attr == "wait": wait_owners.append(func.name)
        self.assertEqual(poll_owners, ["_poll_live_locked"])
        self.assertEqual(wait_owners, ["_reap_locked"])
        child = owned(Mock(pid=777, returncode=None))
        with self.assertRaises(runner.Stop): child._reap_locked()
        child.process.wait.assert_not_called()

    def test_default_only_verifies_sources(self):
        with patch.object(runner.sys, "argv", ["runner.py"]), \
                patch.object(runner, "inspect_host", side_effect=AssertionError("native tool called")), \
                patch.object(runner, "run_experiment", side_effect=AssertionError("execution called")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(runner.main(), 0)
        self.assertIn('"attempts": 0', output.getvalue())

    def test_execute_requires_external_freeze(self):
        with patch.object(runner.sys, "argv", ["runner.py", "--execute-after-handoff"]), \
                patch.object(runner, "run_experiment", side_effect=AssertionError("execution called")), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(runner.main(), 4)
        self.assertIn("external-freeze-required", output.getvalue())

    def test_pressure_refuses_before_any_inventory(self):
        with patch.object(runner, "pressure_level", return_value=2), \
                patch.object(runner, "process_rows", side_effect=AssertionError("inventory called")), \
                patch.object(runner, "read_tool", side_effect=AssertionError("native tool called")):
            result = runner.inspect_host()
        self.assertEqual(result["reason"], "memory-pressure")
        self.assertEqual(result["status"], "blocked")

    def test_numeric_group_alone_exempts_no_vm_or_native_resource(self):
        rows = [
            {"pid": 1, "pgid": 777, "cpu": 99, "name": "swift-frontend", "args": ""},
            {"pid": 2, "pgid": 888, "cpu": 99, "name": "clang", "args": ""},
            {"pid": 3, "pgid": 889, "cpu": 0, "name": "qemu-system-aarch64", "args": ""},
            {"pid": 4, "pgid": 890, "cpu": 0, "name": "java", "args": "GradleWrapperMain"},
            {"pid": 5, "pgid": 891, "cpu": 0.1, "name": "java", "args": "GradleDaemon"},
            {"pid": 6, "pgid": 892, "cpu": 2, "name": "java", "args": "GradleDaemon"},
        ]
        self.assertEqual(runner.classify_processes(rows, 777), (1, 4))

    def test_vm_and_foreign_compiler_refuse_execution(self):
        for state, rows, reason in [
            ("Booted", [], "active-vm"),
            ("Shutdown", [{"pid": 1, "pgid": 888, "cpu": 0,
                           "name": "swift-frontend", "args": ""}], "native-heavy"),
        ]:
            raw = '{"devices":{"runtime":[{"state":"' + state + '"}]}}'
            with patch.object(runner, "pressure_level", return_value=1), \
                    patch.object(runner, "process_rows", return_value=rows), \
                    patch.object(runner, "read_tool", return_value=raw):
                result = runner.inspect_host(777)
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(result["reason"], reason)
            self.assertNotIn("pid", result)
            self.assertNotIn("args", result)

    def test_external_freeze_mismatch_is_rejected(self):
        with self.assertRaises(runner.Stop) as error:
            runner.verify_files("0" * 64)
        self.assertEqual(error.exception.reason, "freeze-mismatch")

    def test_signed_codes_and_chain_order_are_preserved(self):
        value = {"event": "failure", "sampleIndex": 0, "diagnostics": {"truncated": False, "errors": [
            {"domain": "Synthetic.Error", "code": -(2 ** 63), "path": "root", "depth": 0},
            {"domain": "Synthetic.Child", "code": 2 ** 63 - 1, "path": "root.multiple[0]", "depth": 1},
            {"domain": "Synthetic.Child", "code": -1026, "path": "root.multiple[1]", "depth": 1},
        ]}}
        self.assertEqual(runner.safe_record(value), value)
        value["diagnostics"]["errors"][0]["domain"] = "private free text"
        with self.assertRaises(runner.Stop):
            runner.safe_record(value)

    def test_raw_and_extra_fields_are_rejected(self):
        for value in [dict(success(0), topic="fictional raw answer"),
                      dict(environment(), question="fictional question"),
                      {"event": "failure", "sampleIndex": 0,
                       "diagnostics": {"errors": [], "truncated": False, "userInfo": "fictional"}}]:
            with self.assertRaises(runner.Stop):
                runner.safe_record(value)

    def test_unavailable_has_zero_attempts_and_cannot_generate(self):
        protocol = runner.Protocol()
        protocol.accept(environment(False))
        protocol.accept({"event": "skipped", "reason": "modelUnavailable"})
        self.assertEqual(protocol.started, [])
        self.assertEqual(protocol.status(0), "unavailable")
        with self.assertRaises(runner.Stop):
            protocol.accept({"event": "attempt", "sampleIndex": 0})

    def test_six_slots_and_duplicate_or_missing_slots(self):
        protocol = runner.Protocol()
        protocol.accept(environment())
        for i in range(6):
            protocol.accept({"event": "attempt", "sampleIndex": i})
            protocol.accept(success(i))
        self.assertEqual(protocol.status(0), "exact-match")
        with self.assertRaises(runner.Stop):
            protocol.accept({"event": "attempt", "sampleIndex": 5})
        partial = runner.Protocol()
        partial.accept(environment())
        self.assertEqual(partial.status(0), "invalid-output")

    def test_live_term_then_observed_exit_retires_without_more_signals(self):
        process = Mock(pid=777, returncode=None)
        child = owned(process)
        returns = iter([None, 0])
        def poll():
            code = next(returns)
            process.returncode = code
            return code
        process.poll.side_effect = poll
        with patch.object(runner.os, "getpgrp", return_value=100), \
                patch.object(runner.os, "killpg") as kill:
            child.stop()
        kill.assert_called_once_with(777, signal.SIGTERM)
        process.wait.assert_not_called()
        self.assertEqual(child.ownership, "reaped")
        self.assertTrue(child.signal_capability_retired)

    def test_cannot_kill_parent_or_unregistered_group(self):
        for group, registered in [(100, True), (888, True), (777, False)]:
            child = owned(Mock(pid=777), group)
            child.registered = registered
            with patch.object(runner.os, "getpgrp", return_value=100), \
                    patch.object(runner.os, "killpg") as kill:
                if registered:
                    with self.assertRaises(runner.Stop):
                        child.stop()
                else:
                    child.stop()
            kill.assert_not_called()

    def test_parent_group_protection_independent_of_pid_match(self):
        process = Mock(pid=100, returncode=None)
        child = owned(process, pgid=100)
        with patch.object(runner.os, "getpgrp", return_value=100), \
                patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop):
                child.stop(grace=0)
        kill.assert_not_called()
        process.wait.assert_not_called()

    def test_escalation_repolls_live_then_retires_before_wait(self):
        process = Mock(pid=777, returncode=None)
        child = owned(process)
        def reap(*_args, **_kwargs):
            self.assertFalse(child.registered)
            self.assertTrue(child.signal_capability_retired)
            self.assertEqual(child.ownership, "retired")
            process.returncode = -9
            return -9
        process.wait.side_effect = reap
        with patch.object(runner.os, "getpgrp", return_value=100), \
                patch.object(runner.os, "killpg") as kill:
            child.stop(grace=0)
        self.assertEqual([call.args for call in kill.call_args_list],
                         [(777, signal.SIGTERM), (777, signal.SIGKILL)])
        self.assertEqual(process.poll.call_count, 2)
        process.wait.assert_called_once_with(timeout=3)

    def test_exited_leader_reap_forbids_group_signals_and_leaves_descendants_unverified(self):
        process = Mock(pid=777, returncode=None)
        child = owned(process)
        def reap_by_poll():
            self.assertTrue(child.lock.locked())
            process.returncode = 0
            return 0
        process.poll.side_effect = reap_by_poll
        with patch.object(runner.os, "getpgrp", return_value=100), \
                patch.object(runner.os, "killpg") as kill:
            child.stop(grace=0)
            child.stop()
        kill.assert_not_called()
        process.wait.assert_not_called()
        self.assertEqual(child.ownership, "reaped")
        self.assertEqual(child.descendants_status,
                         "unverified-after-leader-reap-no-further-group-signals")

    def test_partial_attempt_indices_are_explicitly_unobserved(self):
        protocol = runner.Protocol()
        protocol.accept(environment())
        protocol.accept({"event": "attempt", "sampleIndex": 0})
        result = runner.summarize(protocol, {"status": "timeout", "attemptsMayBeUnobserved": True},
                                  "baseline", 1)
        self.assertEqual(result["unobservedAttemptIndexes"], [1, 2, 3, 4, 5])
        self.assertTrue(result["attemptsMayBeUnobserved"])
        self.assertNotIn("unattemptedIndexes", result)


class ClosedDiagnosticsTests(unittest.TestCase):
    def test_exception_class_and_errno_never_include_free_text(self):
        value = runner.safe_exception(PermissionError(1, "fictional private message"))
        self.assertEqual(value, {"class": "PermissionError", "errno": 1})
        class FictionalPrivateClass(Exception):
            pass
        self.assertEqual(runner.safe_exception(FictionalPrivateClass("secret")),
                         {"class": "other", "errno": None})

    def test_process_parser_captures_closed_birth_and_parent_without_arguments(self):
        raw = "123 45 123 501 0.0 Mon Dec 21 04:40:00 2026 /fictional/private/path/swift-frontend"
        with patch.object(runner, "read_tool", return_value=raw) as read:
            rows = runner.process_rows()
        self.assertEqual(rows[0]["ppid"], 45)
        self.assertEqual(rows[0]["uid"], 501)
        self.assertEqual(rows[0]["startLocalCalendar"], [2026, 12, 21, 4, 40, 0])
        self.assertEqual(read.call_args.args[0][:2], ["/usr/bin/env", "LC_ALL=C"])
        with patch.object(runner.os, "getsid", return_value=123):
            closed = runner.closed_process(rows[0])
        self.assertEqual(closed["basenameKind"], "swift-frontend")
        self.assertNotIn("fictional", repr(closed))
        self.assertNotIn("args", closed)

    def test_blocked_metadata_retains_numeric_group_resources_and_closed_parent_chain(self):
        rows = [{"pid": 10, "ppid": 1, "pgid": 10, "uid": 501, "cpu": 0,
                 "name": "swift-driver", "args": ""},
                {"pid": 11, "ppid": 10, "pgid": 11, "uid": 501, "cpu": 0,
                 "name": "swift-frontend", "args": ""},
                {"pid": 1, "ppid": 0, "pgid": 1, "uid": 0, "cpu": 0,
                 "name": "fictional-secret-name", "args": "fictional-secret-args"}]
        with patch.object(runner.os, "getsid", return_value=10):
            self.assertEqual(runner.classify_processes(rows, 10), (0, 2))
            result = runner.blocked_process_metadata(rows, 10)
        self.assertEqual(result["blockedProcessCount"], 2)
        selected = next(x for x in result["identities"] if x["pid"] == 11)
        self.assertEqual(selected["parentChain"][0]["pid"], 10)
        self.assertNotIn("fictional-secret", repr(result))

    def test_closed_cleanup_error_is_retained_without_real_children_or_signals(self):
        child = Mock()
        child.process.returncode = None
        child.process.pid = 777
        child.pgid = 777
        child.ownership = "unreaped"
        child.stop.side_effect = PermissionError(1, "fictional private exception")
        selector = Mock()
        selector.get_map.return_value = {}
        events = []
        with patch.object(runner, "OwnedChild", return_value=child), \
             patch.object(runner, "own_client_metadata", return_value=None), \
             patch.object(runner.selectors, "DefaultSelector", return_value=selector), \
             patch.object(runner.threading, "Timer"), \
             patch.object(runner.os, "set_blocking"), \
             patch.object(runner.os, "read", side_effect=BlockingIOError), \
             patch.object(runner.subprocess, "Popen", side_effect=AssertionError("no real spawn")), \
             patch.object(runner.os, "killpg", side_effect=AssertionError("no real signal")):
            _, result = runner.supervise(["not-executed"], 6, events.append,
                                        "mock-only", parse_protocol=False)
        self.assertEqual(result["status"], "cleanup-failure")
        self.assertEqual(result["cleanupException"], {"class": "PermissionError", "errno": 1})
        self.assertNotIn("fictional private", repr(events))

    def test_compile_only_one_baseline_compiler_zero_model_paths(self):
        with tempfile.TemporaryDirectory(prefix="noteonce-pure-test-") as d:
            base = Path(d)
            work = base / "noteonce-topic-order-mock"
            work.mkdir()
            clear = {"status": "clear", "reason": "clear"}
            with patch.object(runner, "BASE", base), \
                 patch.object(runner, "ACTIVE_RUN_DIR", None), \
                 patch.object(runner, "ACTIVE_WORK_DIRECTORY", None), \
                 patch.object(runner, "inspect_host", return_value=clear), \
                 patch.object(runner, "metadata", return_value=("/fixed/MacOSX27.2.sdk", {"event": "toolchain"})), \
                 patch.object(runner, "verify_files"), \
                 patch.object(runner.tempfile, "mkdtemp", return_value=str(work)), \
                 patch.object(runner, "supervise", return_value=(None, {"status": "compiled"})) as client, \
                 patch.object(runner.subprocess, "Popen", side_effect=AssertionError("no real spawn")), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(runner.run_experiment("fixed", compile_only=True), 0)
            self.assertEqual(client.call_count, 1)
            command = client.call_args.args[0]
            self.assertIn(str(base / "DevicePlan.baseline.snapshot.swift"), command)
            self.assertNotIn(str(base / "DevicePlan.topic-first.proposed.swift"), command)
            self.assertTrue((base / ".compile-only-started").exists())
            self.assertFalse((base / ".execution-started").exists())
            result = json.loads(next((base / "runs").glob("*/summary.json")).read_text())
            self.assertEqual(result["modelClientsStarted"], 0)
            self.assertEqual(result["modelGenerationAttempts"], 0)
            self.assertFalse(result["availabilityChecked"])

    def test_compile_only_requires_external_freeze_and_conflicting_modes_reject(self):
        for flags in [["--compile-only-after-handoff"],
                      ["--compile-only-after-handoff", "--execute-after-handoff"]]:
            with patch.object(runner.sys, "argv", ["runner.py"] + flags), \
                 patch.object(runner, "ACTIVE_RUN_DIR", None), \
                 patch.object(runner, "run_experiment", side_effect=AssertionError("no execution")), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(runner.main(), 4)


class ReapAwareNegativeTests(unittest.TestCase):
    def setUp(self):
        self.patches = [patch.object(runner.signal, "getsignal", return_value=signal.SIG_DFL),
                        patch.object(runner.os, "getpgrp", return_value=100),
                        patch.object(runner, "CANCEL_REQUESTED", False),
                        patch.object(runner, "disk_guard", return_value={"status": "clear", "reason": "clear"})]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def child(self, codes):
        process = Mock(pid=777, returncode=None)
        child = owned(process)
        values = iter(codes)
        def poll():
            self.assertTrue(child.lock.locked())
            code = next(values)
            if isinstance(code, BaseException): raise code
            process.returncode = code
            return code
        process.poll.side_effect = poll
        return child

    def test_exit_before_stop_no_signal_even_if_numeric_group_reused(self):
        child = self.child([0])
        with patch.object(runner.os, "killpg") as kill:
            child.stop()
            child.process.pid = 777  # Simulated reuse must not restore capability.
            child.stop()
        kill.assert_not_called()
        self.assertTrue(child.leader_exit_confirmed)
        self.assertFalse(child.registered)
        self.assertEqual(child.process.poll.call_count, 1)

    def test_exit_after_live_poll_and_eperm_requires_fresh_poll_exit(self):
        child = self.child([None, 0])
        with patch.object(runner.os, "killpg", side_effect=PermissionError(1, "private")) as kill:
            child.stop(grace=0)
            child.stop(grace=0)
        kill.assert_called_once_with(777, signal.SIGTERM)
        self.assertEqual(child.process.poll.call_count, 2)
        self.assertEqual(child.ownership, "reaped")
        self.assertEqual(child.signal_errors, [{"class": "PermissionError", "errno": 1, "signal": 15}])
        stages = [(x["stage"], x["outcome"]) for x in child.operations]
        self.assertLess(stages.index(("TERM", "os-error")),
                        stages.index(("poll", "reaped-capability-retired")))
        self.assertNotIn("private", repr(child.operations))

    def test_live_eperm_is_denied_not_exit_and_never_retries_signal(self):
        child = self.child([None, None, None])
        with patch.object(runner.os, "killpg", side_effect=PermissionError(1, "private")) as kill:
            with self.assertRaises(runner.Stop) as error: child.stop(grace=0)
            self.assertEqual(error.exception.reason, "signal-denied")
            with self.assertRaises(runner.Stop): child.stop()
        kill.assert_called_once_with(777, signal.SIGTERM)
        self.assertFalse(child.leader_exit_confirmed)
        self.assertEqual(child.ownership, "unreaped")
        self.assertTrue(child.signal_denied)
        self.assertFalse(child.signal_capability_retired)
        child.process.wait.assert_not_called()

    def test_esrch_with_live_poll_is_not_exit(self):
        child = self.child([None, None])
        with patch.object(runner.os, "killpg", side_effect=ProcessLookupError(3, "private")):
            with self.assertRaises(runner.Stop): child.stop(grace=0)
        self.assertEqual(child.ownership, "unreaped")
        self.assertTrue(child.signal_denied)
        self.assertFalse(child.leader_exit_confirmed)

    def test_exit_immediately_before_kill_skips_kill(self):
        child = self.child([None, 0])
        with patch.object(runner.os, "killpg") as kill: child.stop(grace=0)
        kill.assert_called_once_with(777, signal.SIGTERM)
        self.assertIn({"stage": "KILL", "outcome": "skipped-leader-reaped"}, child.operations)

    def test_kill_eperm_then_exit_is_observed_without_cached_retry(self):
        child = self.child([None, None, -15])
        with patch.object(runner.os, "killpg", side_effect=[None, PermissionError(1, "private")]) as kill:
            child.stop(grace=0)
            child.stop()
        self.assertEqual([x.args for x in kill.call_args_list], [(777, signal.SIGTERM), (777, signal.SIGKILL)])
        self.assertTrue(child.leader_exit_confirmed)
        self.assertEqual(child.ownership, "reaped")
        self.assertEqual(child.signal_errors[0]["signal"], 9)

    def test_kill_eperm_still_live_stays_denied(self):
        child = self.child([None, None, None, None])
        with patch.object(runner.os, "killpg", side_effect=[None, PermissionError(1, "private")]) as kill:
            with self.assertRaises(runner.Stop): child.stop(grace=0)
            with self.assertRaises(runner.Stop): child.stop()
        self.assertEqual(kill.call_count, 2)
        self.assertFalse(child.leader_exit_confirmed)
        self.assertEqual(child.ownership, "unreaped")
        self.assertTrue(child.signal_denied)

    def test_live_denial_later_poll_exit_retires_without_new_signal(self):
        child = self.child([None, None, 0])
        with patch.object(runner.os, "killpg", side_effect=PermissionError(1, "private")) as kill:
            with self.assertRaises(runner.Stop): child.stop(grace=0)
            self.assertFalse(child.signal_capability_retired)
            child.stop()
        kill.assert_called_once_with(777, signal.SIGTERM)
        self.assertTrue(child.signal_denied)
        self.assertTrue(child.leader_exit_confirmed)
        self.assertTrue(child.signal_capability_retired)
        self.assertEqual(child.ownership, "reaped")

    def test_poll_error_loses_capability_with_zero_signal(self):
        child = self.child([OSError(5, "private")])
        with patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop()
            child.stop()
        kill.assert_not_called()
        self.assertEqual(child.ownership, "lost")
        self.assertEqual(child.poll_exception, {"class": "OSError", "errno": 5})
        self.assertNotIn("private", repr(child.operations))

    def test_invalid_poll_result_retires_without_signal(self):
        child = self.child([False])
        with patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop()
        kill.assert_not_called()
        self.assertEqual(child.ownership, "lost")
        self.assertTrue(child.signal_capability_retired)

    def test_external_returncode_before_poll_is_unknown_not_owned_exit(self):
        child = self.child([])
        child.process.returncode = 0
        with patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop()
        child.process.poll.assert_not_called()
        kill.assert_not_called()
        self.assertFalse(child.leader_exit_confirmed)

    def test_external_returncode_change_during_live_poll_forbids_signal(self):
        child = self.child([])
        def external_change(): child.process.returncode = 0
        child.process.poll.side_effect = external_change
        with patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop()
        kill.assert_not_called()
        self.assertFalse(child.leader_exit_confirmed)

    def test_nondefault_sigchld_after_live_poll_forbids_signal(self):
        child = self.child([None])
        with patch.object(runner.signal, "getsignal", side_effect=[signal.SIG_DFL, signal.SIG_IGN]), \
                patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop()
        kill.assert_not_called()

    def test_signal_zero_is_never_an_exit_test(self):
        child = self.child([])
        with child.lock, patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child._signal_locked(0)
        kill.assert_not_called()
        child.process.poll.assert_not_called()

    def test_final_wait_timeout_never_restores_signal_capability(self):
        child = self.child([None, None])
        child.process.wait.side_effect = subprocess.TimeoutExpired("not-output", 3)
        with patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop(grace=0)
            child.stop()
        self.assertEqual(kill.call_count, 2)
        self.assertEqual(child.ownership, "retired-unreaped")
        self.assertFalse(child.leader_exit_confirmed)
        self.assertTrue(child.signal_capability_retired)

    def test_final_wait_invalid_result_is_not_exit_proof(self):
        child = self.child([None, None])
        child.process.wait.return_value = None
        with patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop(grace=0)
            child.stop()
        self.assertEqual(kill.call_count, 2)
        self.assertEqual(child.ownership, "lost")
        self.assertFalse(child.leader_exit_confirmed)

    def test_unknown_returncode_before_final_wait_is_not_trusted(self):
        child = self.child([None, None])
        def signal_send(_group, number):
            if number == signal.SIGKILL: child.process.returncode = 0
        with patch.object(runner.os, "killpg", side_effect=signal_send):
            with self.assertRaises(runner.Stop): child.stop(grace=0)
        child.process.wait.assert_not_called()
        self.assertFalse(child.leader_exit_confirmed)

    def test_watchdog_and_main_share_atomic_poll_retire_lock(self):
        child = self.child([])
        entered, proceed = threading.Event(), threading.Event()
        errors = []
        def poll():
            self.assertTrue(child.lock.locked())
            entered.set()
            if not proceed.wait(2): raise RuntimeError("mock deadline")
            child.process.returncode = 0
            return 0
        child.process.poll.side_effect = poll
        def stop():
            try: child.stop(grace=0)
            except BaseException as error: errors.append(type(error).__name__)
        with patch.object(runner.os, "killpg") as kill:
            first, second = threading.Thread(target=stop), threading.Thread(target=stop)
            first.start()
            self.assertTrue(entered.wait(2))
            second.start()
            proceed.set()
            first.join(2); second.join(2)
        self.assertFalse(first.is_alive()); self.assertFalse(second.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(child.process.poll.call_count, 1)
        kill.assert_not_called()
        self.assertTrue(child.signal_capability_retired)

    def test_leader_exit_never_claims_descendant_cleanup_or_uses_old_group(self):
        child = self.child([0])
        with patch.object(runner.os, "killpg") as kill:
            child.stop(); child.stop()
        kill.assert_not_called()
        self.assertIn("unverified", child.descendants_status)
        self.assertFalse(hasattr(child, "_group_exists"))
        descendant = {"pid": 888, "ppid": 1, "pgid": 777, "uid": 501, "cpu": 0,
                      "name": "swift-frontend", "args": ""}
        # A fresh resource check has no stale ignored PGID. It must still block
        # the next native action while a known compiler descendant remains.
        with patch.object(runner, "pressure_level", return_value=1), \
             patch.object(runner, "process_rows", return_value=[descendant]), \
             patch.object(runner, "read_tool", return_value='{"devices":{}}'), \
             patch.object(runner.os, "getsid", return_value=777):
            post = runner.inspect_host()
        self.assertEqual(post["status"], "blocked")
        self.assertEqual(post["reason"], "native-heavy")
        self.assertEqual(post["foreignNativeHeavyCount"], 1)

    def test_operation_log_is_bounded(self):
        child = self.child([])
        for _ in range(300): child._record_operation("poll", "live")
        self.assertEqual(len(child.operations), 256)
        self.assertTrue(child.operations_truncated)

    def test_unknown_ownership_and_retirement_flags_forbid_all_signals(self):
        for value in ["lost", "retired", "denied", "reaped"]:
            child = self.child([])
            child.ownership = value
            with patch.object(runner.os, "killpg") as kill:
                with self.assertRaises(runner.Stop): child.stop()
            kill.assert_not_called()
            child.process.poll.assert_not_called()


class RetainedDirectoryTests(unittest.TestCase):
    def check_directory(self, exit_confirmed, fault, exception=False):
        with tempfile.TemporaryDirectory(prefix="noteonce-pure-retention-") as d:
            run = Path(d) / "run"
            run.mkdir()
            work = Path(d) / "noteonce-topic-order-mock"
            work.mkdir()
            marker = work / "fixed-cache-marker"
            marker.write_text("fictional")
            child = Mock(leader_exit_confirmed=exit_confirmed, signal_errors=fault,
                         poll_exception=None, reap_exception=None, signal_denied=bool(fault),
                         signal_uncertain=False, cleanup_fault_latched=False, spawn_exception=None)
            events = []
            with patch.object(runner, "OWNED_CHILDREN", []), \
                 patch.object(runner, "ACTIVE_WORK_DIRECTORY", None), \
                 patch.object(runner.tempfile, "mkdtemp", return_value=str(work)):
                directory = runner.RetainedWorkDirectory(run, events.append)
                directory.__enter__()
                runner.OWNED_CHILDREN.append(child)
                directory.__exit__(RuntimeError if exception else None, None, None)
            self.assertTrue(marker.exists())
            private = run / "working-directory-owner.private.json"
            self.assertEqual(private.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(private.read_text())["path"], str(work))
            record = json.loads((run / "working-directory-status.json").read_text())
            self.assertFalse(record["automaticDeletion"])
            self.assertTrue(record["separateCleanupReviewRequired"])
            self.assertNotIn(str(Path(d)), repr(events))
            return record

    def test_live_denied_client_quarantines_without_deleting_cache(self):
        record = self.check_directory(False, [{"class": "PermissionError", "errno": 1}])
        self.assertEqual(record["status"], "QUARANTINED_EXIT_UNVERIFIED")

    def test_known_leader_exit_still_waits_independent_resource_and_cleanup_review(self):
        record = self.check_directory(True, [])
        self.assertEqual(record["status"], "RETAINED_PENDING_INDEPENDENT_RESOURCE_CHECK")

    def test_unknown_supervisor_exception_quarantines_even_when_leader_exit_known(self):
        record = self.check_directory(True, [], exception=True)
        self.assertEqual(record["status"], "QUARANTINED_EXIT_UNVERIFIED")

    def test_cleanup_fault_remains_quarantined_after_observed_exit(self):
        record = self.check_directory(True, [{"class": "PermissionError", "errno": 1}])
        self.assertEqual(record["status"], "QUARANTINED_CLEANUP_FAULT")

    def test_exit_zero_with_signal_error_is_never_compiled(self):
        child = Mock()
        child.process.pid = 777
        child.process.returncode = 0
        child.pgid = 777
        child.ownership = "reaped"
        child.leader_exit_confirmed = True
        child.signal_capability_retired = True
        child.signal_denied = False
        child.signal_errors = [{"class": "PermissionError", "errno": 1, "signal": 15}]
        child.poll_exception = child.reap_exception = None
        child.operations = []
        child.operations_truncated = False
        selector = Mock()
        selector.get_map.return_value = {}
        with patch.object(runner, "OwnedChild", return_value=child), \
             patch.object(runner, "own_client_metadata", return_value=None), \
             patch.object(runner.selectors, "DefaultSelector", return_value=selector), \
             patch.object(runner.threading, "Timer"), \
             patch.object(runner.os, "set_blocking"), \
             patch.object(runner.os, "read", side_effect=BlockingIOError), \
             patch.object(runner.subprocess, "Popen", side_effect=AssertionError("no real spawn")), \
             patch.object(runner.os, "killpg", side_effect=AssertionError("no real signal")):
            _, result = runner.supervise(["not-executed"], 6, lambda _: None,
                                        "mock-known-exit-with-error", parse_protocol=False)
        self.assertEqual(result["exitCode"], 0)
        self.assertEqual(result["status"], "cleanup-failure")


class DiskGuardTests(unittest.TestCase):
    def inspect(self, base_bytes, work_bytes, same_volume=False, active=True):
        base = Path("/fixed/base")
        work = Path("/fixed/work" if active else "/fixed/temp")
        def stat(path): return Mock(st_dev=11 if same_volume or Path(path) == base else 22)
        def space(path):
            return Mock(f_bavail=base_bytes if Path(path) == base else work_bytes, f_frsize=1)
        with patch.object(runner, "BASE", base), \
             patch.object(runner, "ACTIVE_WORK_DIRECTORY", work if active else None), \
             patch.object(runner.tempfile, "gettempdir", return_value="/fixed/temp"), \
             patch.object(runner.os, "stat", side_effect=stat), \
             patch.object(runner.os, "statvfs", side_effect=space) as reads:
            result = runner.disk_guard()
        return result, [Path(x.args[0]) for x in reads.call_args_list]

    def test_actual_work_volume_low_blocks_even_when_base_has_space(self):
        result, _ = self.inspect(10 * 2 ** 30, runner.MIN_FREE_DISK_BYTES - 1)
        self.assertEqual(result["reason"], "disk-space")
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["BASE"]["volumeDevice"], 11)
        self.assertEqual(result["work"]["volumeDevice"], 22)

    def test_base_low_blocks_even_when_work_volume_has_space(self):
        result, _ = self.inspect(runner.MIN_FREE_DISK_BYTES - 1, 10 * 2 ** 30)
        self.assertEqual(result["status"], "blocked")

    def test_exact_threshold_passes_but_one_byte_below_never_rounds_to_pass(self):
        exact, _ = self.inspect(runner.MIN_FREE_DISK_BYTES, runner.MIN_FREE_DISK_BYTES)
        lower, _ = self.inspect(runner.MIN_FREE_DISK_BYTES, runner.MIN_FREE_DISK_BYTES - 1)
        self.assertEqual(exact["status"], "clear")
        self.assertEqual(lower["status"], "blocked")
        self.assertEqual(lower["work"]["availableBytes"], runner.MIN_FREE_DISK_BYTES - 1)

    def test_same_device_still_measures_both_paths(self):
        result, paths = self.inspect(5 * 2 ** 30, 4 * 2 ** 30, same_volume=True)
        self.assertEqual(result["status"], "clear")
        self.assertEqual(paths, [Path("/fixed/base"), Path("/fixed/work")])
        self.assertEqual(result["BASE"]["volumeDevice"], result["work"]["volumeDevice"])

    def test_unknown_space_blocks_and_hides_exception_message(self):
        with patch.object(runner.os, "stat", side_effect=PermissionError(1, "private filesystem path")):
            result = runner.disk_guard()
        self.assertEqual(result["reason"], "disk-unknown")
        self.assertEqual(result["exception"], {"class": "PermissionError", "errno": 1})
        self.assertNotIn("private filesystem", repr(result))

    def test_preflight_temp_parent_and_actual_owned_directory_are_distinct_targets(self):
        before, paths_before = self.inspect(5 * 2 ** 30, 5 * 2 ** 30, active=False)
        after, paths_after = self.inspect(5 * 2 ** 30, 5 * 2 ** 30, active=True)
        self.assertEqual(before["workLocation"], "system-temp-parent")
        self.assertEqual(after["workLocation"], "active-owned-workdir")
        self.assertEqual(paths_before[-1], Path("/fixed/temp"))
        self.assertEqual(paths_after[-1], Path("/fixed/work"))

    def test_invalid_statvfs_values_are_unknown_not_clear(self):
        with patch.object(runner.os, "stat", return_value=Mock(st_dev=11)), \
             patch.object(runner.os, "statvfs", return_value=Mock(f_bavail=100, f_frsize=0)):
            result = runner.disk_guard()
        self.assertEqual(result["reason"], "disk-unknown")

    def test_low_disk_monitor_stops_before_process_inventory_and_cleans_only_mock_child(self):
        child = Mock()
        child.process.pid = child.pgid = 777
        child.process.returncode = -15
        child.ownership = "reaped"
        child.leader_exit_confirmed = child.signal_capability_retired = True
        child.signal_denied = False
        child.signal_errors = child.operations = []
        child.poll_exception = child.reap_exception = None
        child.operations_truncated = False
        selector = Mock()
        selector.get_map.return_value = {11: "fake"}
        low = {"status": "blocked", "reason": "disk-space"}
        events = []
        with patch.object(runner, "OwnedChild", return_value=child), \
             patch.object(runner, "own_client_metadata", return_value=None), \
             patch.object(runner, "pressure_level", return_value=1), \
             patch.object(runner, "disk_guard", return_value=low), \
             patch.object(runner.selectors, "DefaultSelector", return_value=selector), \
             patch.object(runner.threading, "Timer"), \
             patch.object(runner.os, "set_blocking"), \
             patch.object(runner.os, "read", side_effect=BlockingIOError), \
             patch.object(runner.subprocess, "Popen", side_effect=AssertionError("no real spawn")), \
             patch.object(runner.os, "killpg", side_effect=AssertionError("no real signal")):
            guard = Mock(side_effect=AssertionError("disk must block before inventory"))
            _, result = runner.supervise(["not-executed"], 6, events.append,
                                        "mock-low-disk", parse_protocol=False, guard=guard)
        self.assertEqual(result["status"], "disk-space")
        guard.assert_not_called()
        child.stop.assert_called_once()

    def test_preflight_low_disk_starts_zero_clients_or_markers(self):
        with tempfile.TemporaryDirectory(prefix="noteonce-pure-disk-") as d:
            base = Path(d)
            with patch.object(runner, "BASE", base), \
                 patch.object(runner, "pressure_level", return_value=1), \
                 patch.object(runner, "disk_guard", return_value={"status": "blocked", "reason": "disk-space"}), \
                 patch.object(runner, "process_rows", side_effect=AssertionError("no inventory")), \
                 patch.object(runner, "metadata", side_effect=AssertionError("no native metadata")), \
                 patch.object(runner, "supervise", side_effect=AssertionError("no client")), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(runner.run_experiment("not-used", compile_only=True), 3)
            self.assertFalse((base / ".compile-only-started").exists())

    def test_stage_actual_work_disk_low_starts_zero_compilers_and_retains_directory(self):
        with tempfile.TemporaryDirectory(prefix="noteonce-pure-stage-") as d:
            base = Path(d)
            work = base / "noteonce-topic-order-mock"
            work.mkdir()
            with patch.object(runner, "BASE", base), \
                 patch.object(runner, "ACTIVE_RUN_DIR", None), \
                 patch.object(runner, "ACTIVE_WORK_DIRECTORY", None), \
                 patch.object(runner, "OWNED_CHILDREN", []), \
                 patch.object(runner, "pressure_level", return_value=1), \
                 patch.object(runner, "disk_guard", side_effect=[{"status": "clear", "reason": "clear"},
                     {"status": "blocked", "reason": "disk-space"}]), \
                 patch.object(runner, "process_rows", return_value=[]), \
                 patch.object(runner, "read_tool", return_value='{"devices":{}}'), \
                 patch.object(runner, "metadata", return_value=("/fixed/MacOSX27.2.sdk", {"event": "toolchain"})), \
                 patch.object(runner, "verify_files"), \
                 patch.object(runner.tempfile, "mkdtemp", return_value=str(work)), \
                 patch.object(runner, "supervise", side_effect=AssertionError("no compiler")) as client, \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(runner.run_experiment("fixed", compile_only=True), 3)
            client.assert_not_called()
            self.assertTrue(work.exists())
            self.assertTrue(next((base / "runs").glob("*/working-directory-status.json")).exists())


class DeferredCancellationTests(unittest.TestCase):
    def setUp(self):
        self.patches = [patch.object(runner, "CANCEL_REQUESTED", False),
                        patch.object(runner, "OWNED_CHILDREN", []),
                        patch.object(runner, "ACTIVE_RUN_DIR", None),
                        patch.object(runner.signal, "getsignal", return_value=signal.SIG_DFL),
                        patch.object(runner.signal, "signal"),
                        patch.object(runner.os, "getpgrp", return_value=100)]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def test_real_handler_functions_are_idempotent_flag_only_and_do_not_raise(self):
        for number in [signal.SIGTERM, signal.SIGINT, signal.SIGTERM]:
            runner.request_cancel(number, None)
            self.assertTrue(runner.CANCEL_REQUESTED)
        tree = ast.parse((runner.BASE / "runner.py").read_text())
        handler = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "request_cancel")
        self.assertFalse(any(isinstance(x, ast.Raise) for x in ast.walk(handler)))
        self.assertFalse(any(isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)
                             and x.func.attr == "pthread_sigmask" for x in ast.walk(tree)))

    def test_pending_cancel_before_constructor_spawns_nothing(self):
        runner.request_cancel(signal.SIGTERM, None)
        with patch.object(runner.subprocess, "Popen") as spawn:
            with self.assertRaises(runner.Stop): runner.OwnedChild(["not-executed"])
        spawn.assert_not_called()
        self.assertEqual(runner.OWNED_CHILDREN, [])

    def test_cancel_inside_spawn_completes_registry_and_lease_before_checkpoint(self):
        process = Mock(pid=777, returncode=None)
        def spawn(*_args, **kwargs):
            self.assertTrue(kwargs["start_new_session"])
            self.assertEqual(len(runner.OWNED_CHILDREN), 1)
            holder = runner.OWNED_CHILDREN[0]
            self.assertFalse(holder.registered)
            self.assertIsNone(holder.process)
            runner.request_cancel(signal.SIGTERM, None)
            return process
        with patch.object(runner.subprocess, "Popen", side_effect=spawn):
            child = runner.OwnedChild(["not-executed"])
        self.assertTrue(child.registered)
        self.assertEqual(child.spawn_phase, "leased")
        self.assertIs(runner.OWNED_CHILDREN[0], child)
        self.assertIs(child.process, process)
        with self.assertRaises(runner.Stop): runner.cancellation_checkpoint()
        def poll_exit():
            process.returncode = 0
            return 0
        process.poll.side_effect = poll_exit
        with patch.object(runner.os, "killpg") as kill:
            child.stop()  # Cleanup must run even while cancellation is pending.
        kill.assert_not_called()
        self.assertTrue(child.leader_exit_confirmed)

    def test_handler_at_original_post_popen_gap_never_raises_and_registration_completes(self):
        process = Mock(pid=777, returncode=None)
        source = (runner.BASE / "runner.py").read_text().splitlines()
        target = next(i + 1 for i, text in enumerate(source) if text.strip() == "self.pgid = self.process.pid")
        hits = []
        prior = sys.gettrace()
        def trace(frame, event, _arg):
            if frame.f_code.co_filename == runner.__file__ and event == "line" and frame.f_lineno == target:
                self.assertEqual(len(runner.OWNED_CHILDREN), 1)
                runner.request_cancel(signal.SIGTERM, None)
                hits.append(1)
            return trace
        with patch.object(runner.subprocess, "Popen", return_value=process):
            try:
                sys.settrace(trace)
                child = runner.OwnedChild(["not-executed"])
            finally:
                sys.settrace(prior)
        self.assertEqual(hits, [1])
        self.assertTrue(child.registered)
        self.assertEqual(child.spawn_phase, "leased")
        self.assertIs(runner.OWNED_CHILDREN[0], child)

    def test_spawn_exception_retains_inert_holder_and_never_signals_unknown_pid(self):
        with patch.object(runner.subprocess, "Popen", side_effect=RuntimeError("private")):
            with self.assertRaises(RuntimeError): runner.OwnedChild(["not-executed"])
        self.assertEqual(len(runner.OWNED_CHILDREN), 1)
        child = runner.OWNED_CHILDREN[0]
        self.assertIsNone(child.process)
        self.assertFalse(child.registered)
        self.assertFalse(child.leader_exit_confirmed)
        self.assertTrue(child.cleanup_fault_latched)
        with patch.object(runner.os, "killpg") as kill: child.stop()
        kill.assert_not_called()
        self.assertNotIn("private", repr(child.spawn_exception))

    def test_unexpected_exception_after_popen_is_tracked_but_grants_no_cached_signal(self):
        process = Mock(pid=777, returncode=None)
        source = (runner.BASE / "runner.py").read_text().splitlines()
        target = next(i + 1 for i, text in enumerate(source) if text.strip() == "self.pgid = self.process.pid")
        prior = sys.gettrace()
        def trace(frame, event, _arg):
            if frame.f_code.co_filename == runner.__file__ and event == "line" and frame.f_lineno == target:
                raise runner.Stop("interrupted")
            return trace
        with patch.object(runner.subprocess, "Popen", return_value=process):
            try:
                sys.settrace(trace)
                with self.assertRaises(runner.Stop): runner.OwnedChild(["not-executed"])
            finally:
                sys.settrace(prior)
        self.assertEqual(len(runner.OWNED_CHILDREN), 1)
        holder = runner.OWNED_CHILDREN[0]
        self.assertIs(holder.process, process)
        self.assertFalse(holder.registered)
        self.assertFalse(holder.leader_exit_confirmed)
        self.assertTrue(holder.signal_capability_retired)
        receipt = runner.owned_final_status(holder)
        self.assertEqual(receipt["pid"], 777)
        self.assertIsNone(receipt["pgid"])
        self.assertFalse(receipt["registered"])
        self.assertFalse(receipt["leaderExitConfirmed"])
        self.assertEqual(receipt["spawnPhase"], "spawn-error-ownership-unverified")
        with patch.object(runner.os, "killpg") as kill: holder.stop()
        kill.assert_not_called()

    def main_context(self):
        return patch.object(runner.sys, "argv", ["runner.py", "--compile-only-after-handoff", "--freeze-sha256", "fixed"])

    def test_main_installs_flag_handlers_and_restores_term_and_int_after_cancel(self):
        term_original, int_original = Mock(), Mock()
        def getsignal(number):
            return term_original if number == signal.SIGTERM else int_original
        def execute(*_args, **_kwargs):
            runner.request_cancel(signal.SIGINT, None)
            return 0
        with self.main_context(), \
             patch.object(runner, "verify_files", return_value=("fixed", [])), \
             patch.object(runner.signal, "getsignal", side_effect=getsignal), \
             patch.object(runner.signal, "signal") as install, \
             patch.object(runner, "run_experiment", side_effect=execute), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 4)
        self.assertEqual([x.args for x in install.call_args_list], [
            (signal.SIGTERM, runner.request_cancel), (signal.SIGINT, runner.request_cancel),
            (signal.SIGINT, int_original), (signal.SIGTERM, term_original)])

    def test_pending_cancel_main_starts_zero_experiments(self):
        runner.request_cancel(signal.SIGTERM, None)
        with self.main_context(), \
             patch.object(runner, "verify_files", return_value=("fixed", [])), \
             patch.object(runner, "run_experiment") as experiment, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 4)
        experiment.assert_not_called()

    def test_cancellation_during_final_cleanup_cannot_return_success(self):
        child = Mock()
        child.stop.side_effect = lambda: runner.request_cancel(signal.SIGTERM, None)
        runner.OWNED_CHILDREN.append(child)
        with self.main_context(), \
             patch.object(runner, "verify_files", return_value=("fixed", [])), \
             patch.object(runner, "run_experiment", return_value=0), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(), 4)
        child.stop.assert_called_once()

    def test_handler_restore_after_experiment_exception(self):
        originals = {signal.SIGTERM: Mock(), signal.SIGINT: Mock()}
        with self.main_context(), \
             patch.object(runner, "verify_files", return_value=("fixed", [])), \
             patch.object(runner.signal, "getsignal", side_effect=lambda n: originals[n]), \
             patch.object(runner.signal, "signal") as install, \
             patch.object(runner, "run_experiment", side_effect=RuntimeError("private")), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(runner.main(), 4)
        self.assertEqual(install.call_args_list[-2].args, (signal.SIGINT, originals[signal.SIGINT]))
        self.assertEqual(install.call_args_list[-1].args, (signal.SIGTERM, originals[signal.SIGTERM]))
        self.assertNotIn("private", output.getvalue())

    def test_diagnostic_file_io_failure_does_not_skip_both_handler_restores(self):
        originals = {signal.SIGTERM: Mock(), signal.SIGINT: Mock()}
        broken_run = Mock()
        broken_file = Mock()
        broken_file.open.side_effect = PermissionError(1, "private filesystem")
        broken_run.__truediv__ = Mock(return_value=broken_file)
        with self.main_context(), \
             patch.object(runner, "ACTIVE_RUN_DIR", broken_run), \
             patch.object(runner, "verify_files", return_value=("fixed", [])), \
             patch.object(runner.signal, "getsignal", side_effect=lambda n: originals[n]), \
             patch.object(runner.signal, "signal") as install, \
             patch.object(runner, "run_experiment", side_effect=RuntimeError("private")), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(runner.main(), 4)
        self.assertEqual(install.call_args_list[-2].args, (signal.SIGINT, originals[signal.SIGINT]))
        self.assertEqual(install.call_args_list[-1].args, (signal.SIGTERM, originals[signal.SIGTERM]))
        self.assertNotIn("private", output.getvalue())

    def test_read_tool_observes_cancel_on_return_and_starts_no_next_tool(self):
        def tool(*_args, **_kwargs):
            runner.request_cancel(signal.SIGTERM, None)
            return Mock(returncode=0, stdout=b"fixed")
        with patch.object(runner.subprocess, "run", side_effect=tool) as call:
            with self.assertRaises(runner.Stop): runner.read_tool(["not-executed"])
            with self.assertRaises(runner.Stop): runner.read_tool(["also-not-executed"])
        self.assertEqual(call.call_count, 1)

    def test_eof_then_cancel_still_cleans_and_never_compiled(self):
        child = owned(Mock(pid=777, returncode=0))
        child.ownership = "reaped"
        child.leader_exit_confirmed = child.signal_capability_retired = True
        child.registered = False
        child.stop = Mock(side_effect=lambda **_: runner.request_cancel(signal.SIGTERM, None))
        selector = Mock()
        selector.get_map.return_value = {}
        with patch.object(runner, "OwnedChild", return_value=child), \
             patch.object(runner, "own_client_metadata", return_value=None), \
             patch.object(runner.selectors, "DefaultSelector", return_value=selector), \
             patch.object(runner.threading, "Timer"), \
             patch.object(runner.os, "set_blocking"), \
             patch.object(runner.os, "read", side_effect=BlockingIOError):
            _, result = runner.supervise(["not-executed"], 6, lambda _: None,
                                        "mock-eof-cancel", parse_protocol=False)
        self.assertEqual(result["status"], "cancelled")
        child.stop.assert_called_once()


class InterruptedSignalTests(unittest.TestCase):
    def setUp(self):
        self.patches = [patch.object(runner, "CANCEL_REQUESTED", False),
                        patch.object(runner.signal, "getsignal", return_value=signal.SIG_DFL),
                        patch.object(runner.os, "getpgrp", return_value=100)]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def test_term_and_kill_log_interruptions_never_replay_any_stage(self):
        for stage, outcome in [("TERM", "start"), ("TERM", "sent"), ("TERM", "os-error"),
                               ("KILL", "sent"), ("KILL", "os-error")]:
            with self.subTest(stage=stage, outcome=outcome):
                child = owned(Mock(pid=777, returncode=None))
                original = child._record_operation
                fired = []
                def record(s, o, **kwargs):
                    original(s, o, **kwargs)
                    if (s, o) == (stage, outcome) and not fired:
                        fired.append(1)
                        raise runner.Stop("interrupted")
                child._record_operation = record
                def syscall(_group, number):
                    if outcome == "os-error" and ((stage == "TERM" and number == signal.SIGTERM)
                            or (stage == "KILL" and number == signal.SIGKILL)):
                        raise PermissionError(1, "private")
                with patch.object(runner.os, "killpg", side_effect=syscall) as kill:
                    with self.assertRaises(runner.Stop): child.stop(grace=0)
                    count = kill.call_count
                    with self.assertRaises(runner.Stop): child.stop(grace=0)
                    self.assertEqual(kill.call_count, count)
                self.assertEqual(fired, [1])
                self.assertTrue(child.signal_uncertain)
                self.assertTrue(child.cleanup_fault_latched)
                self.assertTrue(child.signal_attempts[stage])

    def test_syscall_baseexception_leaves_poll_only_and_permanent_fault(self):
        child = owned(Mock(pid=777, returncode=None))
        with patch.object(runner.os, "killpg", side_effect=KeyboardInterrupt) as kill:
            with self.assertRaises(KeyboardInterrupt): child.stop(grace=0)
            with self.assertRaises(runner.Stop): child.stop(grace=0)
        kill.assert_called_once_with(777, signal.SIGTERM)
        self.assertTrue(child.signal_uncertain)
        self.assertTrue(child.cleanup_fault_latched)

    def test_successful_term_then_outer_stop_interruption_cannot_resend_term(self):
        child = owned(Mock(pid=777, returncode=None))
        with patch.object(runner.time, "sleep", side_effect=runner.Stop("interrupted")), \
             patch.object(runner.os, "killpg") as kill:
            with self.assertRaises(runner.Stop): child.stop(grace=2)
            with self.assertRaises(runner.Stop): child.stop(grace=0)
        kill.assert_called_once_with(777, signal.SIGTERM)
        self.assertTrue(child.cleanup_fault_latched)

    def test_lost_and_reaped_states_revoke_before_diagnostic_can_interrupt(self):
        for mode in ["external-returncode", "poll-error", "poll-reaped"]:
            with self.subTest(mode=mode):
                child = owned(Mock(pid=777, returncode=None))
                if mode == "external-returncode": child.process.returncode = 0
                if mode == "poll-error": child.process.poll.side_effect = OSError(5, "private")
                if mode == "poll-reaped":
                    def poll(): child.process.returncode = 0; return 0
                    child.process.poll.side_effect = poll
                original = child._record_operation
                def record(stage, outcome, **kwargs):
                    original(stage, outcome, **kwargs)
                    if (stage, outcome) in {("lease", "rejected"), ("poll", "error"),
                                             ("poll", "reaped-capability-retired")}:
                        raise runner.Stop("interrupted")
                child._record_operation = record
                with patch.object(runner.os, "killpg") as kill:
                    with self.assertRaises(runner.Stop): child.stop(grace=0)
                    child.stop(grace=0)
                kill.assert_not_called()
                self.assertFalse(child.registered)
                self.assertTrue(child.signal_capability_retired)

    def test_latched_fault_without_error_row_cannot_compile_even_after_exit_zero(self):
        child = owned(Mock(pid=777, returncode=0))
        child.registered = False
        child.ownership = "reaped"
        child.leader_exit_confirmed = child.signal_capability_retired = True
        child.cleanup_fault_latched = True
        child.stop = Mock()
        selector = Mock()
        selector.get_map.return_value = {}
        with patch.object(runner, "OwnedChild", return_value=child), \
             patch.object(runner, "own_client_metadata", return_value=None), \
             patch.object(runner.selectors, "DefaultSelector", return_value=selector), \
             patch.object(runner.threading, "Timer"), \
             patch.object(runner.os, "set_blocking"), \
             patch.object(runner.os, "read", side_effect=BlockingIOError):
            _, result = runner.supervise(["not-executed"], 6, lambda _: None,
                                        "mock-latched-fault", parse_protocol=False)
        self.assertEqual(result["exitCode"], 0)
        self.assertEqual(result["signalErrors"], [])
        self.assertTrue(result["cleanupFaultLatched"])
        self.assertEqual(result["status"], "cleanup-failure")


class ResourceAccountingTests(unittest.TestCase):
    def setUp(self):
        self.patches = [patch.object(runner, "CANCEL_REQUESTED", False),
                        patch.object(runner, "OWNED_CHILDREN", []),
                        patch.object(runner.signal, "getsignal", return_value=signal.SIG_DFL),
                        patch.object(runner.os, "getuid", return_value=501),
                        patch.object(runner.os, "getpgrp", return_value=100),
                        patch.object(runner.os, "getpgid", return_value=777),
                        patch.object(runner.os, "getsid", return_value=777)]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)
        self.owner = owned(Mock(pid=777, returncode=None))
        runner.OWNED_CHILDREN.append(self.owner)

    def row(self, name="swift-frontend", pid=888, group=888, uid=501, args="", cpu=0.1):
        return {"pid": pid, "ppid": 777, "pgid": group, "uid": uid, "name": name,
                "args": args, "cpu": cpu, "startLocalCalendar": [2026, 12, 21, 13, 38, 49]}

    def test_fresh_same_sid_swift_different_group_is_resource_only(self):
        def sid(pid):
            self.assertTrue(self.owner.lock.locked())
            return 777
        with patch.object(runner.os, "getsid", side_effect=sid), \
             patch.object(runner.os, "killpg", side_effect=AssertionError("resource accounting cannot signal")):
            result = runner.account_processes([self.row()], self.owner, "compile-baseline")
        self.assertEqual(result["ownedCompilerResourceCount"], 1)
        self.assertEqual(result["foreignNativeHeavyCount"], 0)
        item = result["ownedCompilerResources"][0]
        self.assertEqual(item["pgid"], 888)
        self.assertEqual(item["sid"], 777)
        self.assertFalse(item["signalAuthorityGranted"])
        self.owner.process.poll.assert_not_called()
        self.owner.process.wait.assert_not_called()

    def test_only_two_compile_roles_are_eligible(self):
        for role in ["compile-baseline", "compile-topic-first"]:
            self.assertEqual(runner.account_processes([self.row()], self.owner, role)["ownedCompilerResourceCount"], 1)
        for role in [None, "baseline-1", "topic-first-2", "other", 777]:
            result = runner.account_processes([self.row()], self.owner, role)
            self.assertEqual(result["ownedCompilerResourceCount"], 0)
            self.assertEqual(result["foreignNativeHeavyCount"], 1)

    def test_numeric_group_and_sid_without_genuine_owner_are_not_authority(self):
        for alleged in [None, 777, Mock()]:
            result = runner.account_processes([self.row(group=777)], alleged, "compile-baseline")
            self.assertEqual(result["ownedCompilerResourceCount"], 0)
            self.assertEqual(result["foreignNativeHeavyCount"], 1)

    def test_unregistered_clone_with_same_numbers_is_not_owner(self):
        clone = owned(Mock(pid=777, returncode=None))
        result = runner.account_processes([self.row()], clone, "compile-baseline")
        self.assertFalse(result["ownerLease"]["eligible"])
        self.assertEqual(result["foreignNativeHeavyCount"], 1)

    def test_retired_reaped_lost_lease_never_hides_old_same_sid(self):
        for state in ["reaped", "retired", "retired-unreaped", "lost", "spawning"]:
            self.owner.ownership = state
            result = runner.account_processes([self.row()], self.owner, "compile-baseline")
            self.assertEqual(result["ownedCompilerResourceCount"], 0)
            self.assertEqual(result["foreignNativeHeavyCount"], 1)

    def test_retirement_flag_and_external_returncode_forbid_exemption(self):
        self.owner.signal_capability_retired = True
        self.assertEqual(runner.classify_processes([self.row()], self.owner, "compile-baseline"), (0, 1))
        self.owner.signal_capability_retired = False
        self.owner.process.returncode = 0
        self.assertEqual(runner.classify_processes([self.row()], self.owner, "compile-baseline"), (0, 1))

    def test_pending_or_faulted_signal_lease_does_not_exempt(self):
        for field in ["cleanup_fault_latched", "signal_uncertain", "signal_denied", "signal_inflight", "wait_started"]:
            setattr(self.owner, field, True)
            self.assertEqual(runner.classify_processes([self.row()], self.owner, "compile-baseline"), (0, 1))
            setattr(self.owner, field, False)
        self.owner.signal_attempts["TERM"] = True
        self.assertEqual(runner.classify_processes([self.row()], self.owner, "compile-baseline"), (0, 1))

    def test_owner_session_and_current_group_must_match_reserved_leader(self):
        with patch.object(runner.os, "getsid", side_effect=lambda pid: 999 if pid == 777 else 777):
            self.assertEqual(runner.classify_processes([self.row()], self.owner, "compile-baseline"), (0, 1))
        with patch.object(runner.os, "getpgid", return_value=999):
            self.assertEqual(runner.classify_processes([self.row()], self.owner, "compile-baseline"), (0, 1))

    def test_nondefault_sigchld_cannot_exempt(self):
        with patch.object(runner.signal, "getsignal", return_value=signal.SIG_IGN):
            self.assertEqual(runner.classify_processes([self.row()], self.owner, "compile-baseline"), (0, 1))

    def test_different_sid_stays_foreign_even_with_matching_group_or_parent(self):
        with patch.object(runner.os, "getsid", side_effect=lambda pid: 777 if pid == 777 else 999):
            result = runner.account_processes([self.row(group=777)], self.owner, "compile-baseline")
        self.assertEqual(result["foreignNativeHeavyCount"], 1)
        self.assertEqual(result["ownedCompilerResourceCount"], 0)

    def test_uid_mismatch_or_unknown_stays_foreign(self):
        for uid in [0, 502, None, True]:
            result = runner.account_processes([self.row(uid=uid)], self.owner, "compile-baseline")
            self.assertEqual(result["foreignNativeHeavyCount"], 1)

    def test_vm_same_session_same_group_is_never_exempt(self):
        for name in ["emulator", "qemu-system-aarch64", "VirtualBoxVM"]:
            result = runner.account_processes([self.row(name=name, group=777)], self.owner, "compile-baseline")
            self.assertEqual(result["vmProcessCount"], 1)
            self.assertEqual(result["ownedCompilerResourceCount"], 0)

    def test_java_gradle_clang_and_noncompile_swift_never_exempt(self):
        cases = [self.row("java", args="GradleWrapperMain"), self.row("java", args="GradleDaemon", cpu=2),
                 self.row("java", args="org.gradle.launcher.Main"),
                 self.row("java", args="__unreadable_java__"), self.row("clang"), self.row("ld"), self.row("swift")]
        for row in cases:
            result = runner.account_processes([row], self.owner, "compile-baseline")
            self.assertEqual(result["foreignNativeHeavyCount"], 1)
            self.assertEqual(result["ownedCompilerResourceCount"], 0)

    def test_only_exact_esrch_marks_native_vanished(self):
        for error in [ProcessLookupError(errno.ESRCH, "private"), OSError(errno.ESRCH, "private")]:
            with patch.object(runner.os, "getsid", side_effect=error):
                result = runner.account_processes([self.row()])
            self.assertEqual(result["vanishedNativeCount"], 1)
            self.assertEqual(result["foreignNativeHeavyCount"], 0)
            self.assertEqual(result["vanishedNativeResources"][0]["sidException"]["errno"], errno.ESRCH)
            self.assertNotIn("private", repr(result))

    def test_eperm_and_unknown_do_not_become_vanished(self):
        for error in [PermissionError(errno.EPERM, "private"), OSError(5, "private"),
                      ProcessLookupError(errno.EPERM, "private"), RuntimeError("private")]:
            with patch.object(runner.os, "getsid", side_effect=error):
                result = runner.account_processes([self.row()])
            self.assertEqual(result["vanishedNativeCount"], 0)
            self.assertEqual(result["foreignNativeHeavyCount"], 1)
            self.assertEqual(result["foreignNativeResources"][0]["liveness"], "unknown")
            self.assertNotIn("private", repr(result))

    def test_invalid_sid_result_remains_foreign(self):
        for sid in [None, False, 0, -1, "777"]:
            with patch.object(runner.os, "getsid", return_value=sid):
                result = runner.account_processes([self.row()])
            self.assertEqual(result["foreignNativeHeavyCount"], 1)
            self.assertEqual(result["vanishedNativeCount"], 0)

    def test_owner_read_failure_does_not_grant_candidate_exemption(self):
        def sid(pid):
            if pid == 777: raise PermissionError(1, "private")
            return 777
        with patch.object(runner.os, "getsid", side_effect=sid):
            result = runner.account_processes([self.row()], self.owner, "compile-baseline")
        self.assertFalse(result["ownerLease"]["eligible"])
        self.assertEqual(result["foreignNativeHeavyCount"], 1)
        self.assertNotIn("private", repr(result))

    def test_previous_null_sid_row_is_not_reused_as_new_proof(self):
        row = self.row()
        row["sid"] = None
        with patch.object(runner.os, "getsid", side_effect=lambda pid: 777 if pid == 777 else 999):
            result = runner.account_processes([row], self.owner, "compile-baseline")
        self.assertEqual(result["foreignNativeHeavyCount"], 1)
        self.assertEqual(result["foreignNativeResources"][0]["sid"], 999)

    def test_vanished_resource_does_not_require_or_grant_owner(self):
        with patch.object(runner.os, "getsid", side_effect=ProcessLookupError(3, "private")):
            result = runner.account_processes([self.row("java", args="GradleWrapperMain")])
        self.assertEqual(result["vanishedNativeCount"], 1)
        self.assertFalse(result["ownerLease"]["eligible"])
        self.assertEqual(result["ownedCompilerResourceCount"], 0)

    def test_global_before_next_stage_has_no_owner_or_old_session_exemption(self):
        result = runner.account_processes([self.row()])
        self.assertEqual(result["foreignNativeHeavyCount"], 1)
        self.assertEqual(result["ownedCompilerResourceCount"], 0)
        tree = ast.parse((runner.BASE / "runner.py").read_text())
        experiment = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == "run_experiment")
        calls = [x for x in ast.walk(experiment) if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id == "inspect_host"]
        self.assertTrue(calls)
        self.assertTrue(all(not x.args and not x.keywords for x in calls))

    def test_reap_waits_for_same_lock_and_later_accounting_cannot_hide_reused_sid(self):
        entered, proceed = threading.Event(), threading.Event()
        results, errors = [], []
        first_probe = []
        def sid(pid):
            if pid == 888 and not first_probe:
                self.assertTrue(self.owner.lock.locked())
                first_probe.append(1)
                entered.set()
                if not proceed.wait(2): raise RuntimeError("pure deadline")
            return 777
        def poll_exit():
            self.owner.process.returncode = 0
            return 0
        self.owner.process.poll.side_effect = poll_exit
        def account():
            try: results.append(runner.account_processes([self.row()], self.owner, "compile-baseline"))
            except BaseException as error: errors.append(type(error).__name__)
        def reap():
            try: self.owner.stop()
            except BaseException as error: errors.append(type(error).__name__)
        with patch.object(runner.os, "getsid", side_effect=sid), \
             patch.object(runner.os, "killpg") as kill:
            first = threading.Thread(target=account)
            second = threading.Thread(target=reap)
            first.start(); self.assertTrue(entered.wait(2)); second.start()
            self.assertFalse(self.owner.leader_exit_confirmed)
            proceed.set(); first.join(2); second.join(2)
            after = runner.account_processes([self.row()], self.owner, "compile-baseline")
        self.assertFalse(first.is_alive()); self.assertFalse(second.is_alive())
        self.assertEqual(errors, [])
        self.assertEqual(results[0]["ownedCompilerResourceCount"], 1)
        self.assertEqual(after["ownedCompilerResourceCount"], 0)
        self.assertEqual(after["foreignNativeHeavyCount"], 1)
        self.assertTrue(self.owner.signal_capability_retired)
        kill.assert_not_called()

    def test_resource_helpers_have_no_signal_reap_or_poll_authority(self):
        tree = ast.parse((runner.BASE / "runner.py").read_text())
        functions = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name in
                     {"account_processes", "classify_processes", "resource_owner_snapshot_locked", "probe_resource_sid"}]
        for func in functions:
            forbidden = [x.func.attr for x in ast.walk(func) if isinstance(x, ast.Call)
                         and isinstance(x.func, ast.Attribute) and x.func.attr in
                         {"poll", "wait", "kill", "killpg", "terminate", "_signal_locked", "_assert_lease_locked"}]
            self.assertEqual(forbidden, [])

    def test_candidate_current_sid_error_is_closed_even_with_genuine_owner(self):
        def sid(pid):
            if pid == 888: raise PermissionError(1, "private answer")
            return 777
        with patch.object(runner.os, "getsid", side_effect=sid):
            result = runner.account_processes([self.row()], self.owner, "compile-baseline")
        row = result["foreignNativeResources"][0]
        self.assertEqual(row["sidException"], {"class": "PermissionError", "errno": 1})
        self.assertEqual(result["ownedCompilerResourceCount"], 0)
        self.assertNotIn("private answer", repr(result))

    def test_supervisor_guard_receives_actual_owner_and_exact_role_not_pgid(self):
        child = self.owner
        def stopped(**_kwargs):
            child.process.returncode = -15
            child.registered = False
            child.ownership = "reaped"
            child.leader_exit_confirmed = child.signal_capability_retired = True
        child.stop = Mock(side_effect=stopped)
        selector = Mock()
        selector.get_map.return_value = {11: "fake"}
        guard = Mock(return_value={"status": "blocked", "reason": "native-heavy"})
        with patch.object(runner, "OwnedChild", return_value=child), \
             patch.object(runner, "own_client_metadata", return_value=None), \
             patch.object(runner, "pressure_level", return_value=1), \
             patch.object(runner, "disk_guard", return_value={"status": "clear", "reason": "clear"}), \
             patch.object(runner.selectors, "DefaultSelector", return_value=selector), \
             patch.object(runner.threading, "Timer"), \
             patch.object(runner.os, "set_blocking"), \
             patch.object(runner.os, "read", side_effect=BlockingIOError):
            _, result = runner.supervise(["not-executed"], 6, lambda _: None,
                                        "compile-baseline", parse_protocol=False, guard=guard)
        guard.assert_called_once_with(child, "compile-baseline")
        self.assertEqual(result["status"], "native-heavy")

    def test_v4_ownership_cancel_reap_and_model_bounds_are_byteexact(self):
        # Hashes of exact AST source slices from accepted V4 freeze793b89.
        expected = {'request_cancel': '3afe8b3fe2d2897aec9c96f03b91f165ecc59f98136e6c7c5bc46dc2259a2eda', 'cancellation_checkpoint': '8c92e2d46a7a7423517c9eb6fca05b5e50d2b510d5ec8e196719a5233cd032a0', 'read_tool': '2816ff14883f83d557bfa87b4ee692c19f66e699f6e974bd8f45de66245ff7e8', 'safe_record': '73384bbaf32cc859ca99f97e7933a649fe49d7c5290d86943e874a2c85e07b21', 'Protocol': '4f9a13df2da52eafe8b82e2e5e3d087c8d95adff1476613c73468a06ba9c54b8', 'OwnedChild': 'a232a9eb19fb715514da1249ad678e72f76e3ecf6d39d2497f79da49619aa7e3', 'RetainedWorkDirectory': 'f75ac1a997c4f850030f55542ff3d21042c368113b1e09b0cf9f6f44d2a02f4b', 'run_experiment': 'a12b539f5901bc65d090ae6d6489aae8710cd353665feb593ba7a4f9176af3cd', 'main': '67a4b93ff854062565e0ccdb2f856800b07b4ace8c67c27d6d6586121a5f1f0e'}
        text = (runner.BASE / "runner.py").read_text()
        lines = text.splitlines(True)
        tree = ast.parse(text)
        observed = {x.name: hashlib.sha256("".join(lines[x.lineno-1:x.end_lineno]).encode()).hexdigest()
                    for x in tree.body if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and x.name in expected}
        self.assertEqual(observed, expected)


if __name__ == "__main__":
    unittest.main()
