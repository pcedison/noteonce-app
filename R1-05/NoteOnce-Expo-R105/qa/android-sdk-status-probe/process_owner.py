"""CPython/main-thread sole-reaper contract for exact owned child groups."""
import sys
if sys.flags.optimize:
    raise SystemExit('Refusing optimized Python before child ownership operations')

import os
import platform
import signal
import subprocess
import threading
import time

POPEN = subprocess.Popen
_controller = None


class SpawnUnconfirmed(BaseException):
    """Constructor failed after attempt; never infer that no child exists."""


class ControllerCancelled(Exception):
    pass


class DeferredCancellation:
    """INT/TERM never raise between Popen return and strong lease assignment."""
    def __init__(self):
        self.cancelled = False
        self.signal_number = None
        self.children = []
        self.old_handlers = {}
        self.unconfirmed_spawn = False

    def mark(self, number, frame):
        # Do not raise, reap, signal another process, or allocate a receipt here.
        self.cancelled = True
        self.signal_number = number

    def __enter__(self):
        global _controller
        check_environment(reset=False)
        require(_controller is None, 'ONE_STANDALONE_CONTROLLER')
        try:
            for number in (signal.SIGINT, signal.SIGTERM):
                self.old_handlers[number] = signal.getsignal(number)
                signal.signal(number, self.mark)
        except BaseException:
            for number, handler in self.old_handlers.items():
                signal.signal(number, handler)
            raise
        _controller = self
        return self

    def cleanup(self):
        values = [dict(pid=child.pid, **interrupted_cleanup(child)) for child in self.children]
        return dict(cancelled=self.cancelled, signal=self.signal_number,
                    children=values, spawnUnconfirmed=self.unconfirmed_spawn,
                    quiescent=not self.unconfirmed_spawn and all(v['quiescent'] for v in values))

    def __exit__(self, kind, value, traceback):
        global _controller
        try:
            self.cleanup()  # Exact strong children only, including assignment gap.
        finally:
            for number, handler in self.old_handlers.items():
                signal.signal(number, handler)
            _controller = None
        return False


def cancelled():
    return _controller is not None and _controller.cancelled


def cancellation_boundary():
    require(_controller is not None, 'STANDALONE_CONTROLLER_REQUIRED')
    if _controller.cancelled:
        raise ControllerCancelled('CONTROLLER_CANCELLED_AT_SAFE_BOUNDARY')


def controller_cleanup():
    if _controller is None:
        return dict(cancelled=False, signal=None, children=[], spawnUnconfirmed=False, quiescent=True)
    return _controller.cleanup()


def require(value, code):
    if not value:
        raise ValueError(code)


def check_environment(reset=False):
    require(platform.python_implementation() == 'CPython', 'CPYTHON_REQUIRED')
    require(threading.current_thread() is threading.main_thread(), 'MAIN_THREAD_REQUIRED')
    require(threading.active_count() == 1, 'SINGLE_PYTHON_THREAD_REQUIRED')
    require(not getattr(subprocess, '_active', []), 'NO_ABANDONED_REAPER')
    require(signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL, 'SIGCHLD_DEFAULT_REQUIRED')
    if reset:
        # Reinstall, even when getsignal already says DFL: clear inherited
        # SA_NOCLDWAIT. Reject IGN/custom handlers rather than silently replace.
        signal.signal(signal.SIGCHLD, signal.SIG_DFL)
        require(signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL, 'SIGCHLD_RESET_FAILED')


def spawn(argv, lease_role='interrupt', _cleanup_only=False, **kwargs):
    check_environment(reset=True)
    if _cleanup_only:require(_controller is not None,'STANDALONE_CONTROLLER_REQUIRED')
    else:cancellation_boundary()
    require(lease_role in ('interrupt','protocol-only'),'KNOWN_LEASE_ROLE')
    require(kwargs.get('start_new_session') is True, 'OWN_SESSION_REQUIRED')
    try:
        child = POPEN(argv, **kwargs)
    except BaseException:
        _controller.unconfirmed_spawn = True
        raise SpawnUnconfirmed('CHILD_CONSTRUCTOR_UNCONFIRMED') from None
    # Signal handlers only set a bool, so they cannot interrupt this assignment.
    child._noteonce_lease_role=lease_role
    _controller.children.append(child)
    child._noteonce_started_monotonic = time.monotonic()
    return child  # Caller retains this direct strong Popen, never an integer PID.


def spawn_cleanup(argv,**kwargs):
    """Only adapter-allowlisted opaque reads/cleanup, never instrumentation."""
    return spawn(argv,_cleanup_only=True,**kwargs)


def checked_output(argv, **kwargs):
    check_environment(reset=True)
    cancellation_boundary()
    # CPython holds/reaps only this helper Popen. No thread, custom SIGCHLD,
    # waitpid(-1), async reaper or abandoned Popen is permitted in this driver.
    return subprocess.check_output(argv, **kwargs)


def cleanup_output(argv, **kwargs):
    """Only for the adapter's explicit fixed cleanup/identity argv allowlist."""
    check_environment(reset=True)
    require(_controller is not None,'STANDALONE_CONTROLLER_REQUIRED')
    return subprocess.check_output(argv,**kwargs)


def contract_intact():
    try:
        check_environment(reset=False)
        return True
    except BaseException:
        return False


def interrupt_owned(child, popen_type=POPEN, group_of=None, send=None):
    check_environment(reset=False)
    require(type(child) is popen_type, 'DIRECT_STRONG_POPEN_REQUIRED')
    require(type(child.pid) is int and child.pid > 0, 'POSITIVE_CHILD_PID')
    group_of = os.getpgid if group_of is None else group_of
    send = os.killpg if send is None else send
    if child.returncode is not None or child.poll() is not None:
        return 'ALREADY_EXITED'
    require(getattr(child,'_noteonce_lease_role','interrupt')!='protocol-only',
            'PROTOCOL_LEASE_FORBIDS_HOST_SIGNAL')
    if getattr(child, '_noteonce_sigint_requested', False):
        return 'ALREADY_REQUESTED'
    require(child.pid != os.getpgrp() and group_of(child.pid) == child.pid, 'EXACT_OWN_GROUP_REQUIRED')
    check_environment(reset=False)
    if child.returncode is not None or child.poll() is not None:
        return 'ALREADY_EXITED'
    # Default SIGCHLD was armed before Popen. This one main thread is the only
    # reaper and no callback can run here. An unreaped child keeps its PID.
    child._noteonce_sigint_requested = True
    try:
        send(child.pid, signal.SIGINT)
    except ProcessLookupError:
        return 'ESRCH_NOT_LIVE_AUTHORITY'
    return 'SIGINT_SENT'


def interrupted_cleanup(child):
    """Conservative BaseException cleanup; never infer success from missing PID."""
    intact=contract_intact()
    result = dict(quiescent=False, exit=None, signal='NOT_AUTHORIZED', ownershipContractIntact=intact)
    if child is None:
        return dict(quiescent=intact, exit=None, signal='NO_CHILD',ownershipContractIntact=intact)
    if getattr(child,'_noteonce_lease_role','interrupt')=='protocol-only':
        result['signal']='PROTOCOL_ONLY_NO_HOST_SIGNAL'
    else:
        try:
            result['signal'] = interrupt_owned(child)
        except BaseException:
            result['signal'] = 'OWNERSHIP_UNPROVEN_NO_SIGNAL'
    try:
        result['exit'] = child.wait(timeout=3)
        result['quiescent'] = intact and result['exit'] is not None
    except BaseException:
        result['quiescent'] = False
    return result
