#!/usr/bin/env python3
"""Freeze/build a standalone test APK only. No ADB, VM, RN or SDK invocation."""
import sys
if sys.flags.optimize:
    raise SystemExit('Refusing optimized Python before package actions')

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import uuid
import zipfile

import driver
import prepare
import process_owner
import artifact_static

HERE = Path(__file__).resolve().parent
LAB = prepare.LAB
TOOLS = Path('/opt/homebrew/share/android-commandlinetools/build-tools/37.0.0')
ANDROID = Path('/opt/homebrew/share/android-commandlinetools/platforms/android-35/android.jar')
JDK = driver.JDK
KEY = LAB / 'noteonce-shortcut-android/R1-05/NoteOnce-Expo-R105/android/app/debug.keystore'
KEY_HASH = '221e0a3106aa4c3ccc154e0a418b55020b3f9ea6e84f92e8749cd9e2f39f5e58'
EVIDENCE = LAB / 'evidence/android-query-availability'


def require(value, code):
    if not value:
        raise ValueError(code)


def compile_jars():
    # These are already downloaded. No resolution, newest-version search or install.
    cache = Path.home()/'.gradle/caches/modules-2/files-2.1'
    values = [EVIDENCE / 'genai-common-beta4-classes.jar',
              EVIDENCE / 'genai-prompt-beta4-classes.jar',
              cache / 'com.google.guava/listenablefuture/1.0/c949a840a6acbc5268d088e47b04177bf90b3cad/listenablefuture-1.0.jar',
              cache / 'org.jetbrains.kotlin/kotlin-stdlib/2.3.21/a2ee2c4e220fee522f0451b723bab2a43f3481a7/kotlin-stdlib-2.3.21.jar']
    require(all(p.is_file() for p in values), 'EXISTING_CLASSPATH_MISSING')
    return values


def java256():
    return [str(JDK / 'bin/java'), '-Xms32m', '-Xmx256m',
            '-XX:MaxMetaspaceSize=128m', '-XX:-HeapDumpOnOutOfMemoryError',
            '-XX:+ExitOnOutOfMemoryError']


def commands(output):
    jars = compile_jars()
    sdk_classpath = [argument for jar in jars for argument in ('--classpath', str(jar))]
    unsigned = output / 'test-unsigned.apk'
    aligned = output / 'test-aligned.apk'
    signed = output / 'sdk-status-test-only.apk'
    return [
        dict(name='aapt2-link', argv=[str(TOOLS/'aapt2'), 'link', '--manifest', str(HERE/'AndroidManifest.xml'),
             '-I', str(ANDROID), '--min-sdk-version', '26', '--target-sdk-version', '36',
             '-o', str(output/'resources.apk')]),
        dict(name='javac-runner', argv=[str(JDK/'bin/javac'), '-J-Xms32m', '-J-Xmx256m',
             '-J-XX:MaxMetaspaceSize=128m', '-J-XX:-HeapDumpOnOutOfMemoryError',
             '-J-XX:+ExitOnOutOfMemoryError', '--release', '8', '-proc:none', '-classpath',
             os.pathsep.join(map(str, [ANDROID, *jars])), '-d', str(output/'classes'),
             str(HERE/'ProbeCore.java'), str(HERE/'SdkStatusInstrumentation.java')]),
        dict(name='program-archive', internal='archive-only-runner-classes'),
        dict(name='d8-runner-only', argv=[*java256(), '-cp', str(TOOLS/'lib/d8.jar'),
             'com.android.tools.r8.D8', '--min-api', '26', '--lib', str(ANDROID),
             *sdk_classpath, '--output', str(output/'dex'), str(output/'runner-classes.jar')]),
        dict(name='attach-dex', internal='copy-resources-and-add-only-classes.dex'),
        dict(name='zipalign', argv=[str(TOOLS/'zipalign'), '-p', '4', str(unsigned), str(aligned)]),
        # The Android template lab debug key uses the public template password.
        # No key bytes/password lookup from any user account or secret store.
        dict(name='sign-test-only', argv=[*java256(), '-jar', str(TOOLS/'lib/apksigner.jar'),
             'sign', '--ks', str(KEY), '--ks-key-alias', 'androiddebugkey',
             '--ks-pass', 'pass:android', '--key-pass', 'pass:android',
             '--out', str(signed), str(aligned)]),
        dict(name='verify-signature', argv=[*java256(), '-jar', str(TOOLS/'lib/apksigner.jar'),
             'verify', '--verbose', '--print-certs', str(signed)]),
        dict(name='verify-badging', argv=[str(TOOLS/'aapt2'), 'dump', 'badging', str(signed)]),
        dict(name='verify-manifest', argv=[str(TOOLS/'aapt2'), 'dump', 'xmltree',
             '--file', 'AndroidManifest.xml', str(signed)]),
        dict(name='verify-dex', argv=[str(TOOLS/'dexdump'), '-l', 'plain', str(output/'dex/classes.dex')]),
    ]


