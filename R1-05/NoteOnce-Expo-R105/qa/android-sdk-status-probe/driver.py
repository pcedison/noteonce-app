#!/usr/bin/env python3
"""Mock-testable SDK policy and bounded Java-only control CLI."""
import sys
if sys.flags.optimize:
    raise SystemExit('Refusing optimized Python before any process or mutation')

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import time
import uuid

import prepare
import protocol
import process_owner

HERE = Path(__file__).resolve().parent
BASE = prepare.BASE
TARGET_HASH = prepare.TARGET_HASH
CERT = prepare.CERT
AVD = 'NoteOnce-durability-1d15'
TEST = 'invalid.noteonce.lab.r110.availabilitytest'
TARGET = 'invalid.noteonce.lab.r110'
RUNNER = TEST + '.SdkStatusInstrumentation'
JDK = Path('/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home')


DIAGNOSTIC_CODES=frozenset(('BOOT_RESOURCE','EXISTING_GUEST_BOOT','OFFLINE_NO_REVERSE','BINARY_SETTINGS','STOPPED_STATE','ADB_COMMAND_FAILED','FIXED_PACKAGE_DUMP_SCOPE','PACKAGE_APP_ID_FORMAT','FIXED_TARGET_UID',
    'UNIQUE_TARGET_UID','RUN_AS_TARGET_UID','INSTALLED_TARGET_BYTES','STANDARD_GUEST_POWER',
    'SHUTDOWN_HELP_ONLY','OWN_ADB_CLIENT_STOPPED','FIXED_ADB_ALLOWLIST','OWN_FOREGROUND_SERVER_EXITED'))
DIAGNOSTIC_PHASES=frozenset(('binding','resource-preflight','server-start','server-ready','guest-boot',
    'initial-identity','checkpoint-before','install-test','precall-identity','instrument','sdk-output',
    'restore','uninstall-test','checkpoint-after','normal-shutdown','server-stop','runtime'))

class GuardError(ValueError):
    def __init__(self,code):
        self.code=code if code in DIAGNOSTIC_CODES else'GUARD_REJECTED'
        super().__init__(self.code)


def closed_failure(error,phase):
    """Never serialize an exception's text, dynamic class name or attributes."""
    types={ValueError:('ValueError','VALUE_ERROR'),TypeError:('TypeError','TYPE_ERROR'),
        KeyError:('KeyError','KEY_ERROR'),OSError:('OSError','OS_ERROR'),
        FileNotFoundError:('FileNotFoundError','FILE_NOT_FOUND'),FileExistsError:('FileExistsError','FILE_EXISTS'),
        PermissionError:('PermissionError','PERMISSION_ERROR'),UnicodeDecodeError:('UnicodeDecodeError','INVALID_UTF8'),
        subprocess.TimeoutExpired:('TimeoutExpired','CLIENT_DEADLINE'),
        process_owner.ControllerCancelled:('ControllerCancelled','CONTROLLER_CANCELLED'),
        process_owner.SpawnUnconfirmed:('SpawnUnconfirmed','SPAWN_UNCONFIRMED')}
    kind,code=('GuardError',error.code)if type(error)is GuardError else types.get(type(error),('OtherException','UNCLASSIFIED_EXCEPTION'))
    return dict(phase=phase if phase in DIAGNOSTIC_PHASES else'unknown',exceptionClass=kind,code=code)


def require(condition, code):
    if not condition:raise GuardError(code)


def exact(actual, expected):
    return type(actual) is type(expected) and actual == expected


