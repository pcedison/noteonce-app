import importlib
import signal
import threading
import unittest
from unittest import mock


class OwnershipTest(unittest.TestCase):
    def setUp(self):
        try:self.owner=importlib.import_module('process_owner')
        except ModuleNotFoundError:self.fail('Fail-closed child ownership guard not implemented yet')

    def test_ignored_or_custom_sigchld_rejects_before_reset(self):
        for handler in [signal.SIG_IGN,lambda *_:None]:
            with self.subTest(handler=handler),mock.patch.object(self.owner.signal,'getsignal',return_value=handler),mock.patch.object(self.owner.signal,'signal')as reset:
                with self.assertRaises(ValueError):self.owner.check_environment(reset=True)
                reset.assert_not_called()

    def test_non_cpython_non_mainthread_or_other_threads_reject(self):
        for patch in [mock.patch.object(self.owner.platform,'python_implementation',return_value='PyPy'),
                      mock.patch.object(self.owner.threading,'current_thread',return_value=object()),
                      mock.patch.object(self.owner.threading,'active_count',return_value=2)]:
            with patch,mock.patch.object(self.owner.signal,'signal')as reset:
                with self.assertRaises(ValueError):self.owner.check_environment(reset=True)
                reset.assert_not_called()

    def test_default_reset_explicitly_clears_inherited_nocldwait(self):
        with mock.patch.object(self.owner.signal,'getsignal',return_value=signal.SIG_DFL),mock.patch.object(self.owner.signal,'signal')as reset:
            self.owner.check_environment(reset=True)
            reset.assert_called_once_with(signal.SIGCHLD,signal.SIG_DFL)

    def test_done_before_signal_never_calls_getpgid_or_signal(self):
        class Child:
            pid=987654
            returncode=None
            def poll(self):self.returncode=0;return 0
        child=Child()
        with mock.patch.object(self.owner.os,'getpgid')as group,mock.patch.object(self.owner.os,'killpg')as send:
            self.assertEqual(self.owner.interrupt_owned(child,popen_type=Child),'ALREADY_EXITED')
            group.assert_not_called();send.assert_not_called()

    def test_handler_drift_after_start_blocks_signal(self):
        class Child:
            pid=987654
            returncode=None
            def poll(self):return None
        with mock.patch.object(self.owner.signal,'getsignal',return_value=signal.SIG_IGN),mock.patch.object(self.owner.os,'killpg')as send:
            with self.assertRaises(ValueError):self.owner.interrupt_owned(Child(),popen_type=Child)
            send.assert_not_called()

    def test_single_signal_only_exact_live_owned_group(self):
        class Child:
            pid=987654
            returncode=None
            def poll(self):return None
        child=Child()
        with mock.patch.object(self.owner.os,'getpgid',return_value=child.pid),mock.patch.object(self.owner.os,'killpg')as send:
            self.assertEqual(self.owner.interrupt_owned(child,popen_type=Child),'SIGINT_SENT')
            self.assertEqual(self.owner.interrupt_owned(child,popen_type=Child),'ALREADY_REQUESTED')
            send.assert_called_once_with(child.pid,signal.SIGINT)

    def test_exit_after_group_check_is_reaped_without_signal(self):
        class Child:
            pid=987654
            returncode=None
            polls=0
            def poll(self):
                self.polls+=1
                if self.polls>=2:self.returncode=0
                return self.returncode
        with mock.patch.object(self.owner.os,'getpgid',return_value=987654),mock.patch.object(self.owner.os,'killpg')as send:
            self.assertEqual(self.owner.interrupt_owned(Child(),popen_type=Child),'ALREADY_EXITED')
            send.assert_not_called()

    def test_spawn_checks_before_constructor_and_constructor_interrupt_is_unknown(self):
        with mock.patch.object(self.owner.signal,'getsignal',return_value=signal.SIG_IGN),mock.patch.object(self.owner,'POPEN')as constructor:
            with self.assertRaises(ValueError):self.owner.spawn(['not-executed'],start_new_session=True)
            constructor.assert_not_called()
        with mock.patch.object(self.owner.signal,'signal'),mock.patch.object(self.owner,'POPEN',side_effect=KeyboardInterrupt):
            with self.owner.DeferredCancellation():
                with self.assertRaises(self.owner.SpawnUnconfirmed):
                    self.owner.spawn(['not-executed'],start_new_session=True)

    def test_deferred_handlers_only_mark_restore_and_never_mask_child_signals(self):
        original={signal.SIGCHLD:signal.SIG_DFL,signal.SIGINT:object(),signal.SIGTERM:signal.SIG_DFL}
        handlers=dict(original)
        def setter(number,value):previous=handlers[number];handlers[number]=value;return previous
        with mock.patch.object(self.owner.signal,'getsignal',side_effect=lambda number:handlers[number]),mock.patch.object(self.owner.signal,'signal',side_effect=setter),mock.patch.object(self.owner.signal,'pthread_sigmask',side_effect=AssertionError('must not mask')):
            with self.owner.DeferredCancellation()as controller:
                handlers[signal.SIGINT](signal.SIGINT,None)
                self.assertTrue(controller.cancelled)
                self.assertEqual(controller.signal_number,signal.SIGINT)
                self.assertIs(self.owner._controller,controller)
            self.assertEqual(handlers,original)
            self.assertIsNone(self.owner._controller)

    def test_signal_at_popen_return_assignment_gap_cannot_lose_strong_child(self):
        class Child:
            pid=987654
            returncode=None
        child=Child()
        cleanup=dict(quiescent=True,exit=0,signal='MOCK_ONLY',ownershipContractIntact=True)
        with mock.patch.object(self.owner.signal,'signal'),mock.patch.object(self.owner,'interrupted_cleanup',return_value=cleanup)as clean:
            with self.owner.DeferredCancellation()as controller:
                def returned(*args,**kwargs):
                    controller.mark(signal.SIGTERM,None)
                    return child
                with mock.patch.object(self.owner,'POPEN',side_effect=returned):
                    assigned=self.owner.spawn(['not-executed'],start_new_session=True)
                self.assertIs(assigned,child)
                self.assertEqual(controller.children,[child])
                self.assertTrue(controller.cancelled)
            clean.assert_called_with(child)

    def test_cancel_before_spawn_refuses_constructor_without_child(self):
        with mock.patch.object(self.owner.signal,'signal'),mock.patch.object(self.owner,'POPEN')as constructor:
            with self.owner.DeferredCancellation()as controller:
                controller.mark(signal.SIGTERM,None)
                with self.assertRaises(self.owner.ControllerCancelled):
                    self.owner.spawn(['not-executed'],start_new_session=True)
                constructor.assert_not_called()


if __name__=='__main__':unittest.main()
