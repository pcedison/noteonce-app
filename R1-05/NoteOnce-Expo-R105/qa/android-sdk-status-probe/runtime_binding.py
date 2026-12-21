"""Immutable build A and independently frozen runtime controller B. No ADB."""
import sys
if sys.flags.optimize:
    raise SystemExit('Runtime binding requires non-optimized Python')
from pathlib import Path
import hashlib
import json
import prepare

LAB=prepare.LAB
HERE=Path(__file__).resolve().parent
BUILD=LAB/'evidence/android-query-availability/package-20261221T051903Z-87bfaf32'
ACCEPTED=BUILD/'artifact-independent-accepted.json'
ACCEPTED_SHA='7b0f5f1862ec889a57aba81561ac6cbdebb4781fcab3b5a599f0048331b48ad6'
TEST_SHA='a74a3df340cd6e5c190aab853a6e272de072e7d6f03dad17eb7733c966e23e6f'
TARGET_SHA='3afb7cdec20a99fa39a9da86b0da1751a9fb879e3fcba6d2b7764c17de989251'
AVD='NoteOnce-durability-1d15';SERIAL='emulator-5584';PORT=5042
CLAIMS=LAB/'evidence/android-query-availability/requests'
ONE_SHOT_KEY=hashlib.sha256((TARGET_SHA+TEST_SHA+AVD+SERIAL).encode()).hexdigest()
CONTROLLER_FILES=('runtime_adapter.py','runtime_binding.py','driver.py','protocol.py',
                  'process_owner.py','prepare.py','artifact_static.py')


def require(value,code):
    if not value:raise ValueError(code)


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()


def artifact():
    require(prepare.digest(ACCEPTED)==ACCEPTED_SHA,'ACCEPTED_RECEIPT_IDENTITY')
    result=json.loads(ACCEPTED.read_text())
    require(result['artifact_verified']is True and result['runtime']is False,'STATIC_ONLY_ACCEPTANCE')
    require(result['signedAPK']['sha256']==TEST_SHA and result['targetAPK']['sha256']==TARGET_SHA,'APK_IDENTITY')
    require(prepare.digest(Path(result['signedAPK']['path']))==TEST_SHA,'SIGNED_TEST_BYTES')
    require(prepare.digest(BUILD/'receipt.json')==result['parentFailedBuildReceipt']['sha256'], 'FAILED_PARENT_PRESERVED')
    for name,expected in result['compiledInputHashes'].items():
        require(prepare.digest(HERE/name)==expected,'COMPILED_INPUT_UNCHANGED')
    for path,expected in result['frozenBinarySDKToolKeyHashes'].items():
        if any(value in path for value in ('genai-common','genai-prompt','listenablefuture','kotlin-stdlib')):
            require(prepare.digest(Path(path))==expected,'PINNED_SDK_JAR_UNCHANGED')
    return result


def snapshot():
    accepted=artifact()
    inventory=prepare.check()
    files={name:prepare.digest(HERE/name)for name in CONTROLLER_FILES}
    tools=[Path('/opt/homebrew/bin/adb').resolve(),
        Path('/opt/homebrew/share/android-commandlinetools/emulator/emulator'),
        Path('/opt/homebrew/share/android-commandlinetools/emulator/qemu/darwin-aarch64/qemu-system-aarch64'),
        LAB/'android-durability-lab/with-env.sh']
    require(all(p.is_file()for p in tools),'EXISTING_RUNTIME_TOOLS')
    adb_bytes=tools[0].read_bytes()
    require(b'--one-device'in adb_bytes and b'acceptfd'in adb_bytes,'PINNED_FOREGROUND_SERVER_CAPABILITY_METADATA')
    return dict(schema=1,buildQAHash=accepted['buildQAHash'],runtimeSourceHash=canonical_hash(files),
        runtimeSourceFiles=files,compiledInputHashes=accepted['compiledInputHashes'],
        acceptedReceiptSHA256=ACCEPTED_SHA,testAPK_SHA256=TEST_SHA,targetAPK_SHA256=TARGET_SHA,
        SDKJarHashes={p:h for p,h in accepted['frozenBinarySDKToolKeyHashes'].items()
            if any(s in p for s in ('genai-common','genai-prompt','listenablefuture','kotlin-stdlib'))},
        runtimeTools={str(p):prepare.digest(p)for p in tools},productPathsUnchanged=inventory['product_paths_unchanged'],
        serverMode='owned-loopback-socket foreground acceptfd one-device; runtime still untested',
        AVD=AVD,serial=SERIAL,ADBport=PORT,canonicalRegistry=str(CLAIMS),oneShotKey=ONE_SHOT_KEY,
        SDKInvocation='one background checkStatus, no inputs or foreground retry',
        artifactRuntimeBeforeThisRun=False,startFreeDiskGiB=2.50,stopFreeDiskGiB=2.25,stopPressureAtLeast=2)


def validate(value):
    require(type(value)is dict,'BINDING_TYPE')
    require(value==snapshot(),'RUNTIME_BINDING_INPUTS_CHANGED')
    require(value['canonicalRegistry']==str(CLAIMS)and value['oneShotKey']==ONE_SHOT_KEY,'STABLE_REQUEST_REGISTRY')
    return value


def validate_cleanup_files(value):
    """No new helper process after cancellation; no new SDK action is allowed."""
    accepted=artifact()
    require(value['buildQAHash']==accepted['buildQAHash'],'BUILD_A_UNCHANGED')
    require(value['runtimeSourceFiles']=={name:prepare.digest(HERE/name)for name in CONTROLLER_FILES},'RUNTIME_B_UNCHANGED')
    require(value['runtimeSourceHash']==canonical_hash(value['runtimeSourceFiles']),'B_DIGEST')
    for path,expected in value['runtimeTools'].items():
        require(prepare.digest(Path(path))==expected,'RUNTIME_TOOL_UNCHANGED')
    require(value['canonicalRegistry']==str(CLAIMS)and value['oneShotKey']==ONE_SHOT_KEY,'STABLE_CLAIM')
    return value