def guard(current, artifact):
    fixed = dict(sourceBase=BASE, productUnchanged=True, sourceSdkExact=True,
                 targetSdkExact=True, targetHash=TARGET_HASH, targetPackage=TARGET,
                 certificate=CERT, targetDebuggable=True, avd=AVD,
                 serial='emulator-5584', adbPort=5042, noOtherVM=True,
                 pressure=1, targetPID='', targetStopped=True, testAbsent=True)
    for key, value in fixed.items():
        require(exact(current.get(key), value), 'IDENTITY_' + key)
    require(type(current.get('freeDiskGiB')) in (int, float) and current['freeDiskGiB'] >= 2.25,
            'RESOURCE_DISK')
    require(type(current.get('qaHash')) is str and re.fullmatch('[0-9a-f]{64}', current['qaHash']), 'QA_HASH')
    expected = dict(qaHash=current['qaHash'], targetHash=TARGET_HASH, package=TEST,
                    targetPackage=TARGET, runner=RUNNER, certificate=CERT,
                    debuggable=True, testOnly=True, minSdk=26, targetSdk=36,
                    permissions=[], components=[], dexOnlyRunner=True,
                    apkBytesVerified=True)
    for key, value in expected.items():
        require(exact(artifact.get(key), value), 'ARTIFACT_' + key)
    require(type(artifact.get('testHash')) is str and re.fullmatch('[0-9a-f]{64}', artifact['testHash']), 'TEST_HASH')
    require(type(current.get('permissions')) is list and type(current.get('settings')) is dict,
            'ORIGINAL_STATE')
    require(type(current.get('guestEpochSeconds')) is int and current['guestEpochSeconds'] > 0,
            'ORIGINAL_CLOCK')


def owned_target(current):
    return all(exact(current.get(k), v) for k, v in
               dict(sourceBase=BASE, productUnchanged=True, sourceSdkExact=True,
                    targetSdkExact=True, targetHash=TARGET_HASH, targetPackage=TARGET,
                    certificate=CERT, targetDebuggable=True, avd=AVD,
                    serial='emulator-5584', adbPort=5042).items())


