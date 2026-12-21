#!/usr/bin/env python3
"""Frozen local A/B probe. Default mode only verifies files; never compiles."""
import argparse
import errno
import _thread
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent
FIXTURE_SHA = "7dc6738dc07fd4c7a314353e063d44285876d1022193a48e9d1607caad792a92"
BASELINE_SHA = "b6c0e7c5a8cbdcd2790f7f8a56332911def708bd1b6d401eb71ca3df2b350a77"
CANDIDATE_SHA = "a01e97d2f961cf589e2c3834beabac573a48f7afd1b6943fb4614dba226a743d"
QUERY_SHA = "9a3a10c6911f285d5cc56dbac4b1d36763ad4791be8d7045adc336c5f8289897"
TARGET = "arm64-apple-macos26.0"
ORDER = (("baseline", 1), ("topic-first", 1), ("topic-first", 2), ("baseline", 2))
MODEL_PROCESS_TIMEOUT = 45
COMPILE_TIMEOUT = 120
MAX_STDOUT_BYTES = 1048576
MAX_LINE_BYTES = 16384
STATES = {"available", "deviceNotEligible", "appleIntelligenceNotEnabled", "modelNotReady", "unknown"}
INTENTS = {"buy", "visit", "remind", "text"}
FLAGS = {"jsonValid", "intentMatchesExpected", "topicMatchesExpected", "topicEqualsWholeQuestion",
         "topicEqualsExpectedPlusNoteFraming", "topicEqualsExpectedPlusAppointment",
         "topicContainsExpected", "questionContainsTopic"}
FROZEN_FILES = {
    "runner.py", "run.sh", "Probe.swift", "fixtures.json",
    "DevicePlan.baseline.snapshot.swift", "DevicePlan.topic-first.proposed.swift",
    "QueryDiagnostics.swift", "QueryAvailabilityDiagnostics.swift",
    "query-port.snapshot.js", "Envelope.txt",
    "test_runner.py",
}
OWNED_CHILDREN = []
ACTIVE_RUN_DIR = None
ACTIVE_WORK_DIRECTORY = None
MIN_FREE_DISK_BYTES = 9 * (2 ** 28)  # Exact 2.25 GiB, compare bytes, not rounded output.
CANCEL_REQUESTED = False
EXCEPTION_CLASSES = {
    "PermissionError", "ProcessLookupError", "TimeoutExpired", "OSError",
    "ValueError", "TypeError", "RuntimeError", "Stop", "KeyboardInterrupt",
}
NATIVE_TOOLS = {
    "xcodebuild", "swift", "swiftc", "swift-frontend", "swift-driver",
    "clang", "clang++", "cc", "c++", "gcc", "g++", "ld", "ld-classic",
    "ibtool", "actool", "metal", "metallib", "ninja", "cmake", "make",
    "gradle", "gradlew",
}
SWIFT_COMPILE_FAMILY = {"swiftc", "swift-driver", "swift-frontend"}
COMPILE_RESOURCE_ROLES = {"compile-baseline", "compile-topic-first"}
VM_TOOLS = {"emulator", "VirtualBoxVM", "VBoxHeadless", "vmware-vmx",
            "prl_vm_app", "hyperkit", "Virtualization.VirtualMachine",
            "com.apple.Virtualization.VirtualMachine"}


class Stop(Exception):
    """Only closed reason constants are ever emitted, not exception text."""
    def __init__(self, reason):
        self.reason = reason


class ClosedArgumentParser(argparse.ArgumentParser):
    def error(self, _message):
        raise Stop("invalid-arguments")


def request_cancel(_number, _frame):
    # Actual TERM/INT handlers never raise inside spawn or lease transitions.
    global CANCEL_REQUESTED
    CANCEL_REQUESTED = True


def cancellation_checkpoint():
    if CANCEL_REQUESTED:
        raise Stop("cancelled")


def safe_exception(error):
    name = type(error).__name__
    number = error.errno if isinstance(error, OSError) else None
    return {"class": name if name in EXCEPTION_CLASSES else "other",
            "errno": number if type(number) is int and -(2 ** 31) <= number < 2 ** 31 else None}


def terminal_event(record):
    try:
        line = json.dumps(record, sort_keys=True)
        print(line, flush=True)
        if ACTIVE_RUN_DIR is not None:
            with (ACTIVE_RUN_DIR / "events.jsonl").open("a") as log:
                log.write(line + "\n")
        return True
    except BaseException:
        # Diagnostic I/O must not skip cleanup or restoration of TERM/INT.
        return False


def owned_final_status(child):
    # Registry membership alone never grants signal rights. Persist known IDs
    # for independent post-stop checks, including failed/uncertain construction.
    process = getattr(child, "process", None)
    pid = getattr(process, "pid", None) if process is not None else None
    pgid = getattr(child, "pgid", None)
    ownership = getattr(child, "ownership", None)
    phase = getattr(child, "spawn_phase", None)
    def boolean(name):
        value = getattr(child, name, None)
        return value if type(value) is bool else None
    return {"event": "owned-client-final", "pid": pid if type(pid) is int and pid > 1 else None,
            "pgid": pgid if type(pgid) is int and pgid > 1 else None,
            "ownership": ownership if type(ownership) is str and ownership in {"spawning", "unreaped", "retired", "retired-unreaped", "reaped", "lost"} else "unknown",
            "spawnPhase": phase if type(phase) is str and phase in {"not-started", "spawning", "leased", "spawn-error-ownership-unverified"} else "unknown",
            "registered": boolean("registered"), "leaderExitConfirmed": boolean("leader_exit_confirmed"),
            "signalCapabilityRetired": boolean("signal_capability_retired"),
            "signalUncertain": boolean("signal_uncertain"),
            "cleanupFaultLatched": boolean("cleanup_fault_latched"),
            "independentResourceCheckRequired": True}


def require(condition):
    if not condition:
        raise Stop("invalid-output")


def integer(value, minimum=0, maximum=1000000):
    return type(value) is int and minimum <= value <= maximum


def digest(data):
    return hashlib.sha256(data).hexdigest()


def version(value):
    if not re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3}){0,2}", value):
        raise Stop("metadata-invalid")
    parts = [int(x) for x in value.split(".")]
    return parts + [0] * (3 - len(parts))