def frozen_inputs():
    inventory = prepare.check()
    require(prepare.digest(KEY) == KEY_HASH, 'EXISTING_DEBUG_KEY_CHANGED')
    jvm = json.loads((EVIDENCE/'java-20261221T045656Z-99e8ecf0/receipt.json').read_text())
    require(jvm['complete'] and [s['exit'] for s in jvm['steps']] == [0, 0], 'JVM_CONTROLS_REQUIRED')
    for name in ('ProbeCore.java', 'ProbeCoreTest.java'):
        require(inventory['qa_sha256'][name] == jvm['inputs']['qa_sha256'][name], 'COMPILED_CORE_CHANGED')
    files = [ANDROID, KEY, *compile_jars(), JDK/'bin/java', JDK/'bin/javac',
             TOOLS/'aapt2', TOOLS/'zipalign', TOOLS/'dexdump',
             TOOLS/'lib/d8.jar', TOOLS/'lib/apksigner.jar', TOOLS/'source.properties']
    return dict(inventory=inventory, file_sha256={str(p):prepare.digest(p) for p in files},
                buildTools='37.0.0', compilePlatform=35, targetSDK=36, minSDK=26,
                startFreeDiskGiB=2.50, stopFreeDiskGiB=2.25, stopPressureAtLeast=2,
                programInputs=['ProbeCore.java','SdkStatusInstrumentation.java'],
                libraryClasspathOnly=[str(p)for p in compile_jars()],
                targetAPKNeverRebuilt=True, noADB_VM_SDK=True)


