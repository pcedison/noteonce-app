import copy
import importlib
import json
import contextlib
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest
from unittest import mock


def identity():
    return dict(sourceBase='58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87',
                productUnchanged=True, sourceSdkExact=True, targetSdkExact=True,
                targetHash='3afb7cdec20a99fa39a9da86b0da1751a9fb879e3fcba6d2b7764c17de989251',
                targetPackage='invalid.noteonce.lab.r110',
                certificate='fac61745dc0903786fb9ede62a962b399f7348f0bb6f899b8332667591033b9c',
                targetDebuggable=True, avd='NoteOnce-durability-1d15',
                serial='emulator-5584', adbPort=5042, noOtherVM=True,
                pressure=1, freeDiskGiB=3.0, targetPID='', targetStopped=True,
                testAbsent=True, qaHash='a'*64,
                guestEpochSeconds=1797827000,
                permissions=['POST_NOTIFICATIONS:false'],
                settings=dict(zone='Asia/Taipei', autoTime=1, autoZone=1,
                              wifi=0, airplane=1, reverse=[]))


def artifact():
    return dict(testHash='b'*64, qaHash='a'*64, targetHash=identity()['targetHash'],
                package='invalid.noteonce.lab.r110.availabilitytest',
                targetPackage='invalid.noteonce.lab.r110',
                runner='invalid.noteonce.lab.r110.availabilitytest.SdkStatusInstrumentation',
                certificate=identity()['certificate'], debuggable=True, testOnly=True,
                minSdk=26, targetSdk=36, permissions=[], components=[],
                dexOnlyRunner=True, apkBytesVerified=True)


class FakeOps:
    def __init__(self):
        self.value = identity()
        self.events = []
        self.installed = None
        self.fail_invoke = False
        self.wrong_test_after_install = False
        self.changed_permissions = False
        self.power_wrong_vm = False
        self.drift_after_install = None
        self.guest_advance = 0
        self.shutdown_change = {}

    def inspect(self):
        self.events.append('inspect')
        return copy.deepcopy(self.value)

    def checkpoint(self, label):
        self.events.append('checkpoint-' + label)

    def install_test(self, item):
        self.events.append('install-test')
        self.installed = 'c'*64 if self.wrong_test_after_install else item['testHash']
        if self.drift_after_install is not None:
            self.value.update(self.drift_after_install)

    def test_identity(self):
        self.events.append('test-identity')
        return self.installed

    def instrument_once(self):
        self.events.append('instrument')
        self.value['targetStopped'] = False
        if self.fail_invoke:
            raise RuntimeError('private error text must not be recorded')
        record = dict(schema=1, boundary='sdk-only', sdk='genai-prompt:1.0.0-beta4',
                      config='default', operation='checkStatus', outcome='STATUS',
                      featureStatus='UNAVAILABLE', featureStatusInt=0,
                      genAiErrorCode=None, elapsedMs=30, closeOutcome='CLOSED',
                      workerTerminated=True, requestCount=1)
        return 'INSTRUMENTATION_STATUS: sdkProbe='+json.dumps(record)+'\nINSTRUMENTATION_CODE: -1\n', 0

    def restore_stopped(self):
        self.events.append('tail-restore-stopped')
        self.value['targetStopped'] = True
        self.value['guestEpochSeconds'] += self.guest_advance
        if self.changed_permissions:
            self.value['permissions'] = ['unexpected-change']

    def uninstall_test(self):
        self.events.append('uninstall-test')
        self.installed = None

    def shutdown_identity(self):
        return 'foreign' if self.power_wrong_vm else 'NoteOnce-durability-1d15'

    def standard_shutdown(self):
        self.events.append('tail-sync-standard-shutdown')
        return dict(adbOffline=True, emulatorExit=0, ownAdbStopped=True,
                    guestSyncExit=0, ownForwardsRemoved=True, guestShutdownExit=255,
                    **self.shutdown_change)


