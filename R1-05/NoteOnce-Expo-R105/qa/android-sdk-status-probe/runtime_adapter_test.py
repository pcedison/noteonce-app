import json
from pathlib import Path
import signal
import tempfile
import contextlib
import io
import subprocess
import unittest
from unittest import mock

import runtime_adapter as adapter
import runtime_binding as binding
import process_owner


class RuntimePolicyTest(unittest.TestCase):
    def test_cleanup_cannot_hide_a_second_instrument_or_install(self):
        self.assertTrue(adapter.fixed_adb_allowed(adapter.INSTRUMENT))
        self.assertFalse(adapter.fixed_adb_allowed(adapter.INSTRUMENT,cleanup=True))
        self.assertFalse(adapter.fixed_adb_allowed(('install','-t','owned.apk'),cleanup=True,apk_path='owned.apk'))
        self.assertFalse(adapter.fixed_adb_allowed(('uninstall',adapter.TARGET),cleanup=True))
        self.assertFalse(adapter.fixed_adb_allowed(('shell','am','force-stop','foreign'),cleanup=True))

    def test_install_is_fixed_t_only_not_r_clear_or_foreground(self):
        self.assertTrue(adapter.fixed_adb_allowed(('install','-t','owned.apk'),apk_path='owned.apk'))
        for args in [('install','-r','owned.apk'),('shell','pm','clear',adapter.TARGET),
                     ('shell','am','start',adapter.TARGET+'/.MainActivity'),
                     ('shell','settings','put','global','auto_time','1')]:
            self.assertFalse(adapter.fixed_adb_allowed(args,apk_path='owned.apk'))

    def test_adb_server_exit_blocks_before_any_command(self):
        ops=adapter.AdbOps.__new__(adapter.AdbOps)
        ops.server=mock.Mock(returncode=0);ops.apk=Path('owned.apk');ops.paths=set()
        with mock.patch.object(process_owner,'checked_output')as call:
            with self.assertRaises(ValueError):ops.adb(('get-state',))
            call.assert_not_called()

    def test_only_fixed_package_paths_can_be_hashed(self):
        ops=adapter.AdbOps.__new__(adapter.AdbOps);ops.paths=set()
        ops.adb=mock.Mock(return_value=('package:/sdcard/foreign.apk\n',0));ops.stream=mock.Mock()
        with self.assertRaises(ValueError):ops.installed(adapter.TARGET)
        ops.stream.assert_not_called()
        with self.assertRaises(ValueError):ops.installed('foreign')

    def test_wrong_test_bytes_refuse_uninstall_and_wrong_target_refuses_stop(self):
        ops=adapter.AdbOps.__new__(adapter.AdbOps);ops.vm=mock.Mock();ops.installed=mock.Mock(return_value='0'*64)
        ops.adb=mock.Mock()
        with self.assertRaises(ValueError):ops.uninstall_test()
        with self.assertRaises(ValueError):ops.restore_stopped()
        ops.adb.assert_not_called()

    def test_live_guest_prevents_server_stop(self):
        ops=adapter.AdbOps.__new__(adapter.AdbOps);ops.emulator=mock.Mock()
        ops.emulator.poll.return_value=None
        with mock.patch.object(process_owner,'cleanup_output')as call:
            with self.assertRaises(ValueError):ops.stop_server()
            call.assert_not_called()

    def test_protocol_only_vm_lease_never_receives_host_signal(self):
        class VM:
            pid=987654;returncode=None;_noteonce_lease_role='protocol-only'
            def poll(self):return None
            def wait(self,timeout):raise subprocess.TimeoutExpired('fake',timeout)
        with mock.patch.object(process_owner.os,'killpg')as send:
            with self.assertRaises(ValueError):process_owner.interrupt_owned(VM(),popen_type=VM)
            result=process_owner.interrupted_cleanup(VM())
            self.assertFalse(result['quiescent'])
            self.assertEqual(result['signal'],'PROTOCOL_ONLY_NO_HOST_SIGNAL')
            send.assert_not_called()

    def test_current_runtime_source_does_not_participate_in_request_key(self):
        original=binding.ONE_SHOT_KEY
        for field in ('buildQAHash','runtimeSourceHash'):
            with mock.patch.object(binding,'canonical_hash',return_value='changed-'+field):
                self.assertEqual(binding.ONE_SHOT_KEY,original)
        self.assertEqual(original,'9656c8ac3e2b69a6434f25ec319fa757c6adefd87c9a956d246813578ac93652')

    def test_artifact_a_does_not_become_runtime_b(self):
        accepted={'buildQAHash':'a'*64}
        result=adapter.artifact_envelope(accepted)
        self.assertEqual(result['qaHash'],'a'*64)
        self.assertNotIn('runtimeSourceHash',result)

    def test_foreground_readiness_handles_fragmented_protocol_without_cli(self):
        class Channel:
            pieces=iter((b'O',b'KAY',b'000',b'4',b'002',b'9'))
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def sendall(self,value):self.sent=value
            def recv(self,size):return next(self.pieces)
        channel=Channel();server=mock.Mock();server.poll.return_value=None
        with mock.patch.object(adapter.process_owner,'cancellation_boundary'),mock.patch.object(adapter.socket,'create_connection',return_value=channel),mock.patch.object(adapter.subprocess,'Popen')as process:
            adapter.wait_foreground_server(server)
            process.assert_not_called()
        self.assertEqual(channel.sent,b'000chost:version')

    def test_foreground_server_failure_never_uses_autostarting_client(self):
        server=mock.Mock();server.poll.return_value=1
        with mock.patch.object(adapter.process_owner,'cancellation_boundary'),mock.patch.object(adapter.socket,'create_connection')as channel,mock.patch.object(adapter.subprocess,'Popen')as process:
            with self.assertRaises(ValueError):adapter.wait_foreground_server(server)
            channel.assert_not_called();process.assert_not_called()


