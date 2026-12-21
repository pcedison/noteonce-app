#!/usr/bin/env python3
"""Fixed SDK-only lab adapter. Freeze is metadata-only; execute needs handoff."""
import sys
if sys.flags.optimize:
    raise SystemExit('Runtime adapter refuses optimized Python')
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import select
import selectors
import shlex
import socket
import subprocess
import time
import uuid

import driver
import prepare
import process_owner
import runtime_binding as binding

TARGET=driver.TARGET;TEST=driver.TEST;AVD=binding.AVD;SERIAL=binding.SERIAL
WRAPPER=binding.LAB/'android-durability-lab/with-env.sh'
ADB=Path('/opt/homebrew/bin/adb').resolve()
EMULATOR=Path('/opt/homebrew/share/android-commandlinetools/emulator/emulator')
ROOT=binding.LAB/'evidence/android-query-availability'
INSTRUMENT=('shell','am','instrument','-w','-r',TEST+'/.SdkStatusInstrumentation')


def require(value,code):
    driver.require(value,code)


def verify_unique_uid(output):
    # -U requests an explicit UID. Reject aliases, extra rows and shared UIDs.
    require(output.strip() == 'package:' + TARGET + ' uid:10207', 'UNIQUE_TARGET_UID')


def fixed_package_app_id(package):
    """Only the one fixed target Package block; never an arbitrary first match."""
    headers=list(re.finditer(r'(?m)^  Package \[([^\]\r\n]+)\] \([0-9a-f]+\):$',package))
    require(len(headers)==1 and headers[0][1]==TARGET,'FIXED_PACKAGE_DUMP_SCOPE')
    body=package[headers[0].end():]
    end=re.search(r'(?m)^\S',body)
    if end:body=body[:end.start()]
    values=re.findall(r'(?m)^    (appId|userId)=([0-9]+)[ \t]*$',body)
    require(len(values)==1,'PACKAGE_APP_ID_FORMAT')
    label,value=values[0];require(value=='10207','FIXED_TARGET_UID')
    return dict(label=label,appId=int(value))


def fixed_adb_allowed(args,cleanup=False,apk_path=None,installed_paths=()):
    args=tuple(args)
    metadata={('emu','avd','name'),('get-state',),('devices',),('reverse','--list'),
        ('shell','getprop','sys.boot_completed'),('shell','getprop','persist.sys.timezone'),
        ('shell','date','+%s'),('shell','run-as',TARGET,'id'),
        ('shell','cmd','package','list','packages','-U','--uid','10207')}
    metadata|={('shell','settings','get','global',name)for name in
               ('auto_time','auto_time_zone','wifi_on','airplane_mode_on')}
    metadata|={('shell','dumpsys','package',pkg)for pkg in(TARGET,TEST)}
    metadata|={('shell','pm','path',pkg)for pkg in(TARGET,TEST)}
    metadata.add(('shell','pidof',TARGET))
    tail={('shell','am','force-stop',TARGET),('uninstall',TEST),('shell','sync'),
          ('shell','svc','power'),('shell','svc','power','shutdown')}
    streams={('exec-out',shlex.join(['cat',p]))for p in installed_paths}
    streams|={('exec-out',shlex.join(['run-as',TARGET,'tar','-cf','-',p]))for p in
              ('.','app_webview/Default/Local Storage/leveldb','app_webview/Default/IndexedDB')}
    if cleanup:return args in metadata|tail|streams
    return args in metadata|tail|streams|{INSTRUMENT,('install','-t',str(apk_path))}


def runtime_resources(own_groups=(),cleanup=False):
    value=driver.resource_snapshot(cleanup=cleanup)
    own=set(own_groups)
    value['foreignClosedSet']=[p for p in value['foreignClosedSet']
        if p['pgid']not in own]  # Only the exact owned session group.
    return value