def verify_files(expected_freeze=None):
    raw = (BASE / "freeze.json").read_bytes()
    freeze_sha = digest(raw)
    if expected_freeze is not None and expected_freeze != freeze_sha:
        raise Stop("freeze-mismatch")
    freeze = json.loads(raw)
    if set(freeze) != {"schemaVersion", "files"} or freeze["schemaVersion"] != 1:
        raise Stop("freeze-mismatch")
    files = freeze["files"]
    if not isinstance(files, dict) or set(files) != FROZEN_FILES:
        raise Stop("freeze-mismatch")
    for name, expected in files.items():
        source = BASE / name
        if (not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or source.is_symlink()
                or not source.is_file() or not isinstance(expected, str)
                or not re.fullmatch(r"[a-f0-9]{64}", expected)
                or digest(source.read_bytes()) != expected):
            raise Stop("source-mismatch")
    pins = {"fixtures.json": FIXTURE_SHA,
            "DevicePlan.baseline.snapshot.swift": BASELINE_SHA,
            "DevicePlan.topic-first.proposed.swift": CANDIDATE_SHA,
            "query-port.snapshot.js": QUERY_SHA}
    if any(files[name] != expected for name, expected in pins.items()):
        raise Stop("source-mismatch")
    fixtures = json.loads((BASE / "fixtures.json").read_text())
    if set(fixtures) != {"scope", "cases"} or len(fixtures["cases"]) != 6:
        raise Stop("fixture-mismatch")
    for i, case in enumerate(fixtures["cases"]):
        if (set(case) != {"id", "group", "question", "intent", "topic"}
                or case["id"] != "A%02d" % (i + 1)
                or case["group"] != ("original-three" if i < 3 else "fixed-additional-three")
                or case["intent"] not in INTENTS
                or not isinstance(case["question"], str) or not 1 <= len(case["question"]) <= 200
                or not isinstance(case["topic"], str) or not case["topic"]
                or case["topic"] not in case["question"]):
            raise Stop("fixture-mismatch")
    query = (BASE / "query-port.snapshot.js").read_text()
    found = re.search(r"const prompt='(.*)'\+JSON.stringify", query)
    if not found or found[1] != (BASE / "Envelope.txt").read_text():
        raise Stop("envelope-mismatch")
    baseline = (BASE / "DevicePlan.baseline.snapshot.swift").read_text()
    candidate = (BASE / "DevicePlan.topic-first.proposed.swift").read_text()
    blocks = re.search(r"(  @Guide\([^\n]+\)\n  var intent: String\n)"
                       r"(  @Guide\([^\n]+\)\n  var topic: String\n)", baseline)
    if not blocks or baseline.replace(blocks[0], blocks[2] + blocks[1], 1) != candidate:
        raise Stop("variant-mismatch")
    return freeze_sha, fixtures["cases"]


def read_tool(command, timeout=8):
    cancellation_checkpoint()
    try:
        p = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        raise Stop("inspection-unreadable") from None
    if p.returncode or len(p.stdout) > 8 * 1048576:
        raise Stop("inspection-unreadable")
    cancellation_checkpoint()
    return p.stdout.decode("utf-8", errors="strict").strip()


def pressure_level():
    value = read_tool(["sysctl", "-n", "kern.memorystatus_vm_pressure_level"], timeout=3)
    if not re.fullmatch(r"[0-9]{1,3}", value):
        raise Stop("inspection-unreadable")
    return int(value)


def disk_snapshot(path):
    info = os.stat(path)
    space = os.statvfs(path)
    if (type(space.f_bavail) is not int or space.f_bavail < 0
            or type(space.f_frsize) is not int or space.f_frsize <= 0):
        raise Stop("disk-unknown")
    available = space.f_bavail * space.f_frsize
    return {"volumeDevice": int(info.st_dev), "availableBytes": available,
            "freeDiskGiB": round(available / (2 ** 30), 6)}


def disk_guard():
    work = ACTIVE_WORK_DIRECTORY
    location = "active-owned-workdir" if work is not None else "system-temp-parent"
    try:
        base = disk_snapshot(BASE)
        current = disk_snapshot(work if work is not None else Path(tempfile.gettempdir()))
    except BaseException as error:
        return {"status": "blocked", "reason": "disk-unknown", "minimumFreeDiskGiB": 2.25,
                "workLocation": location, "exception": safe_exception(error)}
    low = base["availableBytes"] < MIN_FREE_DISK_BYTES or current["availableBytes"] < MIN_FREE_DISK_BYTES
    return {"status": "blocked" if low else "clear", "reason": "disk-space" if low else "clear",
            "minimumFreeDiskGiB": 2.25, "BASE": base, "work": current, "workLocation": location}


def process_rows():
    raw = read_tool(["/usr/bin/env", "LC_ALL=C", "ps", "-ww", "-axo",
                     "pid=,ppid=,pgid=,uid=,pcpu=,lstart=,comm="])
    rows = []
    for line in raw.splitlines():
        fields = line.strip().split(None, 10)
        if len(fields) != 11:
            raise Stop("inspection-unreadable")
        try:
            pid, ppid, pgid, uid, cpu = int(fields[0]), int(fields[1]), int(fields[2]), int(fields[3]), float(fields[4])
            born = datetime.strptime(" ".join(fields[5:10]), "%a %b %d %H:%M:%S %Y")
        except ValueError:
            raise Stop("inspection-unreadable") from None
        args = ""
        name = Path(fields[10]).name
        if name in {"java", "java.exe"}:
            # Inspect only Java command lines to distinguish Gradle work from
            # unrelated Java/idle daemons. Never retain or print those strings.
            try:
                args = read_tool(["ps", "-ww", "-p", str(pid), "-o", "command="], timeout=3)
            except Stop:
                # A vanished Java process is benign; an existing unreadable one
                # is handled conservatively by the classifier.
                args = "__unreadable_java__"
        rows.append({"pid": pid, "ppid": ppid, "pgid": pgid, "uid": uid,
                     "startLocalCalendar": [born.year, born.month, born.day, born.hour, born.minute, born.second],
                     "cpu": cpu, "name": name, "args": args})
    return rows


def probe_resource_sid(pid):
    if type(pid) is not int or pid <= 1:
        return {"state": "unknown", "sid": None, "reason": "invalid-pid", "exception": None}
    try:
        sid = os.getsid(pid)
    except BaseException as error:
        vanished = isinstance(error, OSError) and type(error.errno) is int and error.errno == errno.ESRCH
        return {"state": "vanished" if vanished else "unknown", "sid": None,
                "reason": "ESRCH" if vanished else "sid-read-error", "exception": safe_exception(error)}
    if type(sid) is not int or sid <= 0:
        return {"state": "unknown", "sid": None, "reason": "invalid-sid-result", "exception": None}
    return {"state": "live", "sid": sid, "reason": "sid-observed", "exception": None}


def closed_process(row, observation=None):
    name = row["name"]
    if name in NATIVE_TOOLS or name in VM_TOOLS or name in {"java", "java.exe"}:
        kind = name
    elif name.startswith("qemu-system-"):
        kind = "qemu-system"
    else:
        kind = "other"
    observed = probe_resource_sid(row["pid"]) if observation is None else observation
    return {"pid": row["pid"], "ppid": row.get("ppid"), "pgid": row["pgid"],
            "uid": row.get("uid"), "basenameKind": kind, "sid": observed["sid"],
            "liveness": observed["state"], "sidObservationReason": observed["reason"],
            "sidException": observed["exception"], "startLocalCalendar": row.get("startLocalCalendar"),
            "identityScope": "read-only-snapshot-not-signal-authority"}