def freeze():
    frozen = frozen_inputs()
    output = EVIDENCE / ('package-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
    output.mkdir(exist_ok=False)
    (output/'classes').mkdir();(output/'dex').mkdir()
    value = dict(stage='BUILD_ONLY_FROZEN_NOT_EXECUTED', output=str(output),
                 inputs=frozen, commands=commands(output))
    driver.save_new(output/'frozen.json', value)
    print(str(output/'frozen.json'))


def archive_classes(output):
    items = sorted((output/'classes').rglob('*.class'))
    require(items and all(p.relative_to(output/'classes').as_posix().startswith(
        'invalid/noteonce/lab/r110/availabilitytest/') for p in items), 'PROGRAM_CLASS_SCOPE')
    require(not any('ProbeCoreTest' in p.name for p in items), 'NO_JVM_TEST_IN_APK')
    with zipfile.ZipFile(output/'runner-classes.jar','x',zipfile.ZIP_DEFLATED)as archive:
        for path in items:archive.write(path,path.relative_to(output/'classes').as_posix())


def attach_dex(output):
    dex = output/'dex/classes.dex'
    require(dex.is_file() and sorted(p.name for p in (output/'dex').iterdir()) == ['classes.dex'], 'ONE_RUNNER_DEX')
    with zipfile.ZipFile(output/'resources.apk')as source:
        require('classes.dex' not in source.namelist(), 'RESOURCES_ALREADY_HAVE_DEX')
        with zipfile.ZipFile(output/'test-unsigned.apk','x')as target:
            for item in source.infolist():target.writestr(item,source.read(item.filename))
            target.write(dex,'classes.dex')


def verify_artifact(output, frozen):
    badging=(output/'verify-badging.log').read_text()
    tree=(output/'verify-manifest.log').read_text()
    signing=(output/'verify-signature.log').read_text()
    dex=(output/'verify-dex.log').read_text()
    apk=output/'sdk-status-test-only.apk'
    with zipfile.ZipFile(apk)as archive:
        signed_dex=archive.read('classes.dex')
    proof=artifact_static.verify_payload(signed_dex,(output/'dex/classes.dex').read_bytes(),
        tree,badging,signing,dex)
    descriptors=[entry['descriptor']for entry in proof['classDefinitions']]
    apk=output/'sdk-status-test-only.apk'
    require(apk.stat().st_size<1024*1024,'SMALL_TEST_APK')
    with zipfile.ZipFile(apk)as archive:
        require(archive.testzip()is None and [n for n in archive.namelist()if n.endswith('.dex')]==['classes.dex'],'ZIP_DEX_INTEGRITY')
        entries={n:hashlib.sha256(archive.read(n)).hexdigest()for n in archive.namelist()}
    qa=frozen['inputs']['inventory']['qa_sha256']
    artifact=dict(testHash=prepare.digest(apk),qaHash=hashlib.sha256(json.dumps(qa,sort_keys=True).encode()).hexdigest(),
        targetHash=driver.TARGET_HASH,package=driver.TEST,targetPackage=driver.TARGET,runner=driver.RUNNER,
        certificate=driver.CERT,debuggable=True,testOnly=True,minSdk=26,targetSdk=36,
        permissions=[],components=[],dexOnlyRunner=True,apkBytesVerified=True,
        artifact=str(apk),bytes=apk.stat().st_size,entries=entries,actualDEXClasses=descriptors,
        APKOnlyNotInstalled=True,SDK_runtime='NOT_RUN',staticProof=proof)
    return artifact


def execute(frozen_path):
    require(frozen_path.name=='frozen.json'and not frozen_path.is_symlink(),'FROZEN_PATH')
    output=frozen_path.parent.resolve(strict=True)
    require(output.parent==EVIDENCE and output.name.startswith('package-'),'OWN_EXCLUSIVE_OUTPUT')
    frozen=json.loads(frozen_path.read_text())
    require(frozen['output']==str(output)and frozen['commands']==commands(output),'COMMANDS_EXACT')
    require(frozen['inputs']==frozen_inputs(),'INPUTS_EXACT')
    resources=driver.resource_snapshot()
    require(driver.resource_ok(resources)and resources['freeDiskGiB']>=2.50,'PACKAGE_START_GUARD')
    driver.save_new(output/'execution-requested.json',dict(utc=datetime.now(timezone.utc).isoformat()))
    receipt=dict(stage='TEST_APK_BUILD_ONLY',complete=False,steps=[],resources=resources,SDK_ADB_VM=False)
    active_child=None;artifact=None
    try:
        for step in frozen['commands']:
            require(driver.resource_ok(driver.resource_snapshot()),'STEP_RESOURCE_GUARD')
            if 'internal'in step:
                if step['internal']=='archive-only-runner-classes':archive_classes(output)
                elif step['internal']=='copy-resources-and-add-only-classes.dex':attach_dex(output)
                else:raise ValueError('UNKNOWN_INTERNAL_STEP')
                receipt['steps'].append(dict(name=step['name'],internal=True,exit=0));continue
            with(output/(step['name']+'.log')).open('xb')as log:
                active_child=process_owner.spawn(step['argv'],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                observed=driver.monitor_java_child(active_child)
            receipt['steps'].append(dict(name=step['name'],**observed))
            require(observed['exit']==0 and observed['stopReason']is None,'CHILD_EXIT_OR_RESOURCE_STOP')
        artifact=verify_artifact(output,frozen)
        require(frozen['inputs']==frozen_inputs(),'POST_INPUTS_EXACT')
        receipt['artifactSHA256']=artifact['testHash'];receipt['complete']=True
    except BaseException as error:
        receipt['failure']='BUILD_OR_INDEPENDENT_ARTIFACT_CHECK_FAILED'
        receipt['spawnUnconfirmed']=isinstance(error,process_owner.SpawnUnconfirmed)
        receipt['interruptedCleanup']=process_owner.interrupted_cleanup(active_child)
    try:
        receipt['targetAPKStillExact']=prepare.check()['target_APK_SHA256']==driver.TARGET_HASH
    except BaseException:
        receipt['targetAPKStillExact']=False;receipt['complete']=False
    receipt['ownershipContractIntact']=process_owner.contract_intact()
    receipt['controllerCleanup']=process_owner.controller_cleanup()
    receipt['ownChildrenQuiescent']=(receipt['ownershipContractIntact']
        and receipt['controllerCleanup']['quiescent']
        and not receipt.get('spawnUnconfirmed',False)
        and (active_child is None or active_child.returncode is not None))
    if not receipt['ownChildrenQuiescent']:
        receipt['unquiescedChildPID']=active_child.pid if active_child is not None else None
        receipt['complete']=False
    if receipt['controllerCleanup']['cancelled']:
        receipt['complete']=False;receipt['failure']='CONTROLLER_CANCELLED'
    if receipt['complete']:
        driver.save_new(output/'artifact.json',artifact)
    driver.save_new(output/'receipt.json',receipt)
    print(json.dumps({'receipt':str(output/'receipt.json'),'complete':receipt['complete']}))
    return 0 if receipt['complete']else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('freeze','execute'))
    parser.add_argument('frozen',nargs='?',type=Path)
    parser.add_argument('--execute-build-only',action='store_true')
    args=parser.parse_args()
    if args.mode=='freeze':
        require(args.frozen is None and not args.execute_build_only,'FREEZE_ARGUMENTS')
        with process_owner.DeferredCancellation():freeze()
    else:
        require(args.frozen is not None and args.execute_build_only,'EXPLICIT_BUILD_HANDOFF_REQUIRED')
        with process_owner.DeferredCancellation():
            result=execute(args.frozen)
        raise SystemExit(result)