class RuntimeBoundaryTest(unittest.TestCase):
    def test_long_command_resource_stop_interrupts_only_exact_client_no_raw_output(self):
        class Pipe:
            def close(self):pass
        child=mock.Mock();child.stdout=Pipe();child.stderr=Pipe();child.poll.return_value=None
        child.wait.return_value=130
        selector=mock.MagicMock();selector.get_map.return_value={1:1}
        ops=adapter.AdbOps.__new__(adapter.AdbOps);ops.command_log=[]
        ops.guard_resources=mock.Mock(side_effect=[None,ValueError('resource')])
        with mock.patch.object(process_owner,'spawn',return_value=child),mock.patch.object(process_owner,'cancelled',return_value=False),mock.patch.object(process_owner,'interrupt_owned')as send,mock.patch.object(adapter.selectors,'DefaultSelector',return_value=selector),mock.patch.object(adapter.time,'monotonic',side_effect=[0,3,3]):
            with self.assertRaises(ValueError):ops.owned_long_command(['fixed-client'],30,'instrument')
        send.assert_called_once_with(child)
        self.assertEqual(ops.guard_resources.call_count,2)
        self.assertEqual(ops.command_log[0]['stopReason'],'RESOURCE_STOP')
        self.assertFalse(ops.command_log[0]['unvalidatedOutputSaved'])
        self.assertNotIn('stdout',ops.command_log[0])

    def test_cancelled_host_observers_use_only_fixed_cleanup_helpers(self):
        outputs=['1','',json.dumps({'devices':{}})]
        with mock.patch.object(process_owner,'cleanup_output',side_effect=outputs)as read,mock.patch.object(process_owner,'checked_output',side_effect=AssertionError('cancelled normal helper')):
            value=adapter.driver.resource_snapshot(cleanup=True)
        self.assertEqual(value['pressure'],1)
        self.assertEqual([call.args[0]for call in read.call_args_list],[
            ['sysctl','-n','kern.memorystatus_vm_pressure_level'],
            ['ps','-Ao','pid=,pgid=,comm='],
            ['xcrun','simctl','list','devices','--json']])

    def test_partial_server_stop_uses_protocol_and_closes_parent_listener(self):
        server=mock.Mock();server.poll.return_value=None;server.wait.return_value=0
        listener=mock.Mock();listener.getsockname.return_value=('127.0.0.1',5042)
        channel=mock.MagicMock();channel.__enter__.return_value=channel
        with mock.patch.object(adapter.socket,'create_connection',return_value=channel),mock.patch.object(process_owner,'cleanup_output',side_effect=AssertionError('no CLI fallback')),mock.patch.object(process_owner.os,'killpg',side_effect=AssertionError('no host signal')):
            self.assertEqual(adapter.stop_foreground_server(server,listener),0)
        channel.sendall.assert_called_once_with(b'0009host:kill')
        listener.close.assert_called_once()

    def execute_mock(self,cancel_signal=None,startup_failure=False,server_stop_failure=False,late_cancel=None):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary).resolve();folder=root/'runtime-mock';folder.mkdir()
            file=folder/'binding.json';file.write_text(json.dumps({'buildQAHash':'a'*64,'runtimeSourceHash':'b'*64}))
            approved=adapter.prepare.digest(file)
            server=mock.Mock();server.pid=111111;server.poll.return_value=None
            emulator=mock.Mock();emulator.pid=222222;emulator.poll.return_value=None
            listener=mock.MagicMock();listener.fileno.return_value=5
            def close():listener.fileno.return_value=-1
            listener.close.side_effect=close
            ops=mock.Mock();ops.accepted={'buildQAHash':'a'*64};ops.command_log=[]
            ops.adb.return_value=('1',0)
            raw={'closed':'retained'}
            def policy(*args):
                emulator.poll.return_value=0
                if cancel_signal:process_owner._controller.mark(cancel_signal,None)
                return dict(classification='OBSERVED_STATUS',cleanupComplete=True,rawResult=raw)
            def stop(*args):
                if server_stop_failure:raise subprocess.TimeoutExpired('owned-server',5)
                server.poll.return_value=0;listener.close();return 0
            readiness=ValueError('failed ready')if startup_failure else None
            original_cleanup=process_owner.DeferredCancellation.cleanup;cleanup_calls=[]
            def cleanup(controller):
                result=original_cleanup(controller);cleanup_calls.append(1)
                if late_cancel and len(cleanup_calls)==late_cancel[0]:controller.mark(late_cancel[1],None)
                return result
            with contextlib.ExitStack()as stack:
                stack.enter_context(mock.patch.object(process_owner.DeferredCancellation,'cleanup',new=cleanup))
                stack.enter_context(mock.patch.object(adapter,'ROOT',root))
                stack.enter_context(mock.patch.object(binding,'CLAIMS',root/'claims'))
                stack.enter_context(mock.patch.object(binding,'validate'))
                stack.enter_context(mock.patch.object(adapter.driver,'resource_snapshot',return_value=dict(pressure=1,freeDiskGiB=3,foreignClosedSet=[],bootedIOSCount=0)))
                stack.enter_context(mock.patch.object(adapter.socket,'socket',return_value=listener))
                spawn=stack.enter_context(mock.patch.object(process_owner,'spawn',side_effect=[server,emulator]))
                stack.enter_context(mock.patch.object(adapter,'wait_foreground_server',side_effect=readiness))
                stack.enter_context(mock.patch.object(adapter,'AdbOps',return_value=ops))
                stack.enter_context(mock.patch.object(adapter.driver,'run_policy',side_effect=policy))
                stopped=stack.enter_context(mock.patch.object(adapter,'stop_foreground_server',side_effect=stop))
                if server_stop_failure:
                    stack.enter_context(mock.patch.object(process_owner,'controller_cleanup',return_value=dict(quiescent=False,cancelled=False)))
                with contextlib.redirect_stdout(io.StringIO()):code=adapter.execute(file,approved)
            receipt=json.loads((folder/'runtime-receipt.json').read_text())
            return code,receipt,spawn.call_count,stopped.call_count,listener.close.call_count

    def test_term_or_int_after_valid_result_never_reports_complete(self):
        for number in(signal.SIGTERM,signal.SIGINT):
            with self.subTest(signal=number):
                code,result,_,_,_=self.execute_mock(cancel_signal=number)
                self.assertEqual(code,1);self.assertFalse(result['complete'])
                self.assertEqual(result['rawResult'],{'closed':'retained'})
                self.assertEqual(result['stopped'],'CONTROLLER_CANCELLED')
                self.assertTrue(result['ownChildrenQuiescent'])

    def test_late_cancel_after_snapshot_or_during_exit_cleanup_never_reports_complete(self):
        for point in(1,2):
            for number in(signal.SIGTERM,signal.SIGINT):
                with self.subTest(cleanupPoint=point,signal=number):
                    code,result,_,_,_=self.execute_mock(late_cancel=(point,number))
                    self.assertEqual(code,1);self.assertFalse(result['complete'])
                    self.assertTrue(result['controllerCleanup']['cancelled'])
                    self.assertEqual(result['controllerCleanup']['signal'],number)
                    self.assertTrue(result['cancellationFinalizedAfterHandlerRestore'])
                    self.assertEqual(result['rawResult'],{'closed':'retained'})

    def test_readiness_failure_before_ops_stops_server_and_closes_listener(self):
        code,result,spawn_count,stopped,closed=self.execute_mock(startup_failure=True)
        self.assertEqual(code,1);self.assertFalse(result['complete'])
        self.assertEqual(spawn_count,1);self.assertEqual(stopped,1)
        self.assertTrue(result['parentListenerClosed']);self.assertGreaterEqual(closed,1)

    def test_partial_startup_unknown_server_exit_stays_unquiesced(self):
        code,result,spawn_count,stopped,closed=self.execute_mock(startup_failure=True,server_stop_failure=True)
        self.assertEqual(code,1);self.assertFalse(result['complete'])
        self.assertFalse(result['ownChildrenQuiescent'])
        self.assertEqual(result['ownServerStopAfterGuestExit'],'UNPROVEN')
        self.assertEqual(spawn_count,1);self.assertEqual(stopped,1)
        self.assertTrue(result['parentListenerClosed'])