def resource_kind(row):
    name, args, cpu = row["name"], row["args"], row["cpu"]
    if name in VM_TOOLS or name.startswith("qemu-system-"):
        return "vm"
    if name in NATIVE_TOOLS:
        return "native"
    if name in {"java", "java.exe"}:
        client = re.search(r"GradleWrapperMain|GradleMain|org\.gradle\.launcher\.Main", args)
        daemon = re.search(r"GradleDaemon|KotlinCompileDaemon", args)
        if client or args == "__unreadable_java__" or daemon and cpu >= 1.0:
            return "native"
    return "none"


def resource_owner_snapshot_locked(owner, role):
    # Read-only validation only; never call ownership/reap/signal methods here.
    rejected = {"eligible": False, "role": role, "reason": "owner-not-active"}
    if (not any(entry is owner for entry in OWNED_CHILDREN)
            or owner.process is None or owner.registered is not True
            or owner.ownership != "unreaped" or owner.spawn_phase != "leased"
            or owner.signal_capability_retired is not False or owner.wait_started is not False
            or owner.process.returncode is not None or owner.cleanup_fault_latched is not False
            or owner.signal_uncertain is not False or owner.signal_denied is not False
            or owner.signal_inflight is not False or owner.spawn_exception is not None
            or any(owner.signal_attempts.values())
            or signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL):
        return rejected
    pid = owner.process.pid
    if type(pid) is not int or pid <= 1 or owner.pgid != pid or pid == os.getpgrp():
        return dict(rejected, reason="owner-identity-invalid")
    current = probe_resource_sid(pid)
    if current["state"] != "live" or current["sid"] != pid:
        return dict(rejected, reason="owner-session-unverified", sidObservation=current)
    try:
        group = os.getpgid(pid)
    except BaseException as error:
        return dict(rejected, reason="owner-group-unverified", exception=safe_exception(error))
    if type(group) is not int or group != pid:
        return dict(rejected, reason="owner-group-mismatch")
    return {"eligible": True, "role": role, "reason": "active-unreaped-session-lease",
            "leaderPID": pid, "sid": current["sid"], "uid": os.getuid(),
            "signalAuthorityGranted": False}


def account_processes(rows, resource_owner=None, role=None):
    role_value = role if type(role) is str and role in COMPILE_RESOURCE_ROLES else "not-eligible"
    def calculate(lease):
        output = {"ownerLease": lease, "vmResources": [], "foreignNativeResources": [],
                  "ownedCompilerResources": [], "vanishedNativeResources": []}
        for row in rows:
            cancellation_checkpoint()
            kind = resource_kind(row)
            if kind == "none":
                continue
            observed = probe_resource_sid(row["pid"])
            record = closed_process(row, observed)
            if kind == "vm":
                # VM rows are never session/owner exemptions. A fresh VM-free
                # inventory plus CoreSimulator state is still required.
                output["vmResources"].append(record)
            elif observed["state"] == "vanished":
                output["vanishedNativeResources"].append(record)
            elif (observed["state"] == "live" and lease["eligible"]
                  and row["name"] in SWIFT_COMPILE_FAMILY
                  and type(row.get("uid")) is int and row["uid"] == lease["uid"]
                  and observed["sid"] == lease["leaderPID"]):
                output["ownedCompilerResources"].append(dict(record,
                    classification="ownedCompilerResource", leaseLeaderPID=lease["leaderPID"],
                    signalAuthorityGranted=False))
            else:
                output["foreignNativeResources"].append(record)
        output.update(vmProcessCount=len(output["vmResources"]),
                      foreignNativeHeavyCount=len(output["foreignNativeResources"]),
                      ownedCompilerResourceCount=len(output["ownedCompilerResources"]),
                      vanishedNativeCount=len(output["vanishedNativeResources"]))
        return output
    genuine = (type(resource_owner) is OwnedChild
               and type(getattr(resource_owner, "lock", None)) is _thread.LockType)
    if genuine and role_value != "not-eligible":
        with resource_owner.lock:
            lease = resource_owner_snapshot_locked(resource_owner, role_value)
            # Candidate SID is read under the exact same lock as lease state.
            return calculate(lease)
    return calculate({"eligible": False, "role": role_value,
                      "reason": "no-genuine-compile-owner"})


def blocked_process_metadata(rows, resource_owner=None, role=None, accounting=None):
    accounted = account_processes(rows, resource_owner, role) if accounting is None else accounting
    selected = accounted["vmResources"] + accounted["foreignNativeResources"]
    by_pid = {row["pid"]: row for row in rows}
    result = []
    for record in selected[:8]:
        chain, seen = [], {record["pid"]}
        parent = record.get("ppid")
        while parent in by_pid and parent not in seen and len(chain) < 8:
            seen.add(parent)
            ancestor = by_pid[parent]
            chain.append(closed_process(ancestor))
            parent = ancestor.get("ppid")
        result.append(dict(record, parentChain=chain))
    return {"blockedProcessCount": len(selected), "identities": result,
            "truncated": len(selected) > 8}


def own_client_metadata(pid):
    try:
        rows = process_rows()
        own = [row for row in rows if row["pid"] == pid]
        return closed_process(own[0]) if len(own) == 1 else None
    except BaseException as error:
        return {"observation": "unavailable", "exception": safe_exception(error)}


def classify_processes(rows, resource_owner=None, role=None):
    accounting = account_processes(rows, resource_owner, role)
    return accounting["vmProcessCount"], accounting["foreignNativeHeavyCount"]


def inspect_host(resource_owner=None, role=None):
    level = pressure_level()
    result = {"pressureLevel": level, "iosActiveCount": 0, "vmProcessCount": 0,
              "foreignNativeHeavyCount": 0, "status": "clear", "reason": "clear"}
    if level >= 2:
        result.update(status="blocked", reason="memory-pressure")
        return result
    if level != 1:
        result.update(status="blocked", reason="pressure-unknown")
        return result
    space = disk_guard()
    result["disk"] = space
    if space["status"] != "clear":
        result.update(status="blocked", reason=space["reason"])
        return result
    try:
        devices = json.loads(read_tool(["xcrun", "simctl", "list", "devices", "--json"]))
        pools = devices["devices"]
        if not isinstance(pools, dict):
            raise ValueError
        for pool in pools.values():
            if not isinstance(pool, list):
                raise ValueError
            for device in pool:
                if not isinstance(device, dict) or not isinstance(device.get("state"), str):
                    raise ValueError
                result["iosActiveCount"] += int(device["state"] != "Shutdown")
    except (ValueError, KeyError, TypeError):
        raise Stop("inspection-unreadable") from None
    # No slow read_tool calls under child.lock. Revalidate resources after the
    # VM query, so a retired lease cannot be carried through that earlier wait.
    rows = process_rows()
    accounting = account_processes(rows, resource_owner, role)
    vm, heavy = accounting["vmProcessCount"], accounting["foreignNativeHeavyCount"]
    result.update(vmProcessCount=vm, foreignNativeHeavyCount=heavy,
                  ownedCompilerResourceCount=accounting["ownedCompilerResourceCount"],
                  vanishedNativeCount=accounting["vanishedNativeCount"], resourceAccounting=accounting)
    if result["iosActiveCount"] or vm:
        result.update(status="blocked", reason="active-vm")
    elif heavy:
        result.update(status="blocked", reason="native-heavy")
    if vm or heavy:
        result["blockedProcesses"] = blocked_process_metadata(rows, accounting=accounting)
    return result