def save_new(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def run_policy(ops, run_directory, claims_directory, artifact, clock=time.monotonic):
    """Fixed adapter policy; pure tests inject an entirely fake Ops object.

    runtime_adapter independently binds accepted byte/cert/manifest identities,
    fixed argv, observed VM, opaque backups, and normal emulator exit.
    A JSON boolean alone is not artifact verification.
    """
    original = ops.inspect()
    original_clock_monotonic = clock()
    guard(original, artifact)  # All identity failures precede every mutation.
    require(not run_directory.is_symlink() and not claims_directory.is_symlink(), 'PATH_SYMLINK')
    run_directory = run_directory.resolve()
    claims_directory = claims_directory.resolve()
    key = hashlib.sha256((TARGET_HASH + artifact['testHash'] + AVD + 'emulator-5584').encode()).hexdigest()
    require(not run_directory.exists(), 'RUN_ALREADY_EXISTS')
    require(not (claims_directory / (key + '.json')).exists(), 'ONE_SHOT_ALREADY_CLAIMED')
    run_directory.mkdir(parents=False, exist_ok=False)
    claims_directory.mkdir(parents=False, exist_ok=True)
    try:
        save_new(claims_directory / (key + '.json'), {
            'sourceBase': BASE, 'targetHash': TARGET_HASH, 'testHash': artifact['testHash'],
            'qaHash': original['qaHash'], 'AVD': AVD,
            'run': str(run_directory), 'utc': datetime.now(timezone.utc).isoformat()})
    except FileExistsError:
        raise ValueError('ONE_SHOT_ALREADY_CLAIMED') from None
    result = dict(classification='BLOCKED', cleanupComplete=False, failures=[],
                  cleanupFailures=[], invocationAttempted=False, targetHash=TARGET_HASH,
                  testHash=artifact['testHash'], originalStopped=True,
                  rawResult=None, sdkClassification=None)
    mutation_started = False
    phase='checkpoint-before'
    try:
        ops.checkpoint('before')
        mutation_started = True  # Install can partially succeed even if it raises.
        phase='install-test'
        ops.install_test(artifact)
        require(ops.test_identity() == artifact['testHash'], 'INSTALLED_TEST_IDENTITY')
        phase='precall-identity'
        fresh = ops.inspect()
        require(owned_target(fresh) and fresh['qaHash'] == original['qaHash'], 'PRECALL_OWNERSHIP')
        require(exact(fresh.get('pressure'), 1) and fresh.get('freeDiskGiB', 0) >= 2.25
                and fresh.get('noOtherVM') is True, 'PRECALL_RESOURCE')
        result['invocationAttempted'] = True
        phase='instrument'
        stdout, code = ops.instrument_once()  # Adapter must use only fixed runner, no -e.
        phase='sdk-output'
        parsed = protocol.parse(stdout, code)
        result['rawResult'] = parsed
        result['sdkClassification'] = protocol.classify(parsed)
        result['classification'] = result['sdkClassification']
        save_new(run_directory / 'sdk-result.json', parsed)
    except Exception as error:
        # Never serialize exception text, arbitrary framework output, or private data.
        result['failures'].append('OPERATION_BLOCKED')
        result['operationFailure']=closed_failure(error,phase)
    finally:
        begin_cleanup=getattr(ops,'begin_cleanup',None)
        if begin_cleanup is not None:begin_cleanup()
        if mutation_started:
            try:
                current = ops.inspect()
                require(owned_target(current), 'RESTORE_OWNERSHIP')
                ops.restore_stopped()  # Fixed own target only; original was true.
                current = ops.inspect()
                expected_epoch = original['guestEpochSeconds'] + max(0, clock()-original_clock_monotonic)
                actual_epoch = current.get('guestEpochSeconds')
                require(type(actual_epoch) is int, 'RESTORE_CLOCK_TYPE')
                result['clockCheck'] = dict(originalEpoch=original['guestEpochSeconds'],
                                            expectedEpochPlusElapsed=expected_epoch,
                                            actualEpoch=actual_epoch,
                                            deltaSeconds=actual_epoch-expected_epoch,
                                            wallClockResetAttempted=False)
                require(owned_target(current) and current.get('targetStopped') is True
                        and current.get('targetPID') == ''
                        and current.get('permissions') == original['permissions']
                        and current.get('settings') == original['settings']
                        and abs(actual_epoch-expected_epoch) <= 5, 'RESTORE_STATE')
            except Exception:
                result['cleanupFailures'].append('RESTORE_STATE_MISMATCH')
            try:
                require(ops.shutdown_identity() == AVD, 'TEST_CLEANUP_VM')
                installed = ops.test_identity()
                if installed is not None:
                    require(installed == artifact['testHash'], 'TEST_CLEANUP_IDENTITY')
                    ops.uninstall_test()  # Only fixed TEST, never TARGET.
                    require(ops.test_identity() is None, 'TEST_UNINSTALL_VERIFY')
            except Exception:
                result['cleanupFailures'].append('TEST_UNINSTALL_BLOCKED')
            try:
                require(owned_target(ops.inspect()), 'POSTCHECKPOINT_OWNERSHIP')
                ops.checkpoint('after')
            except Exception:
                result['cleanupFailures'].append('POSTCHECKPOINT_BLOCKED')
        try:
            require(ops.shutdown_identity() == AVD, 'SHUTDOWN_IDENTITY')
            shutdown = ops.standard_shutdown()  # Tail sync -> standard power-off only.
            expected = dict(adbOffline=True, emulatorExit=0, ownAdbStopped=True,
                            guestSyncExit=0, ownForwardsRemoved=True)
            require(type(shutdown) is dict and set(shutdown) == set(expected) | {'guestShutdownExit'},
                    'SHUTDOWN_FIELDS')
            require(all(exact(shutdown[k], v) for k, v in expected.items())
                    and type(shutdown['guestShutdownExit']) is int
                    and shutdown['guestShutdownExit'] in (0, 255), 'NORMAL_SHUTDOWN')
            result['shutdown'] = shutdown
        except Exception:
            result['cleanupFailures'].append('SHUTDOWN_IDENTITY_MISMATCH')
        result['cleanupComplete'] = not result['cleanupFailures']
        if result['cleanupFailures'] and result['classification'] != 'BLOCKED':
            result['classification'] = 'INCOMPLETE'
        save_new(run_directory / 'receipt.json', result)
    return result


def java_plan(output):
    classes = output / 'classes'
    return [[str(JDK / 'bin/javac'), '-J-Xms32m', '-J-Xmx256m',
             '-J-XX:MaxMetaspaceSize=128m', '-J-XX:-HeapDumpOnOutOfMemoryError',
             '-J-XX:+ExitOnOutOfMemoryError', '--release', '8', '-d', str(classes),
             str(HERE / 'ProbeCore.java'), str(HERE / 'ProbeCoreTest.java')],
            [str(JDK / 'bin/java'), '-Xms16m', '-Xmx128m', '-XX:MaxMetaspaceSize=96m',
             '-XX:-HeapDumpOnOutOfMemoryError', '-XX:+ExitOnOutOfMemoryError',
             '-cp', str(classes), 'invalid.noteonce.lab.r110.availabilitytest.ProbeCoreTest']]


def resource_snapshot(own_group=None,cleanup=False):
    # Three fixed metadata helpers only; cancellation cannot disable tail observation.
    output=process_owner.cleanup_output if cleanup else process_owner.checked_output
    pressure = int(output(['sysctl', '-n', 'kern.memorystatus_vm_pressure_level'], text=True, timeout=3))
    rows = output(['ps', '-Ao', 'pid=,pgid=,comm='], text=True, timeout=3).splitlines()
    names = {'java', 'javac', 'clang', 'clang++', 'swift-frontend', 'ninja',
             'cmake', 'xcodebuild', 'qemu-system-aarch64', 'emulator', 'xctest'}
    foreign = []
    for row in rows:
        fields = row.strip().split(None, 2)
        if len(fields) == 3 and Path(fields[2]).name in names and int(fields[1]) != own_group:
            foreign.append({'pid': int(fields[0]), 'pgid':int(fields[1]),'basename': Path(fields[2]).name})
    booted = json.loads(output(['xcrun', 'simctl', 'list', 'devices', '--json'], text=True, timeout=3))
    booted_count = sum(d.get('state') == 'Booted' for devices in booted['devices'].values() for d in devices)
    return dict(pressure=pressure, freeDiskGiB=shutil.disk_usage(prepare.LAB).free / 1024**3,
                foreignClosedSet=foreign, bootedIOSCount=booted_count)


def resource_ok(value):
    return value['pressure'] == 1 and value['freeDiskGiB'] >= 2.25 and not value['foreignClosedSet'] and value['bootedIOSCount'] == 0


def monitor_java_child(child, snapshot=resource_snapshot, clock=time.monotonic,
                       pause=time.sleep, group_of=os.getpgid, send=os.killpg,
                       popen_type=process_owner.POPEN):
    """One owned child, bounded time, no cached-PGID signal after normal exit."""
    began = clock()
    samples, reason = [], None
    process_owner.check_environment(reset=False)
    require(type(child) is popen_type, 'DIRECT_STRONG_POPEN_REQUIRED')
    if child.poll() is None:
        try:
            require(child.pid != os.getpgrp() and group_of(child.pid) == child.pid, 'OWN_PGID')
        except ProcessLookupError:
            code=child.poll()
            return dict(pid=child.pid,exit=code,stopReason='INITIAL_PGID_ESRCH',
                        samples=[],elapsedSeconds=clock()-began,quiescent=code is not None)
    while child.poll() is None:
        if process_owner.cancelled():
            reason='CONTROLLER_CANCELLED'
            process_owner.interrupt_owned(child,popen_type=popen_type,group_of=group_of,send=send)
            break
        try:
            value = snapshot(child.pid)
        except Exception:
            value = dict(pressure=-1, freeDiskGiB=0, foreignClosedSet=[], bootedIOSCount=0)
        samples.append(value)
        if not resource_ok(value) or clock() - began >= 30:
            reason = 'RESOURCE_FOREIGN_OR_DEADLINE'
            process_owner.interrupt_owned(child,popen_type=popen_type,group_of=group_of,send=send)
            break
        pause(.5)
    try:
        code = child.wait(timeout=10)
    except subprocess.TimeoutExpired:
        code = None
    return dict(pid=child.pid, exit=code, stopReason=reason, samples=samples,
                elapsedSeconds=clock()-began, quiescent=code is not None)


def execute_java_only():
    """Explicit future handoff only. No SDK adapter, APK, ADB or VM operation."""
    before = prepare.check()
    first = resource_snapshot()
    require(resource_ok(first), 'JAVA_START_RESOURCE_OR_FOREIGN_HEAVY')
    output = prepare.LAB / 'evidence/android-query-availability' / (
        'java-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
    output.mkdir(exist_ok=False)
    (output / 'classes').mkdir()
    commands = java_plan(output)
    receipt = dict(stage='Java Core only; no Android/SDK', inputs=before,
                   start=first, commands=commands, steps=[], complete=False)
    active_child = None
    try:
        for index, argv in enumerate(commands):
            require(resource_ok(resource_snapshot()), 'JAVA_STEP_RESOURCE_OR_FOREIGN_HEAVY')
            with (output / ('step-' + str(index) + '.log')).open('xb') as log:
                active_child = process_owner.spawn(argv, stdout=log, stderr=subprocess.STDOUT,
                                                   start_new_session=True)
                observed = monitor_java_child(active_child)
                receipt['steps'].append(dict(argv=argv, **observed))
            if observed['stopReason'] is not None or observed['exit'] != 0:
                break
    except BaseException as error:
        receipt['driverFailure'] = 'JAVA_SUPERVISOR_GUARD_OR_IO_FAILURE'
        receipt['spawnUnconfirmed']=isinstance(error,process_owner.SpawnUnconfirmed)
        receipt['interruptedCleanup']=process_owner.interrupted_cleanup(active_child)
        if not receipt['interruptedCleanup']['quiescent']:
            receipt['unquiescedChildPID']=active_child.pid
    try:
        receipt['inputsAfter'] = prepare.check()
        receipt['inputIdentityExact'] = receipt['inputsAfter'] == before
    except BaseException:
        receipt['inputIdentityExact'] = False
        receipt['inputFailure'] = 'POSTCHECK_FAILED'
    receipt['complete'] = (len(receipt['steps']) == 2 and receipt['inputIdentityExact']
                           and 'driverFailure' not in receipt
                           and all(v['exit'] == 0 and v['stopReason'] is None for v in receipt['steps']))
    receipt['ownershipContractIntact']=process_owner.contract_intact()
    receipt['controllerCleanup']=process_owner.controller_cleanup()
    receipt['ownChildrenQuiescent'] = (receipt['ownershipContractIntact']
        and receipt['controllerCleanup']['quiescent']
        and not receipt.get('spawnUnconfirmed',False)
        and 'unquiescedChildPID' not in receipt
        and all(v['quiescent'] for v in receipt['steps']))
    receipt['complete']=(receipt['complete'] and receipt['ownChildrenQuiescent']
                         and not receipt['controllerCleanup']['cancelled'])
    save_new(output / 'receipt.json', receipt)
    print(json.dumps({'receipt': str(output / 'receipt.json'), 'complete': receipt['complete']}))
    return 0 if receipt['complete'] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('plan', 'java'), nargs='?', default='plan')
    parser.add_argument('--execute-java-only', action='store_true')
    args = parser.parse_args(argv)
    if args.phase == 'java':
        require(args.execute_java_only, 'EXPLICIT_JAVA_HANDOFF_FLAG_REQUIRED')
        with process_owner.DeferredCancellation():
            return execute_java_only()
    require(not args.execute_java_only, 'JAVA_FLAG_WITH_PLAN')
    print(json.dumps({'stage': 'plan only; no command executed',
                      'commands': java_plan(prepare.LAB / 'evidence/android-query-availability/JAVA-NEW-RUN'),
                      'SDK_runtime_CLI': 'NOT_ENABLED; mock-tested policy only'}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