class DriverTest(unittest.TestCase):
    def setUp(self):
        try:
            self.driver = importlib.import_module('driver')
        except ModuleNotFoundError:
            self.fail('SDK-only phase driver is not implemented yet')

    def test_every_failed_identity_gate_blocks_all_mutations(self):
        changes = dict(sourceBase='wrong', productUnchanged=False, sourceSdkExact=False,
                       targetSdkExact=False, targetHash='d'*64, targetPackage='wrong',
                       certificate='d'*64, targetDebuggable=False, avd='wrong',
                       serial='wrong', adbPort=5037, noOtherVM=False, pressure=2,
                       freeDiskGiB=2.24, targetPID='999', targetStopped=False,
                       testAbsent=False, qaHash='d'*64)
        for key, value in changes.items():
            with self.subTest(key=key), tempfile.TemporaryDirectory() as directory:
                ops = FakeOps(); ops.value[key] = value
                with self.assertRaises(ValueError):
                    self.driver.run_policy(ops, Path(directory)/'run', Path(directory)/'claims', artifact())
                self.assertEqual(ops.events, ['inspect'])

    def test_artifact_negative_gates_prevent_install(self):
        changes = dict(testHash='not-a-hash', qaHash='d'*64, targetHash='d'*64,
                       package='wrong', targetPackage='wrong', runner='wrong',
                       certificate='d'*64, debuggable=False, testOnly=False,
                       minSdk=25, targetSdk=35, permissions=['INTERNET'],
                       components=['Activity'], dexOnlyRunner=False, apkBytesVerified=False)
        for key, value in changes.items():
            with self.subTest(key=key), tempfile.TemporaryDirectory() as directory:
                ops = FakeOps(); candidate = artifact(); candidate[key] = value
                with self.assertRaises(ValueError):
                    self.driver.run_policy(ops, Path(directory)/'run', Path(directory)/'claims', candidate)
                self.assertEqual(ops.events, ['inspect'])

    def test_positive_policy_orders_checkpoint_one_shot_and_tail_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            ops = FakeOps()
            result = self.driver.run_policy(ops, Path(directory)/'run', Path(directory)/'claims', artifact())
            self.assertEqual(result['classification'], 'OBSERVED_STATUS')
            self.assertTrue(result['cleanupComplete'])
            self.assertEqual(ops.events.count('instrument'), 1)
            self.assertLess(ops.events.index('checkpoint-before'), ops.events.index('install-test'))
            self.assertLess(ops.events.index('instrument'), ops.events.index('tail-restore-stopped'))
            self.assertLess(ops.events.index('checkpoint-after'), ops.events.index('tail-sync-standard-shutdown'))
            self.assertTrue((Path(directory)/'run/receipt.json').is_file())
            self.assertEqual(len(list((Path(directory)/'claims').glob('*.json'))), 1)

    def test_persistent_claim_blocks_retry_even_in_new_run_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            self.driver.run_policy(FakeOps(), root/'first', root/'claims', artifact())
            ops=FakeOps()
            with self.assertRaises(ValueError):
                self.driver.run_policy(ops, root/'second', root/'claims', artifact())
            self.assertNotIn('install-test', ops.events)
            self.assertNotIn('instrument', ops.events)

    def test_invoke_failure_still_restores_uninstalls_and_powers_off(self):
        with tempfile.TemporaryDirectory() as directory:
            ops=FakeOps();ops.fail_invoke=True
            result=self.driver.run_policy(ops, Path(directory)/'run', Path(directory)/'claims', artifact())
            self.assertEqual(result['classification'], 'BLOCKED')
            self.assertTrue(result['cleanupComplete'])
            self.assertEqual(ops.events.count('instrument'),1)
            self.assertIn('uninstall-test',ops.events)
            self.assertIn('tail-sync-standard-shutdown',ops.events)
            self.assertNotIn('private',json.dumps(result))

    def test_wrong_post_install_bytes_never_invoke_or_uninstall_unknown_apk(self):
        with tempfile.TemporaryDirectory() as directory:
            ops=FakeOps();ops.wrong_test_after_install=True
            result=self.driver.run_policy(ops, Path(directory)/'run', Path(directory)/'claims', artifact())
            self.assertEqual(result['classification'],'BLOCKED')
            self.assertFalse(result['cleanupComplete'])
            self.assertNotIn('instrument',ops.events)
            self.assertNotIn('uninstall-test',ops.events)

    def test_permissions_mismatch_is_not_silently_fixed_or_reported_restored(self):
        with tempfile.TemporaryDirectory() as directory:
            ops=FakeOps();ops.changed_permissions=True
            result=self.driver.run_policy(ops, Path(directory)/'run', Path(directory)/'claims', artifact())
            self.assertEqual(result['classification'],'INCOMPLETE')
            self.assertFalse(result['cleanupComplete'])
            self.assertIn('RESTORE_STATE_MISMATCH',result['cleanupFailures'])

    def test_shutdown_refuses_foreign_vm_without_touching_it(self):
        with tempfile.TemporaryDirectory() as directory:
            ops=FakeOps();ops.power_wrong_vm=True
            result=self.driver.run_policy(ops, Path(directory)/'run', Path(directory)/'claims', artifact())
            self.assertFalse(result['cleanupComplete'])
            self.assertNotIn('tail-sync-standard-shutdown',ops.events)
            self.assertIn('SHUTDOWN_IDENTITY_MISMATCH',result['cleanupFailures'])

    def test_java_plan_uses_explicit_bounded_heaps_and_only_core_test_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            commands=self.driver.java_plan(Path(directory)/'new')
            self.assertIn('-J-Xmx256m',commands[0])
            self.assertIn('--release',commands[0]);self.assertIn('8',commands[0])
            self.assertIn('-Xmx128m',commands[1])
            self.assertFalse(any('SdkStatusInstrumentation.java' in x for command in commands for x in command))

    def test_preinvoke_drift_or_resource_stop_never_calls_sdk(self):
        for change in [{'qaHash':'d'*64},{'pressure':2},{'freeDiskGiB':2.24},{'noOtherVM':False}]:
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                ops=FakeOps();ops.drift_after_install=change
                result=self.driver.run_policy(ops,Path(directory)/'run',Path(directory)/'claims',artifact())
                self.assertEqual(result['classification'],'BLOCKED')
                self.assertNotIn('instrument',ops.events)

    def test_cli_default_is_only_plan_and_java_needs_explicit_flag(self):
        with mock.patch.object(self.driver,'execute_java_only',side_effect=AssertionError('must not execute')):
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(self.driver.main(['plan']),0)
            self.assertEqual(json.loads(stdout.getvalue())['stage'],'plan only; no command executed')
            with self.assertRaises(ValueError):self.driver.main(['java'])
            with self.assertRaises(ValueError):self.driver.main(['plan','--execute-java-only'])

    def test_driver_optimized_modes_refuse_before_followup_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            sentinel=Path(directory)/'driver-imported'
            script='import driver;from pathlib import Path;Path('+repr(str(sentinel))+').write_text("bad")'
            for argv,opt in [(['-O'],None),([], '1')]:
                env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'};env.pop('PYTHONOPTIMIZE',None)
                if opt:env['PYTHONOPTIMIZE']=opt
                child=subprocess.run([sys.executable,*argv,'-c',script],env=env,capture_output=True,text=True)
                self.assertNotEqual(child.returncode,0)
                self.assertFalse(sentinel.exists())
            env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'};env.pop('PYTHONOPTIMIZE',None)
            control=subprocess.run([sys.executable,'-c',script],env=env,capture_output=True,text=True)
            self.assertEqual(control.returncode,0,control.stderr)
            self.assertTrue(sentinel.is_file())

    def test_guest_clock_must_advance_by_elapsed_not_literal_epoch_equality(self):
        for advance, complete in [(20,True),(0,False)]:
            with self.subTest(advance=advance), tempfile.TemporaryDirectory() as directory:
                ops=FakeOps();ops.guest_advance=advance
                times=iter([0,20])
                result=self.driver.run_policy(ops,Path(directory)/'run',Path(directory)/'claims',
                                              artifact(),clock=lambda:next(times))
                self.assertEqual(result['cleanupComplete'],complete)
                self.assertFalse(result['clockCheck']['wallClockResetAttempted'])

    def test_java_monitor_normal_exit_never_signals_cached_group(self):
        class Child:
            pid=987654
            returncode=0
            def poll(self):return self.returncode
            def wait(self,timeout):return 0
        forbidden=lambda *args: (_ for _ in ()).throw(AssertionError('must not signal/inspect exited PID'))
        result=self.driver.monitor_java_child(Child(),snapshot=forbidden,clock=lambda:0,
                                              pause=forbidden,group_of=forbidden,send=forbidden,popen_type=Child)
        self.assertEqual(result['exit'],0);self.assertIsNone(result['stopReason'])

    def test_java_monitor_resource_stop_signals_only_owned_group_once(self):
        class Child:
            pid=987654
            returncode=None
            def poll(self):return self.returncode
            def wait(self,timeout):return self.returncode
        child=Child();signals=[]
        def send(group,sig):signals.append((group,sig));child.returncode=130
        result=self.driver.monitor_java_child(child,snapshot=lambda group:dict(pressure=2,
            freeDiskGiB=3,foreignClosedSet=[],bootedIOSCount=0),clock=lambda:0,
            pause=lambda duration:None,group_of=lambda pid:pid,send=send,popen_type=Child)
        self.assertEqual(len(signals),1);self.assertEqual(signals[0][0],child.pid)
        self.assertEqual(result['exit'],130);self.assertIsNotNone(result['stopReason'])

    def test_java_monitor_refuses_foreign_group_without_signal(self):
        class Child:
            pid=987654
            returncode=None
            def poll(self):return None
        signals=[]
        with self.assertRaises(ValueError):
            self.driver.monitor_java_child(Child(),clock=lambda:0,group_of=lambda pid:765432,
                                            send=lambda *args:signals.append(args),popen_type=Child)
        self.assertEqual(signals,[])

    def test_initial_group_esrch_is_not_still_live_authority(self):
        class Child:
            pid=987654
            returncode=None
            calls=0
            def poll(self):
                self.calls+=1
                if self.calls>1:self.returncode=0
                return self.returncode
        signals=[]
        def missing(pid):raise ProcessLookupError()
        result=self.driver.monitor_java_child(Child(),clock=lambda:0,group_of=missing,
            send=lambda *args:signals.append(args),popen_type=Child)
        self.assertEqual(result['stopReason'],'INITIAL_PGID_ESRCH')
        self.assertEqual(result['exit'],0);self.assertEqual(signals,[])

    def test_shutdown_requires_actual_offline_normal_exit_and_strict_types(self):
        for key,value in [('adbOffline',False),('emulatorExit',1),('emulatorExit',False),
                          ('guestSyncExit',1),('guestShutdownExit',-1),('ownForwardsRemoved',False)]:
            with self.subTest(key=key,value=value),tempfile.TemporaryDirectory() as directory:
                ops=FakeOps()
                base=ops.standard_shutdown
                def changed():
                    result=base();result[key]=value;return result
                ops.standard_shutdown=changed
                result=self.driver.run_policy(ops,Path(directory)/'run',Path(directory)/'claims',artifact())
                self.assertFalse(result['cleanupComplete'])
                self.assertEqual(result['classification'],'INCOMPLETE')


if __name__=='__main__':
    unittest.main()