class Android15MetadataTest(unittest.TestCase):
    def test_scoped_uid(self):
        header = '  Package [' + adapter.TARGET + '] (23210ca):\n'
        for key in ('appId','userId'):
            dump = '    userId=99\n' + header + '    ' + key + '=10207\nOther:\n    appId=42'
            self.assertEqual(adapter.fixed_package_app_id(dump), dict(label=key,appId=10207))
        for dump in (header+'    appId=1', header+'    appId=10207\n    userId=10207',
                     header.replace(adapter.TARGET,'other')+'    appId=10207',
                     header+'Other:\n    appId=10207'):
            with self.assertRaises(ValueError):
                adapter.fixed_package_app_id(dump)

    def test_closed_error(self):
        for error in (ValueError('secret'), adapter.driver.GuardError('secret')):
            self.assertNotIn('secret',str(adapter.driver.closed_failure(error,'secret')))

    def test_power_help_on_stderr(self):
        ops=adapter.AdbOps.__new__(adapter.AdbOps)
        ops.vm=mock.Mock()
        ops.emulator=mock.Mock()
        ops.emulator.wait.return_value=0
        ops.stop_server=mock.Mock(return_value=0)
        def adb(args,**kw):
            if args==('shell','svc','power'):
                self.assertTrue(kw['both_streams'])
                return 'Perform a runtime shutdown and power off the device.',0
            return '',255 if args==('get-state',) else 0
        ops.adb=adb
        self.assertTrue(ops.standard_shutdown()['adbOffline'])

    def test_uid_requires_single_explicit_owner(self):
        row = 'package:' + adapter.TARGET + ' uid:10207'
        adapter.verify_unique_uid(row+'\n')
        for value in (row+'\n'+row, row+'\npackage:other uid:10207',
                      row.replace('10207','10208'), row.split()[0], ''):
            with self.assertRaisesRegex(ValueError,'UNIQUE_TARGET_UID'):
                adapter.verify_unique_uid(value)

if __name__=='__main__':unittest.main()