def safe_record(value):
    require(isinstance(value, dict))
    event = value.get("event")
    if event == "environment":
        require(set(value) == {"event", "availability", "isAvailable", "supportsZhHantTW", "osVersion"})
        require(value["availability"] in STATES)
        require(type(value["isAvailable"]) is bool and type(value["supportsZhHantTW"]) is bool)
        require(isinstance(value["osVersion"], list) and len(value["osVersion"]) == 3
                and all(integer(x, maximum=65535) for x in value["osVersion"]))
    elif event == "skipped":
        require(set(value) == {"event", "reason"}
                and value["reason"] in {"modelUnavailable", "languageUnsupported"})
    elif event == "attempt":
        require(set(value) == {"event", "sampleIndex"} and integer(value["sampleIndex"], maximum=5))
    elif event == "success":
        require(set(value) == {"event", "sampleIndex", "elapsedMs", "topicUtf16Count", "actualIntent"} | FLAGS)
        require(integer(value["sampleIndex"], maximum=5) and integer(value["elapsedMs"]))
        require(integer(value["topicUtf16Count"], minimum=-1))
        require(value["actualIntent"] in INTENTS | {"invalid"})
        require(all(type(value[k]) is bool for k in FLAGS))
    elif event == "failure":
        require(set(value) == {"event", "sampleIndex", "diagnostics"}
                and integer(value["sampleIndex"], maximum=5))
        diagnostics = value["diagnostics"]
        require(isinstance(diagnostics, dict) and set(diagnostics) == {"errors", "truncated"})
        require(type(diagnostics["truncated"]) is bool and isinstance(diagnostics["errors"], list)
                and 1 <= len(diagnostics["errors"]) <= 8)
        paths = set()
        for item in diagnostics["errors"]:
            require(isinstance(item, dict) and set(item) == {"domain", "code", "depth", "path"})
            require(isinstance(item["domain"], str)
                    and re.fullmatch(r"[A-Za-z0-9._-]{1,256}", item["domain"]) is not None)
            require(integer(item["code"], -(2 ** 63), 2 ** 63 - 1)
                    and integer(item["depth"], maximum=8))
            path = item["path"]
            require(isinstance(path, str)
                    and re.fullmatch(r"root(?:\.underlying|\.multiple\[[0-7]\])*", path) is not None
                    and path.count(".") == item["depth"] and path not in paths)
            paths.add(path)
    else:
        raise Stop("invalid-output")
    return value


class Protocol:
    def __init__(self):
        self.environment = None
        self.skip = None
        self.started = []
        self.finished = []
        self.records = []

    def accept(self, value):
        value = safe_record(value)
        event = value["event"]
        if event == "environment":
            require(self.environment is None and not self.records)
            self.environment = value
        else:
            require(self.environment is not None)
            ready = (self.environment["availability"] == "available"
                     and self.environment["isAvailable"])
            if event == "skipped":
                require(self.skip is None and not self.started)
                if value["reason"] == "modelUnavailable":
                    require(not ready)
                else:
                    require(ready and not self.environment["supportsZhHantTW"])
                self.skip = value
            else:
                require(self.skip is None and ready and self.environment["supportsZhHantTW"])
                index = value["sampleIndex"]
                if event == "attempt":
                    require(len(self.started) == len(self.finished)
                            and index == len(self.started) and index < 6)
                    self.started.append(index)
                else:
                    require(len(self.started) == len(self.finished) + 1
                            and index == len(self.finished))
                    self.finished.append(index)
        self.records.append(value)
        return value

    def status(self, exit_code):
        if exit_code != 0:
            return "process-failure"
        if self.environment is None:
            return "invalid-output"
        if self.skip is not None:
            return "unavailable" if self.skip["reason"] == "modelUnavailable" else "language-unsupported"
        if self.started != list(range(6)) or self.finished != list(range(6)):
            return "invalid-output"
        if any(x["event"] == "failure" for x in self.records):
            return "generation-failure"
        return "exact-match" if all(
            x["jsonValid"] and x["intentMatchesExpected"] and x["topicMatchesExpected"]
            for x in self.records if x["event"] == "success") else "exact-mismatch"