class AdbOps:
    def __init__(self,value,output,server,emulator,listen_socket):
        self.value=value;self.output=output;self.server=server;self.emulator=emulator
        self.listen_socket=listen_socket;self.accepted=binding.artifact()
        self.apk=Path(self.accepted['signedAPK']['path']);self.paths=set();self.command_log=[]
        self.cleaning=False;self.resource_stopped=False

    def begin_cleanup(self):self.cleaning=True

    def guard_resources(self):
        if self.cleaning:return
        value=runtime_resources((self.emulator.pid,self.server.pid))
        if not driver.resource_ok(value):
            self.resource_stopped=True
            raise ValueError('RUNTIME_RESOURCE_STOP')

    def owned_long_command(self,argv,timeout,label,cleanup=False,both_streams=False):
        """Main-thread bounded read; no unvalidated child output is persisted."""
        if not cleanup:self.guard_resources()
        create=process_owner.spawn_cleanup if cleanup else process_owner.spawn
        child=create(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        output=[];stderr_output=[];reason=None;began=last=time.monotonic();code=None
        counts={'stdout':0,'stderr':0};digests={name:hashlib.sha256()for name in counts}
        try:
            with selectors.DefaultSelector()as mux:
                mux.register(child.stdout,selectors.EVENT_READ,'stdout')
                mux.register(child.stderr,selectors.EVENT_READ,'stderr')
                while child.poll()is None or mux.get_map():
                    now=time.monotonic()
                    if not cleanup and process_owner.cancelled()and child.poll()is None:
                        reason='CONTROLLER_CANCELLED';process_owner.interrupt_owned(child);break
                    if now-began>timeout:
                        reason='ADB_DEADLINE';process_owner.interrupt_owned(child);break
                    if not cleanup and now-last>=2 and not process_owner.cancelled():
                        try:self.guard_resources()
                        except Exception:
                            reason='RESOURCE_STOP';process_owner.interrupt_owned(child);break
                        last=now
                    for key,_ in mux.select(.2):
                        chunk=os.read(key.fileobj.fileno(),8192)
                        if not chunk:mux.unregister(key.fileobj);continue
                        counts[key.data]+=len(chunk);digests[key.data].update(chunk)
                        if counts['stdout']+counts['stderr']>32768:
                            reason='BOUNDED_OUTPUT_LIMIT';process_owner.interrupt_owned(child);break
                        if key.data=='stdout':output.append(chunk)
                        elif both_streams:stderr_output.append(chunk)
                    if reason:break
            try:code=child.wait(timeout=3)
            except subprocess.TimeoutExpired:code=None
        finally:
            for pipe in(child.stdout,child.stderr):pipe.close()
            self.command_log.append(dict(operation=label,exit=code,stopReason=reason,
                elapsed=time.monotonic()-began,clientQuiescent=code is not None,
                capturedOutput={name:dict(bytes=counts[name],sha256=digests[name].hexdigest())for name in counts},
                unvalidatedOutputSaved=False))
        require(reason is None and code is not None,'OWN_ADB_CLIENT_STOPPED')
        return b''.join(output)+(b''.join(stderr_output)if both_streams else b''),code

    def live(self):
        require(self.server.returncode is None and self.server.poll()is None,'OWN_FOREGROUND_SERVER_EXITED')

    def adb(self,args,cleanup=False,timeout=10,check=True,both_streams=False):
        require(not both_streams or cleanup and tuple(args)==('shell','svc','power'),'SHUTDOWN_HELP_ONLY')
        require(fixed_adb_allowed(args,cleanup,self.apk,self.paths),'FIXED_ADB_ALLOWLIST')
        self.live()
        argv=[str(WRAPPER),str(ADB),'-H','127.0.0.1','-P','5042','-s',SERIAL,*args]
        began=time.monotonic();code=None;data=b''
        try:
            if both_streams:
                data,code=self.owned_long_command(argv,timeout,'shutdown-help',cleanup=True,both_streams=True)
            elif not cleanup:
                label='instrument'if tuple(args)==INSTRUMENT else'install'if tuple(args[:1])==('install',)else'metadata'
                data,code=self.owned_long_command(argv,timeout,label)
            else:
                data=process_owner.cleanup_output(argv,stderr=subprocess.PIPE,timeout=timeout)
                code=0
        except subprocess.CalledProcessError as failure:
            code=failure.returncode;data=failure.output
        finally:
            self.command_log.append(dict(args=list(args),cleanup=cleanup,elapsed=time.monotonic()-began,exit=code))
        self.live()  # Never accept a CLI result after the owned server lease dies.
        if check:require(code==0,'ADB_COMMAND_FAILED')
        return data.decode('utf8',errors='strict'),code

    def vm(self,cleanup=False):
        data,_=self.adb(('emu','avd','name'),cleanup=cleanup)
        require(data.splitlines()[0].strip()==AVD,'EXACT_AVD')
        return AVD

    def stream(self,args,destination=None,cleanup=False):
        require(fixed_adb_allowed(args,cleanup,self.apk,self.paths),'FIXED_STREAM_ALLOWLIST')
        self.live()
        if not cleanup:process_owner.cancellation_boundary()
        # No note decoding: copy/hash only this fixed target's opaque bytes.
        create=process_owner.spawn_cleanup if cleanup else process_owner.spawn
        child=create([str(WRAPPER),str(ADB),'-H','127.0.0.1','-P','5042','-s',SERIAL,*args],
            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
        digest=hashlib.sha256();count=0;began=last=time.monotonic()
        handle=destination.open('xb')if destination is not None else None
        try:
            while True:
                require(time.monotonic()-began<=20,'OPAQUE_STREAM_DEADLINE')
                if not cleanup:process_owner.cancellation_boundary()
                if time.monotonic()-last>=2 and not process_owner.cancelled():
                    self.guard_resources();last=time.monotonic()
                ready,_,_=select.select([child.stdout],[],[],.25)
                if not ready:continue
                chunk=os.read(child.stdout.fileno(),1024*1024)
                if not chunk:break
                digest.update(chunk);count+=len(chunk)
                if handle:handle.write(chunk)
            require(child.wait(timeout=3)==0,'OPAQUE_STREAM_EXIT')
        finally:
            if handle:handle.close()
        self.live()
        return dict(bytes=count,sha256=digest.hexdigest())

    def installed(self,pkg,cleanup=False):
        require(pkg in(TARGET,TEST),'FIXED_PACKAGE')
        text,code=self.adb(('shell','pm','path',pkg),cleanup=cleanup,check=False)
        if code!=0 or not text.strip():return None
        rows=text.splitlines();require(len(rows)==1,'ONE_BASE_APK')
        require(re.fullmatch(r'package:/data/app/[A-Za-z0-9_./~=+\-]+/base\.apk',rows[0]),'OWN_BASE_APK_PATH')
        path=rows[0][8:];self.paths.add(path)
        return self.stream(('exec-out',shlex.join(['cat',path])),cleanup=cleanup)['sha256']

    def inspect(self):
        if self.cleaning or process_owner.cancelled():binding.validate_cleanup_files(self.value)
        else:binding.validate(self.value)
        self.vm(cleanup=True)
        transports,_=self.adb(('devices',),cleanup=True)
        rows=[line.strip().split()for line in transports.splitlines()[1:]if line.strip()]
        require(rows==[[SERIAL,'device']],'ONLY_OWN_TRANSPORT')
        require(self.installed(TARGET,cleanup=True)==binding.TARGET_SHA,'INSTALLED_TARGET_BYTES')
        package,_=self.adb(('shell','dumpsys','package',TARGET),cleanup=True)
        identity=fixed_package_app_id(package)
        self.command_log.append(dict(operation='fixed-package-identity',package=TARGET,**identity))
        same,_=self.adb(('shell','cmd','package','list','packages','-U','--uid','10207'),cleanup=True)
        verify_unique_uid(same)
        user,_=self.adb(('shell','run-as',TARGET,'id'),cleanup=True)
        require(re.search(r'\buid=10207\b',user),'RUN_AS_TARGET_UID')
        state=re.search(r'User 0:[^\n]*stopped=(true|false)',package);require(state,'STOPPED_STATE')
        pid,_=self.adb(('shell','pidof',TARGET),cleanup=True,check=False)
        settings={}
        for key,name in [('autoTime','auto_time'),('autoZone','auto_time_zone'),('wifi','wifi_on'),('airplane','airplane_mode_on')]:
            text,_=self.adb(('shell','settings','get','global',name),cleanup=True)
            require(text.strip()in('0','1'),'BINARY_SETTINGS');settings[key]=int(text.strip())
        settings['zone']=self.adb(('shell','getprop','persist.sys.timezone'),cleanup=True)[0].strip()
        reverse=self.adb(('reverse','--list'),cleanup=True)[0].strip();settings['reverse']=reverse.splitlines()
        require(settings['wifi']==0 and settings['airplane']==1 and not reverse,'OFFLINE_NO_REVERSE')
        resources=runtime_resources((self.emulator.pid,self.server.pid),cleanup=self.cleaning or process_owner.cancelled())
        epoch=int(self.adb(('shell','date','+%s'),cleanup=True)[0].strip())
        return dict(sourceBase=prepare.BASE,productUnchanged=True,sourceSdkExact=True,targetSdkExact=True,
            targetHash=binding.TARGET_SHA,targetPackage=TARGET,certificate=driver.CERT,targetDebuggable='DEBUGGABLE'in package,
            avd=AVD,serial=SERIAL,adbPort=5042,noOtherVM=not resources['foreignClosedSet']and resources['bootedIOSCount']==0,
            pressure=resources['pressure'],freeDiskGiB=resources['freeDiskGiB'],targetPID=pid.strip(),
            targetStopped=state[1]=='true',testAbsent=self.installed(TEST,cleanup=True)is None,
            qaHash=self.accepted['buildQAHash'],buildQAHash=self.accepted['buildQAHash'],
            runtimeSourceHash=self.value['runtimeSourceHash'],guestEpochSeconds=epoch,
            permissions=sorted(line.strip()for line in package.splitlines()if'granted='in line),settings=settings)

    def checkpoint(self,label):
        require(label in('before','after'),'CHECKPOINT_LABEL')
        data=self.inspect();require(data['targetStopped']and data['targetPID']=='','QUIESCENT_CHECKPOINT')
        folder=self.output/('checkpoint-'+label);folder.mkdir(exist_ok=False)
        records=[]
        for name,path in [('app-data','.'),('LS','app_webview/Default/Local Storage/leveldb'),('IDB','app_webview/Default/IndexedDB')]:
            file=folder/(name+'.tar')
            record=self.stream(('exec-out',shlex.join(['run-as',TARGET,'tar','-cf','-',path])),file,cleanup=True)
            records.append(dict(file=file.name,**record))
        driver.save_new(folder/'receipt.json',dict(opaqueOnly=True,noNotesDecoded=True,state=data,files=records))

    def install_test(self,artifact):
        require(artifact['testHash']==binding.TEST_SHA,'ACCEPTED_TEST_ONLY')
        self.vm();require(self.installed(TEST)is None,'TEST_PACKAGE_OCCUPIED')
        self.adb(('install','-t',str(self.apk)),timeout=30)

    def test_identity(self):return self.installed(TEST,cleanup=True)

    def instrument_once(self):
        self.vm();require(self.installed(TEST)==binding.TEST_SHA,'INSTALLED_TEST_BYTES')
        return self.adb(INSTRUMENT,timeout=30,check=False)

    def restore_stopped(self):
        self.vm(cleanup=True);require(self.installed(TARGET,cleanup=True)==binding.TARGET_SHA,'RESTORE_TARGET_BYTES')
        self.adb(('shell','am','force-stop',TARGET),cleanup=True)

    def uninstall_test(self):
        self.vm(cleanup=True);require(self.installed(TEST,cleanup=True)==binding.TEST_SHA,'UNINSTALL_ONLY_OWN_TEST')
        self.adb(('uninstall',TEST),cleanup=True)

    def shutdown_identity(self):return self.vm(cleanup=True)

    def standard_shutdown(self):
        self.vm(cleanup=True)
        help_text,help_code=self.adb(('shell','svc','power'),cleanup=True,check=False,both_streams=True)
        require(help_code==0 and 'Perform a runtime shutdown and power off the device.'in help_text,'STANDARD_GUEST_POWER')
        _,sync=self.adb(('shell','sync'),cleanup=True)
        _,power=self.adb(('shell','svc','power','shutdown'),cleanup=True,check=False)
        offline=False
        for _ in range(30):
            text,code=self.adb(('get-state',),cleanup=True,check=False)
            if code!=0 or text.strip()!='device':offline=True;break
            time.sleep(.2)
        require(offline,'GUEST_OFFLINE_REQUIRED')
        code=self.emulator.wait(timeout=30)
        # Exact owned server only; parent listen FD remains reserved until exit.
        server_exit=self.stop_server()
        return dict(adbOffline=offline,emulatorExit=code,ownAdbStopped=server_exit==0,
                    guestSyncExit=sync,ownForwardsRemoved=True,guestShutdownExit=power)

    def stop_server(self):
        require(self.emulator.poll()is not None,'GUEST_EXIT_BEFORE_SERVER_STOP')
        return stop_foreground_server(self.server,self.listen_socket)


def stop_foreground_server(server,listener):
    """Only the owned reserved listener; host protocol, never an auto-start CLI."""
    require(listener.getsockname()==('127.0.0.1',5042),'OWN_RESERVED_SOCKET')
    try:
        if server.poll()is None:
            try:
                with socket.create_connection(('127.0.0.1',5042),timeout=.5)as channel:
                    request=b'host:kill';channel.sendall(('%04x'%len(request)).encode()+request)
                    channel.recv(4)  # No response or error text is recorded.
            except OSError:pass
        return server.wait(timeout=5)
    finally:listener.close()


def wait_foreground_server(server,deadline=5):
    """Normal ADB host-version handshake, no auto-starting CLI, no device action."""
    end=time.monotonic()+deadline
    while time.monotonic()<end:
        process_owner.cancellation_boundary()
        require(server.poll()is None,'FOREGROUND_ADB_START_FAILED')
        try:
            with socket.create_connection(('127.0.0.1',5042),timeout=.25)as channel:
                request=b'host:version';channel.sendall(('%04x'%len(request)).encode()+request)
                def receive(size):
                    result=b''
                    while len(result)<size:
                        piece=channel.recv(size-len(result));require(piece,'HOST_EOF')
                        result+=piece
                    return result
                require(receive(4)==b'OKAY','OWN_ADB_HANDSHAKE')
                size=int(receive(4),16);require(size==4,'HOST_VERSION_LENGTH')
                require(re.fullmatch(b'[0-9a-fA-F]{4}',receive(size)),'HOST_VERSION_RESPONSE');return
        except(OSError,ValueError):time.sleep(.1)
    raise ValueError('FOREGROUND_ADB_READY_DEADLINE')


def artifact_envelope(accepted):
    return dict(testHash=binding.TEST_SHA,qaHash=accepted['buildQAHash'],targetHash=binding.TARGET_SHA,
        package=TEST,targetPackage=TARGET,runner=driver.RUNNER,certificate=driver.CERT,debuggable=True,
        testOnly=True,minSdk=26,targetSdk=36,permissions=[],components=[],dexOnlyRunner=True,apkBytesVerified=True)


def freeze():
    with process_owner.DeferredCancellation():value=binding.snapshot()
    directory=ROOT/('runtime-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    directory.mkdir(exist_ok=False);driver.save_new(directory/'binding.json',value)
    print(str(directory/'binding.json'))


def execute(file,approved_sha):
    require(file.name=='binding.json'and file.parent.parent==ROOT and not file.is_symlink()
            and not file.parent.is_symlink()and file.parent.resolve()==file.parent
            and file.parent.name.startswith('runtime-'),'OWN_RUNTIME_BINDING')
    require(prepare.digest(file)==approved_sha,'ROOT_APPROVED_BINDING_SHA')
    value=json.loads(file.read_text());output=file.parent
    require(not(binding.CLAIMS/(binding.ONE_SHOT_KEY+'.json')).exists(),'SDK_ALREADY_CLAIMED')
    driver.save_new(output/'runtime-execution-requested.json',dict(approvedBindingSHA256=approved_sha,
        utc=datetime.now(timezone.utc).isoformat()))
    server=emulator=listener=ops=None;receipt=dict(complete=False,SDKCallsAttempted=False);phase='binding'
    with process_owner.DeferredCancellation()as controller:
        try:
            binding.validate(value)
            phase='resource-preflight'
            resource=driver.resource_snapshot();require(driver.resource_ok(resource)and resource['freeDiskGiB']>=2.50,'RUNTIME_START')
            for port in(5584,5585):
                with socket.socket()as test:test.bind(('127.0.0.1',port))
            listener=socket.socket();listener.bind(('127.0.0.1',5042));listener.listen(8)
            require(listener.fileno()>2,'OWN_LISTEN_FD')
            phase='server-start'
            with(output/'adb-server.log').open('xb')as log:
                server=process_owner.spawn([str(WRAPPER),str(ADB),'server','nodaemon','-L','acceptfd:'+str(listener.fileno()),
                    '--one-device',SERIAL],stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                    pass_fds=(listener.fileno(),),lease_role='protocol-only')
            phase='server-ready'
            wait_foreground_server(server)
            phase='guest-boot'
            with(output/'emulator.log').open('xb')as log:
                emulator=process_owner.spawn([str(WRAPPER),str(EMULATOR),'-avd',AVD,'-port','5584','-no-window',
                    '-no-snapshot','-no-audio','-no-boot-anim','-no-cache','-no-metrics','-gpu','swiftshader',
                    '-memory','2048','-cores','2','-crash-report-mode','disabled'],
                    stdout=log,stderr=subprocess.STDOUT,start_new_session=True,lease_role='protocol-only')
            ops=AdbOps(value,output,server,emulator,listener)
            booted=False
            for _ in range(120):
                process_owner.cancellation_boundary()
                sample=runtime_resources((server.pid,emulator.pid))
                if not driver.resource_ok(sample):
                    receipt['bootResourceStop']=sample
                    raise driver.GuardError('BOOT_RESOURCE')
                try:
                    text,code=ops.adb(('shell','getprop','sys.boot_completed'),timeout=2,check=False)
                    if code==0 and text.strip()=='1':booted=True;break
                except Exception:pass
                time.sleep(.5)
            require(booted,'EXISTING_GUEST_BOOT')
            phase='initial-identity'
            receipt=driver.run_policy(ops,output/'sdk-case',binding.CLAIMS,artifact_envelope(ops.accepted))
            receipt['complete']=receipt['cleanupComplete']and receipt['classification']not in('BLOCKED','INCOMPLETE')
        except BaseException as error:
            receipt['failure']='RUNTIME_BLOCKED_OR_CANCELLED'
            receipt['failureDetail']=driver.closed_failure(error,phase)
            if ops is not None and emulator is not None and emulator.poll()is None:
                try:receipt['emergencyStandardShutdown']=ops.standard_shutdown()
                except BaseException as error:
                    receipt['emergencyStandardShutdown']='UNPROVEN_NO_HOST_VM_SIGNAL'
                    receipt['emergencyShutdownFailure']=driver.closed_failure(error,'normal-shutdown')
        finally:
            # A readiness failure may precede both emulator and AdbOps creation.
            # A live guest is never bypassed by stopping its server first.
            if server is not None and(emulator is None or emulator.poll()is not None):
                if server.poll()is None:
                    try:receipt['ownServerStopAfterGuestExit']=stop_foreground_server(server,listener)
                    except BaseException:receipt['ownServerStopAfterGuestExit']='UNPROVEN'
                else:receipt['ownServerExitObserved']=server.returncode
            if listener is not None:
                listener.close();receipt['parentListenerClosed']=listener.fileno()==-1
            if ops is not None:driver.save_new(output/'commands.json',ops.command_log)
            receipt['buildQAHash']=value['buildQAHash'];receipt['runtimeSourceHash']=value['runtimeSourceHash']
            receipt['acceptedTestAPK_SHA256']=binding.TEST_SHA;receipt['oneShotKey']=binding.ONE_SHOT_KEY
            receipt['controllerCleanup']=process_owner.controller_cleanup()
            receipt['ownChildrenQuiescent']=receipt['controllerCleanup']['quiescent']
            if not receipt['ownChildrenQuiescent']:receipt['complete']=False
    # __exit__ has finished its final cleanup and restored the old handlers.
    # Use the retained controller, not an earlier interruptible bool snapshot.
    receipt['controllerCleanup']['cancelled']=controller.cancelled
    receipt['controllerCleanup']['signal']=controller.signal_number
    receipt['cancellationFinalizedAfterHandlerRestore']=True
    if controller.cancelled:
        receipt['complete']=False;receipt['stopped']='CONTROLLER_CANCELLED'
    driver.save_new(output/'runtime-receipt.json',receipt)
    print(json.dumps({'receipt':str(output/'runtime-receipt.json'),'complete':receipt['complete']}))
    return 0 if receipt['complete']else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('mode',choices=('freeze','execute'))
    parser.add_argument('binding',nargs='?',type=Path);parser.add_argument('--approved-binding-sha')
    parser.add_argument('--execute-sdk-runtime',action='store_true');args=parser.parse_args()
    if args.mode=='freeze':
        require(args.binding is None and not args.execute_sdk_runtime,'FREEZE_ONLY');freeze()
    else:
        require(args.binding is not None and args.execute_sdk_runtime and args.approved_binding_sha,'EXPLICIT_RUNTIME_HANDOFF')
        raise SystemExit(execute(args.binding,args.approved_binding_sha))
