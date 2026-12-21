#!/usr/bin/env python3
"""Offline preparation inventory only. Never Java, ADB, build, package or SDK."""
import sys
if sys.flags.optimize:
    raise SystemExit('Refusing optimized Python before preparation checks')

import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
import zipfile
import process_owner

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
LAB = REPO.parent
BASE = '58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87'
PREFIX = 'R1-05/NoteOnce-Expo-R105/qa/android-sdk-status-probe/'
TARGET_HASH = '3afb7cdec20a99fa39a9da86b0da1751a9fb879e3fcba6d2b7764c17de989251'
CERT = 'fac61745dc0903786fb9ede62a962b399f7348f0bb6f899b8332667591033b9c'


def require(condition, code):
    if not condition:
        raise RuntimeError(code)


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def git(*args):
    return process_owner.checked_output(['git', '-C', str(REPO), *args])


def check():
    require(HERE.is_dir() and HERE.relative_to(REPO).as_posix() + '/' == PREFIX, 'QA path')
    git('merge-base', '--is-ancestor', BASE, 'HEAD')
    git('diff', '--exit-code', '--quiet', BASE, '--', '.', ':!' + PREFIX.rstrip('/'))
    others = git('ls-files', '--others', '--exclude-standard', '-z').decode().split('\0')
    require(all(not name or name.startswith(PREFIX) for name in others), 'Untracked path outside QA')
    ns = '{http://schemas.android.com/apk/res/android}'
    manifest = ET.parse(HERE / 'AndroidManifest.xml').getroot()
    require(manifest.get('package') == 'invalid.noteonce.lab.r110.availabilitytest', 'Test package')
    require(len(manifest.findall('instrumentation')) == 1, 'Instrumentation count')
    runner = manifest.find('instrumentation')
    require(runner.get(ns + 'name') == 'invalid.noteonce.lab.r110.availabilitytest.SdkStatusInstrumentation'
            and runner.get(ns + 'targetPackage') == 'invalid.noteonce.lab.r110', 'Fixed runner target')
    application = manifest.find('application')
    require(application is not None and len(list(application)) == 0, 'No app components')
    require(application.get(ns + 'debuggable') == application.get(ns + 'testOnly') == 'true'
            and application.get(ns + 'allowBackup') == 'false', 'Test-only Debug')
    require(not manifest.findall('uses-permission'), 'No test permissions')
    sdk = manifest.find('uses-sdk')
    require(sdk is not None and sdk.get(ns + 'minSdkVersion') == '26'
            and sdk.get(ns + 'targetSdkVersion') == '36', 'Test SDK')
    audit = LAB / 'evidence/android-shortcut-fix/runs/20261221T040921Z-17914edd/package'
    target = audit / '80922df-r110-shortcut-offline-debug.apk'
    require(target.is_file() and not target.is_symlink() and digest(target) == TARGET_HASH, 'Preserved target bytes')
    package = json.loads((audit / 'apk-check.json').read_text())
    require(package['debug_certificate_sha256'] == CERT and package['apk_sha256'] == TARGET_HASH,
            'Cached public signer scope')
    with zipfile.ZipFile(target) as archive:
        sdk_properties = {name: archive.read(name).decode('ascii') for name in
                          ('genai-common.properties', 'genai-prompt.properties')}
    require(all('version=1.0.0-beta4' in value for value in sdk_properties.values()), 'Packaged pinned SDK')
    pinned = json.loads((LAB / 'evidence/android-query-availability/pinned-artifacts.json').read_text())
    for item in pinned:
        require(digest(Path(item['existing_cache_path'])) == item['aar_sha256'], 'Cached AAR exact')
        jar = LAB / 'evidence/android-query-availability' / item['classes_jar']
        require(digest(jar) == item['classes_sha256'], 'Extracted compile jar exact')
    return {'base': BASE, 'HEAD': git('rev-parse', 'HEAD').decode().strip(),
            'product_paths_unchanged': True,
            'qa_sha256': {p.name: digest(p) for p in sorted(HERE.iterdir()) if p.is_file()},
            'target_APK_SHA256': TARGET_HASH, 'target_source': '80922df055407cc6ad4f7185b61319ff9687feed',
            'target_SDK_properties': sdk_properties, 'cached_public_debug_signer': CERT,
            'fresh_installed_signer_verified': False,
            'Python_tests': 'Run protocol_test.py separately; inventory is not a test receipt',
            'this_inventory_executes_Java_or_build': False,
            'this_inventory_calls_SDK_ADB_or_VM': False,
            'stage': 'Offline inventory only; separate dated receipts record actual tests/build/runtime'}


if __name__ == '__main__':
    require(len(sys.argv) == 1, 'Inventory accepts no execution flags')
    with process_owner.DeferredCancellation():
        print(json.dumps(check(), indent=2))