class OwnedChild:
    """A lock owns both the direct-child reaping right and signal capability.

    A successful poll that reaps permanently retires all group-signalling rights.
    This does not prove descendants exited; they are never signalled after reap.
    """
    def __init__(self, command):
        cancellation_checkpoint()
        if (sys.implementation.name != "cpython"
                or threading.current_thread() is not threading.main_thread()
                or signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL):
            raise Stop("child-retention-unsupported")
        # Pre-register an inert holder before Popen. It grants NO signal right.
        # The real handlers only set a flag, so a pending cancel cannot raise
        # between Popen returning and this holder obtaining its valid lease.
        self.process = None
        self.pgid = None
        self.registered = False
        self.ownership = "spawning"
        self.spawn_phase = "not-started"
        self.spawn_exception = None
        self.wait_started = False
        self.lock = threading.Lock()
        self.leader_exit_confirmed = False
        self.signal_capability_retired = False
        self.descendants_status = "unverified"
        self.signal_errors = []
        self.signal_denied = False
        self.signal_uncertain = False
        self.signal_inflight = False
        self.signal_attempts = {"TERM": False, "KILL": False}
        self.cleanup_fault_latched = False
        self.poll_exception = None
        self.reap_exception = None
        self.operations = []
        self.operations_truncated = False
        OWNED_CHILDREN.append(self)
        try:
            signal.signal(signal.SIGCHLD, signal.SIG_DFL)
            self.spawn_phase = "spawning"
            self.process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                            start_new_session=True)
            self.pgid = self.process.pid
            self.ownership = "unreaped"
            self.registered = True
            self.spawn_phase = "leased"
        except BaseException as error:
            self.registered = False
            self.signal_capability_retired = True
            self.ownership = "lost"
            self.cleanup_fault_latched = True
            self.spawn_phase = "spawn-error-ownership-unverified"
            self.spawn_exception = safe_exception(error)
            raise

    def stop(self, grace=2):
        with self.lock:
            try:
                self._stop_locked(grace)
            except BaseException:
                self.cleanup_fault_latched = True
                if self.registered and any(self.signal_attempts.values()):
                    self.signal_uncertain = True
                raise

    def _record_operation(self, stage, outcome, exception=None, exit_code=None):
        if len(self.operations) >= 256:
            self.operations_truncated = True
            return
        record = {"stage": stage, "outcome": outcome}
        if exception is not None:
            record["exception"] = safe_exception(exception)
        if type(exit_code) is int:
            record["exitCode"] = exit_code
        self.operations.append(record)

    def _lose_locked(self, reason):
        self.registered = False
        self.signal_capability_retired = True
        self.ownership = "lost"
        self.cleanup_fault_latched = True
        self._record_operation("lease", "rejected")
        raise Stop(reason)

    def _assert_lease_locked(self):
        if (not self.registered or self.signal_capability_retired
                or self.ownership != "unreaped" or self.wait_started
                or self.process.returncode is not None
                or signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL):
            self._lose_locked("ownership-lost")
        if (self.pgid != self.process.pid or self.pgid <= 1 or self.pgid == os.getpgrp()):
            self._lose_locked("ownership-invalid")

    def _poll_live_locked(self):
        self._assert_lease_locked()
        self._record_operation("poll", "start")
        try:
            code = self.process.poll()
        except BaseException as error:
            self.registered = False
            self.signal_capability_retired = True
            self.ownership = "lost"
            self.cleanup_fault_latched = True
            self.poll_exception = safe_exception(error)
            self._record_operation("poll", "error", exception=error)
            raise Stop("poll-failure") from None
        if code is None:
            if self.process.returncode is not None:
                self._lose_locked("ownership-lost")
            self._record_operation("poll", "live")
            return None
        # The same lock excludes watchdog/main signals while poll reaps. No
        # return from this branch may retain any numeric group capability.
        self.registered = False
        self.signal_capability_retired = True
        self.ownership = "retired"
        if type(code) is not int or type(self.process.returncode) is not int or self.process.returncode != code:
            self.ownership = "lost"
            self._record_operation("poll", "invalid-result")
            raise Stop("poll-result-invalid")
        self.leader_exit_confirmed = True
        self.descendants_status = "unverified-after-leader-reap-no-further-group-signals"
        self.ownership = "reaped"
        self._record_operation("poll", "reaped-capability-retired", exit_code=code)
        return code

    def _signal_locked(self, number):
        if number not in {signal.SIGTERM, signal.SIGKILL}:
            self._lose_locked("signal-not-allowed")
        stage = "TERM" if number == signal.SIGTERM else "KILL"
        if self._poll_live_locked() is not None:
            self._record_operation(stage, "skipped-leader-reaped")
            return "reaped"
        if self.signal_denied or self.signal_uncertain or self.signal_attempts[stage]:
            self.cleanup_fault_latched = True
            self._record_operation(stage, "skipped-prior-live-denial")
            raise Stop("signal-denied" if self.signal_denied else "signal-uncertain")
        self._assert_lease_locked()
        # Monotonic attempted bit comes BEFORE logging/syscall. Even a
        # non-handler BaseException cannot grant a second attempt of this stage.
        self.signal_attempts[stage] = True
        self.signal_uncertain = True
        self.signal_inflight = True
        try:
            self._record_operation(stage, "start")
            try:
                os.killpg(self.pgid, number)
            except OSError as error:
                # Deny and latch fault BEFORE append/log/fresh poll can raise.
                self.signal_denied = True
                self.cleanup_fault_latched = True
                self.signal_inflight = False
                self.signal_errors.append(dict(safe_exception(error), signal=int(number)))
                self._record_operation(stage, "os-error", exception=error)
                if self._poll_live_locked() is not None:
                    self.signal_uncertain = False
                    return "reaped-after-signal-error"
                self.descendants_status = "unverified-live-leader-signal-denied"
                self._record_operation(stage, "live-denied-lease-retained-no-more-signals")
                raise Stop("signal-denied") from None
            self._record_operation(stage, "sent")
            self.signal_inflight = False
            self.signal_uncertain = False
            return "sent"
        except BaseException:
            self.cleanup_fault_latched = True
            self.signal_uncertain = True
            self.signal_inflight = False
            raise

    def _stop_locked(self, grace):
        if not self.registered:
            return
        if self.signal_denied or self.signal_uncertain or self.signal_attempts["TERM"]:
            self.cleanup_fault_latched = True
            if self._poll_live_locked() is None:
                raise Stop("signal-denied" if self.signal_denied else "signal-uncertain")
            return
        if self._signal_locked(signal.SIGTERM) != "sent":
            return
        deadline = time.monotonic() + max(0, grace)
        while time.monotonic() < deadline:
            if self._poll_live_locked() is not None:
                return
            time.sleep(0.02)
        # _signal_locked polls again immediately before KILL. There is no
        # signal-0/group-existence heuristic and no signalling after a reap.
        if self._signal_locked(signal.SIGKILL) != "sent":
            return
        self.registered = False
        self.signal_capability_retired = True
        self.ownership = "retired"
        self._reap_locked()

    def _reap_locked(self):
        if self.registered or self.ownership != "retired" or self.wait_started:
            raise Stop("reap-protocol-invalid")
        if self.process.returncode is not None:
            self.ownership = "lost"
            raise Stop("ownership-lost")
        self.wait_started = True
        self._record_operation("reap", "start-capability-already-retired")
        try:
            code = self.process.wait(timeout=3)
        except subprocess.TimeoutExpired as error:
            self.ownership = "retired-unreaped"
            self.reap_exception = safe_exception(error)
            self._record_operation("reap", "timeout", exception=error)
            raise Stop("reap-timeout") from None
        except BaseException as error:
            self.reap_exception = safe_exception(error)
            self.ownership = "lost"
            self._record_operation("reap", "error", exception=error)
            raise Stop("reap-failure") from None
        if type(code) is not int or type(self.process.returncode) is not int or self.process.returncode != code:
            self.ownership = "lost"
            self._record_operation("reap", "invalid-result")
            raise Stop("reap-result-invalid")
        self.leader_exit_confirmed = True
        self.descendants_status = "unverified-after-leader-reap-no-further-group-signals"
        self.ownership = "reaped"
        self._record_operation("reap", "reaped", exit_code=code)


class RetainedWorkDirectory:
    """No implicit deletion, including when a client exit cannot be proved."""
    def __init__(self, run_dir, emit):
        self.run_dir = run_dir
        self.emit = emit
        self.first_child = len(OWNED_CHILDREN)

    def __enter__(self):
        global ACTIVE_WORK_DIRECTORY
        self.path = Path(tempfile.mkdtemp(prefix="noteonce-topic-order-"))
        ACTIVE_WORK_DIRECTORY = self.path
        info = self.path.stat()
        private = {"path": str(self.path), "device": info.st_dev, "inode": info.st_ino,
                   "uid": info.st_uid, "automaticDeletion": False}
        # Private local pointer only; stdout/public status never includes path.
        fd = os.open(self.run_dir / "working-directory-owner.private.json",
                     os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as receipt:
            json.dump(private, receipt, sort_keys=True)
            receipt.write("\n")
        self.emit({"event": "working-directory", "status": "retained-created",
                   "directoryID": self.path.name, "automaticDeletion": False})
        return str(self.path)

    def __exit__(self, exc_type, _error, _trace):
        children = OWNED_CHILDREN[self.first_child:]
        verified = all(child.leader_exit_confirmed for child in children)
        fault = any(child.signal_errors or child.poll_exception or child.reap_exception
                    or child.signal_denied or child.signal_uncertain or child.cleanup_fault_latched
                    or child.spawn_exception for child in children)
        status = ("QUARANTINED_EXIT_UNVERIFIED" if not verified or exc_type is not None
                  else "QUARANTINED_CLEANUP_FAULT" if fault
                  else "RETAINED_PENDING_INDEPENDENT_RESOURCE_CHECK")
        record = {"event": "working-directory", "status": status,
                  "directoryID": self.path.name, "automaticDeletion": False,
                  "allOwnedLeaderExitsObserved": verified, "cleanupFaultObserved": bool(fault),
                  "ownedClientCount": len(children), "independentResourceCheckRequired": True,
                  "separateCleanupReviewRequired": True}
        (self.run_dir / "working-directory-status.json").write_text(
            json.dumps(record, sort_keys=True, indent=2) + "\n")
        self.emit(record)
        return False


def supervise(command, timeout, emit, label, *, parse_protocol, guard=inspect_host):
    cancellation_checkpoint()
    child = OwnedChild(command)
    process = child.process
    start = time.monotonic()
    protocol = Protocol()
    selector = selectors.DefaultSelector()
    counts = {"stdoutByteCount": 0, "stderrByteCount": 0, "rejectedLineCount": 0}
    pending = b""
    stop_reason = None
    cleanup_exception = None
    supervisor_exception = None
    timeout_reached = threading.Event()
    def expire():
        timeout_reached.set()
        try:
            child.stop(grace=0)
        except BaseException:
            pass  # Main finally retries own-client cleanup; no thread traceback.
    # This deadline is independent of a slow read-only host-inspection command.
    watchdog = threading.Timer(timeout, expire)
    watchdog.daemon = True
    watchdog.start()
    last_inspection = start - 2
    last_pressure = start - 1
    for stream, role in [(process.stdout, "stdout"), (process.stderr, "stderr")]:
        os.set_blocking(stream.fileno(), False)
        selector.register(stream, selectors.EVENT_READ, role)
    try:
        emit({"event": "client-start", "label": label, "pid": process.pid, "pgid": child.pgid,
              "identity": None if CANCEL_REQUESTED else own_client_metadata(process.pid),
              "timeoutSeconds": timeout})
        # Pipe EOF is the completion observation. In particular, do not call
        # Popen.poll(): it reaps and would release the ownership lease.
        while selector.get_map():
            if CANCEL_REQUESTED:
                stop_reason = "cancelled"
                break
            now = time.monotonic()
            if timeout_reached.is_set() or now - start >= timeout:
                stop_reason = "timeout"
                break
            if now - last_pressure >= 1:
                level = pressure_level()
                last_pressure = now
                if level != 1:
                    stop_reason = "memory-pressure" if level >= 2 else "pressure-unknown"
                    emit({"event": "guard", "label": label, "status": "blocked",
                          "reason": stop_reason, "pressureLevel": level})
                    break
                space = disk_guard()
                if space["status"] != "clear":
                    stop_reason = space["reason"]
                    emit({"event": "guard", "label": label, "status": "blocked",
                          "reason": stop_reason, "pressureLevel": level, "disk": space})
                    break
            if now - last_inspection >= 2:
                result = guard(child, label)
                last_inspection = time.monotonic()
                emit(dict(result, event="guard", label=label))
                if result["status"] != "clear":
                    stop_reason = result["reason"]
                    break
            for key, _ in selector.select(timeout=0.1):
                chunk = os.read(key.fileobj.fileno(), 4096)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                role = key.data
                counts[role + "ByteCount"] += len(chunk)
                if role == "stderr":
                    continue  # Count only; never decode, save, or forward.
                if not parse_protocol:
                    continue  # Compiler output also never forwarded.
                if counts["stdoutByteCount"] > MAX_STDOUT_BYTES:
                    stop_reason = "output-limit"
                    break
                pending += chunk
                while b"\n" in pending:
                    line, pending = pending.split(b"\n", 1)
                    if not line.strip():
                        continue
                    if len(line) > MAX_LINE_BYTES:
                        counts["rejectedLineCount"] += 1
                        raise Stop("invalid-output")
                    try:
                        record = protocol.accept(json.loads(line.decode("utf-8")))
                    except (ValueError, UnicodeError, TypeError, KeyError, Stop):
                        counts["rejectedLineCount"] += 1
                        raise Stop("invalid-output") from None
                    emit(dict(record, label=label))
                if len(pending) > MAX_LINE_BYTES:
                    counts["rejectedLineCount"] += 1
                    raise Stop("invalid-output")
            if stop_reason:
                break
        if parse_protocol and pending.strip() and stop_reason is None:
            counts["rejectedLineCount"] += 1
            stop_reason = "invalid-output"
    except Stop as error:
        stop_reason = error.reason
    except (OSError, ValueError) as error:
        stop_reason = "inspection-unreadable"
        supervisor_exception = safe_exception(error)
    except BaseException as error:
        stop_reason = "interrupted"
        supervisor_exception = safe_exception(error)
    finally:
        watchdog.cancel()
        try:
            # Acquire the same lock even if the watchdog already retired the
            # lease, so its sole reap finishes before reading returncode.
            child.stop(grace=0 if stop_reason == "timeout" else 2)
        except Stop as error:
            stop_reason = error.reason
            cleanup_exception = safe_exception(error)
        except BaseException as error:
            stop_reason = "cleanup-failure"
            cleanup_exception = safe_exception(error)
        selector.close()
        # Drain only byte counts after termination; no original text is stored.
        for stream, role in [(process.stdout, "stdout"), (process.stderr, "stderr")]:
            try:
                while True:
                    data = os.read(stream.fileno(), 4096)
                    if not data:
                        break
                    counts[role + "ByteCount"] += len(data)
            except (BlockingIOError, OSError):
                pass
            stream.close()
    exit_code = process.returncode
    if CANCEL_REQUESTED:
        stop_reason = "cancelled"
    if timeout_reached.is_set():
        stop_reason = "timeout"
    if stop_reason is None and (child.signal_errors or child.poll_exception
                               or child.reap_exception or child.signal_denied or child.signal_uncertain
                               or child.cleanup_fault_latched or child.spawn_exception):
        stop_reason = "cleanup-failure"
    if stop_reason is None and (not child.leader_exit_confirmed or child.ownership != "reaped"):
        stop_reason = "cleanup-unverified"
    status = stop_reason or (protocol.status(exit_code) if parse_protocol
                             else "compiled" if exit_code == 0 else "compile-failure")
    if status == "timeout" and parse_protocol:
        # 45 seconds is one whole process budget, not six per-call budgets.
        timeout_scope = "whole-six-sample-process"
    else:
        timeout_scope = "process"
    result = {"event": "process", "label": label, "status": status, "exitCode": exit_code,
              "pid": process.pid, "pgid": child.pgid, "timeoutSeconds": timeout,
              "timeoutScope": timeout_scope, "elapsedMs": int((time.monotonic() - start) * 1000),
              "terminationGraceMs": 0 if status == "timeout" else 2000,
              "attemptsMayBeUnobserved": stop_reason is not None,
              "ownershipStatus": child.ownership,
              "leaderExitConfirmed": child.leader_exit_confirmed,
              "signalCapabilityRetired": child.signal_capability_retired,
              "descendantsStatus": child.descendants_status,
              "signalErrors": child.signal_errors,
              "signalDenied": child.signal_denied,
              "signalUncertain": child.signal_uncertain,
              "signalInflight": child.signal_inflight,
              "signalAttempts": child.signal_attempts,
              "cleanupFaultLatched": child.cleanup_fault_latched,
              "spawnPhase": child.spawn_phase,
              "spawnException": child.spawn_exception,
              "cancellationRequested": CANCEL_REQUESTED,
              "pollException": child.poll_exception,
              "reapException": child.reap_exception,
              "cleanupOperations": child.operations,
              "cleanupOperationsTruncated": child.operations_truncated,
              "independentResourceCheckRequired": True,
              "cleanupException": cleanup_exception,
              "supervisorException": supervisor_exception,
              **counts}
    emit(result)
    return protocol, result


def summarize(protocol, result, variant, launch):
    successes = [x for x in protocol.records if x["event"] == "success"]
    failures = [x for x in protocol.records if x["event"] == "failure"]
    groups = []
    for name, indices in [("original-three", range(3)), ("fixed-additional-three", range(3, 6))]:
        selected = [x for x in successes if x["sampleIndex"] in indices]
        groups.append({"group": name, "expected": 3,
                       "attempted": sum(i in indices for i in protocol.started),
                       "generated": len(selected),
                       "nativeFailures": sum(x["sampleIndex"] in indices for x in failures),
                       "intentMatches": sum(x["intentMatchesExpected"] for x in selected),
                       "topicMatches": sum(x["topicMatchesExpected"] for x in selected)})
    return {"event": "verification", "variant": variant, "launch": launch,
            "status": result["status"], "expected": 6, "attempted": len(protocol.started),
            "generated": len(successes), "nativeFailures": len(failures),
            "intentMatches": sum(x["intentMatchesExpected"] for x in successes),
            "topicMatches": sum(x["topicMatchesExpected"] for x in successes),
            "unobservedAttemptIndexes": [i for i in range(6) if i not in protocol.started],
            "attemptsMayBeUnobserved": result["attemptsMayBeUnobserved"],
            "topicMismatchIndexes": [x["sampleIndex"] for x in successes if not x["topicMatchesExpected"]],
            "intentMismatchIndexes": [x["sampleIndex"] for x in successes if not x["intentMatchesExpected"]],
            "groups": groups}


def metadata():
    sdk = read_tool(["xcrun", "--sdk", "macosx", "--show-sdk-version"], timeout=15)
    sdk_path = read_tool(["xcrun", "--sdk", "macosx", "--show-sdk-path"], timeout=15)
    sdk_name = Path(sdk_path).name
    if not Path(sdk_path).is_absolute() or not re.fullmatch(r"MacOSX[0-9.]+\.sdk", sdk_name):
        raise Stop("metadata-invalid")
    host = read_tool(["sw_vers", "-productVersion"])
    host_build = read_tool(["sw_vers", "-buildVersion"])
    if not re.fullmatch(r"[A-Za-z0-9]{1,32}", host_build):
        raise Stop("metadata-invalid")
    xcode = read_tool(["xcodebuild", "-version"], timeout=15)
    match = re.fullmatch(r"Xcode ([0-9.]+)\nBuild version ([A-Za-z0-9]{1,32})", xcode)
    if not match or os.uname().machine != "arm64":
        raise Stop("metadata-invalid")
    record = {"event": "toolchain", "sdk": "macosx", "sdkVersion": version(sdk),
              "sdkName": sdk_name, "target": TARGET, "architecture": "arm64",
              "hostOSVersion": version(host), "hostOSBuild": host_build,
              "xcodeVersion": version(match[1]), "xcodeBuild": match[2]}
    return sdk_path, record


def run_experiment(freeze_sha, *, compile_only=False):
    global ACTIVE_RUN_DIR
    cancellation_checkpoint()
    if sys.platform != "darwin":
        raise Stop("macos-only")
    first = inspect_host()
    print(json.dumps(dict(first, event="guard", label="preflight"), sort_keys=True), flush=True)
    if first["status"] != "clear":
        return 3
    sdk_path, toolchain = metadata()
    cancellation_checkpoint()
    # No automatic reruns: refusal before this point did not start a client.
    # Once compilation is about to begin, retain a one-shot ownership receipt.
    marker = BASE / (".compile-only-started" if compile_only else ".execution-started")
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    try:
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise Stop("execution-already-started") from None
    with os.fdopen(fd, "w") as receipt:
        json.dump({"runId": run_id, "freezeSHA256": freeze_sha, "supervisorPID": os.getpid(),
                   "mode": "compile-only" if compile_only else "ABBA"}, receipt)
        receipt.write("\n")
    run_dir = BASE / "runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    ACTIVE_RUN_DIR = run_dir
    with (run_dir / "events.jsonl").open("x") as log:
        def emit(value):
            line = json.dumps(value, sort_keys=True)
            print(line, flush=True)
            log.write(line + "\n")
            log.flush()
        emit({"event": "run", "status": "started", "runId": run_id, "freezeSHA256": freeze_sha,
              "maxGenerations": 0 if compile_only else 24, "modelProcessTimeoutSeconds": 45,
              "mode": "compile-only" if compile_only else "ABBA", "sampling": "unchanged-default"})
        emit(toolchain)
        summaries = []
        with RetainedWorkDirectory(run_dir, emit) as directory:
            temp = Path(directory)
            binaries = {}
            variants = [("baseline", "DevicePlan.baseline.snapshot.swift")]
            if not compile_only:
                variants.append(("topic-first", "DevicePlan.topic-first.proposed.swift"))
            for variant, source in variants:
                cancellation_checkpoint()
                # Re-verify before each own native action, not just at CLI entry.
                verify_files(freeze_sha)
                clear = inspect_host()
                emit(dict(clear, event="guard", label="before-compile-" + variant))
                if clear["status"] != "clear":
                    return 3
                cancellation_checkpoint()
                binary = temp / ("probe-" + variant)
                command = ["xcrun", "swiftc", "-sdk", sdk_path, "-D", "DEBUG", "-parse-as-library",
                           "-target", TARGET, "-j", "1", "-module-cache-path", str(temp / "ModuleCache"),
                           str(BASE / "QueryDiagnostics.swift"), str(BASE / "QueryAvailabilityDiagnostics.swift"),
                           str(BASE / source), str(BASE / "Probe.swift"), "-o", str(binary)]
                _, compiled = supervise(command, COMPILE_TIMEOUT, emit, "compile-" + variant, parse_protocol=False)
                cancellation_checkpoint()
                if compiled["status"] != "compiled":
                    stopped = {"event": "compile-only-result" if compile_only else "compile-result",
                               "status": "stopped", "modelClientsStarted": 0, "modelGenerationAttempts": 0,
                               "compilation": compiled}
                    emit(stopped)
                    (run_dir / "summary.json").write_text(json.dumps(stopped, sort_keys=True, indent=2) + "\n")
                    return 3 if compiled["status"] in {"memory-pressure", "pressure-unknown", "active-vm", "native-heavy", "disk-space", "disk-unknown"} else 4
                binaries[variant] = binary
            if compile_only:
                cancellation_checkpoint()
                complete = {"event": "compile-only-result", "status": "compiled",
                            "compilerClientsStarted": 1, "modelClientsStarted": 0,
                            "modelGenerationAttempts": 0, "availabilityChecked": False,
                            "isAppColdLaunchGate": False}
                emit(complete)
                (run_dir / "summary.json").write_text(json.dumps(complete, sort_keys=True, indent=2) + "\n")
                return 0
            for variant, launch in ORDER:
                cancellation_checkpoint()
                verify_files(freeze_sha)
                label = variant + "-" + str(launch)
                clear = inspect_host()
                emit(dict(clear, event="guard", label="before-" + label))
                if clear["status"] != "clear":
                    return 3
                cancellation_checkpoint()
                protocol, result = supervise(
                    [str(binaries[variant]), str(BASE / "fixtures.json"), str(BASE / "Envelope.txt")],
                    MODEL_PROCESS_TIMEOUT, emit, label, parse_protocol=True)
                cancellation_checkpoint()
                summary = summarize(protocol, result, variant, launch)
                summaries.append(summary)
                emit(summary)
                if summary["status"] in {"unavailable", "language-unsupported"}:
                    return 2
                if summary["status"] not in {"exact-match", "exact-mismatch"}:
                    return 3 if summary["status"] in {"memory-pressure", "pressure-unknown", "active-vm", "native-heavy", "disk-space", "disk-unknown"} else 4
        totals = {}
        for variant in ["baseline", "topic-first"]:
            rows = [x for x in summaries if x["variant"] == variant]
            totals[variant] = {name: sum(x[name] for x in rows)
                               for name in ["expected", "attempted", "generated", "nativeFailures",
                                            "intentMatches", "topicMatches"]}
            totals[variant]["gatePassed"] = (len(rows) == 2 and all(x["status"] == "exact-match" for x in rows))
            totals[variant]["groups"] = []
            for group in ["original-three", "fixed-additional-three"]:
                pieces = [g for x in rows for g in x["groups"] if g["group"] == group]
                totals[variant]["groups"].append(dict(
                    {key: sum(x[key] for x in pieces)
                     for key in ["expected", "attempted", "generated", "nativeFailures", "intentMatches", "topicMatches"]},
                    group=group))
        final = {"event": "comparison", "status": "complete", "variants": totals,
                 "historicalTopicMatches": 8, "historicalExpected": 12,
                 "sampling": "unchanged-default", "isCausalProof": False,
                 "isAppColdLaunchGate": False}
        emit(final)
        (run_dir / "summary.json").write_text(json.dumps(final, sort_keys=True, indent=2) + "\n")
        return 0 if all(v["gatePassed"] for v in totals.values()) else 1


def main():
    parser = ClosedArgumentParser(description=__doc__, add_help=False)
    parser.add_argument("--execute-after-handoff", action="store_true")
    parser.add_argument("--compile-only-after-handoff", action="store_true")
    parser.add_argument("--freeze-sha256")
    original_handlers = {}
    installed_handlers = []
    native_mode = False
    result = 4
    try:
        args = parser.parse_args()
        freeze, _ = verify_files(args.freeze_sha256)
        if args.execute_after_handoff and args.compile_only_after_handoff:
            raise Stop("invalid-arguments")
        if not args.execute_after_handoff and not args.compile_only_after_handoff:
            print(json.dumps({"event": "prepare-check", "status": "verified", "freezeSHA256": freeze,
                              "nativeToolsCalled": False, "compiled": False, "attempts": 0}, sort_keys=True))
            result = 0
        else:
            if args.freeze_sha256 is None:
                raise Stop("external-freeze-required")
            native_mode = True
            for number in (signal.SIGTERM, signal.SIGINT):
                original_handlers[number] = signal.getsignal(number)
            for number in (signal.SIGTERM, signal.SIGINT):
                signal.signal(number, request_cancel)
                installed_handlers.append(number)
            cancellation_checkpoint()
            result = run_experiment(freeze, compile_only=args.compile_only_after_handoff)
            cancellation_checkpoint()
    except Stop as error:
        terminal_event({"event": "runner", "status": "stopped", "reason": error.reason,
                        "exception": safe_exception(error)})
        result = 4
    except BaseException as error:
        terminal_event({"event": "runner", "status": "stopped", "reason": "internal-error",
                        "exception": safe_exception(error)})
        result = 4
    finally:
        # Pending cancellation never bypasses owned-lease cleanup.
        for child in OWNED_CHILDREN:
            try:
                child.stop()
            except BaseException as error:
                terminal_event({"event": "runner", "status": "stopped", "reason": "cleanup-failure",
                                "exception": safe_exception(error)})
                result = 4
            if not terminal_event(owned_final_status(child)):
                result = 4
        for number in reversed(installed_handlers):
            try:
                signal.signal(number, original_handlers[number])
            except BaseException as error:
                terminal_event({"event": "runner", "status": "stopped", "reason": "handler-restore-failure",
                                "exception": safe_exception(error)})
                result = 4
    if native_mode and CANCEL_REQUESTED:
        terminal_event({"event": "runner", "status": "stopped", "reason": "cancelled",
                        "cancellationRequested": True})
        result = 4
    return result


if __name__ == "__main__":
    sys.exit(main())
