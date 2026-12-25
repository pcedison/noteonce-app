"""逐項核對測試包的上架條件。只讀包本身，不簽署、不上傳。
用法：python3 ci/native/audit.py apk <檔案>｜aab <檔案>｜app <NoteOnce.app>
門檻依 2026-12 的商店規定：Google Play 目標 API 36 與 16 KB 分頁、App Store iOS 26 SDK 與隱私清單。"""
import json
import os
import plistlib
import re
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

CONFIG = json.loads((Path(__file__).resolve().parents[2] / 'R1-05/core/identity.json').read_text())
ID = CONFIG['bundleIdentifier' if sys.argv[1:2] == ['app'] else 'package']
# 換成正式識別後，包內任何檔案都不得留有這些字。有中文的程式碼以 UTF-16 存放，兩種都找。
TRACES = [word.encode(code) for word in ('noteonce.lab', 'noteonce.r110', 'noteonce-r110') for code in ('utf-8', 'utf-16-le')]
# 首發版只需要震動、本機提醒、由使用者打開的準時提醒、重新開機後還原提醒。通知套件另外帶入各家桌面角標的宣告，不涉及個人資料。
NEEDED = {'android.permission.VIBRATE', 'android.permission.POST_NOTIFICATIONS', 'android.permission.RECEIVE_BOOT_COMPLETED', 'android.permission.WAKE_LOCK',
          'android.permission.SCHEDULE_EXACT_ALARM',
          ID + '.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION'}
BADGES = re.compile(r'(com\.(sec|htc|sonymobile|sonyericsson|anddoes|majeur|huawei|oppo)\.|me\.everything\.badger|android\.permission\.READ_APP_BADGE)')


# 主清單必須保留的理由，和 R1-05/core_profile.py 的 REASONS 相同。
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'R1-05'))
from core_profile import REASONS


def clean(files):
    if not ID.startswith('invalid.'):
        left = [name for name, data in files if any(word in data for word in TRACES)]
        assert not left, '正式包留有測試識別：' + '、'.join(left[:8])


def packed(package):
    with zipfile.ZipFile(package) as z:
        for name in z.namelist():
            yield name, z.read(name)


def pages(data):
    """回傳 64 位元 ELF 各載入段的最小對齊。不是 64 位元就回傳 None。"""
    if data[:4] != b'\x7fELF' or data[4] != 2:
        return None
    at, size, count = struct.unpack('<Q', data[32:40])[0], *struct.unpack('<HH', data[54:58])
    loads = [struct.unpack('<Q', data[at + i * size + 48:at + i * size + 56])[0] for i in range(count) if struct.unpack('<I', data[at + i * size:at + i * size + 4])[0] == 1]
    return min(loads)


def libraries(package, zipped):
    found, wrong = {}, []
    with zipfile.ZipFile(package) as z:
        for x in z.infolist():
            m = re.search(r'(?:^|/)lib/([^/]+)/[^/]+\.so$', x.filename)
            if not m:
                continue
            found[m[1]] = found.get(m[1], 0) + 1
            least = pages(z.read(x))
            if least is not None and least < 16384:
                wrong.append(x.filename + ' 對齊 %d' % least)
            if zipped and least is not None and x.compress_type == 0:
                with open(package, 'rb') as raw:
                    raw.seek(x.header_offset + 26)
                    name, extra = struct.unpack('<HH', raw.read(4))
                if (x.header_offset + 30 + name + extra) % 16384:
                    wrong.append(x.filename + ' 在包內沒有對齊 16 KB')
    assert found, '包內沒有原生程式庫'
    assert not wrong, '不支援 16 KB 分頁：' + '；'.join(wrong[:8])
    return found


def dex(package):
    # Google Play 從 2027-02-15 起，DEX 超過 10 MB 的 App 要做程式碼精簡。先記下大小，不當成條件。
    with zipfile.ZipFile(package) as z:
        return sum(x.file_size for x in z.infolist() if x.filename.endswith('.dex'))


def apk(package):
    tools = sorted(Path(os.environ['ANDROID_HOME'], 'build-tools').iterdir(), key=lambda p: [int(x) for x in re.findall(r'\d+', p.name)])[-1]
    run = lambda *a: subprocess.run([tools / 'aapt2', 'dump', *a], capture_output=True, text=True, check=True).stdout
    badging, tree = run('badging', package), run('xmltree', package, '--file', 'AndroidManifest.xml')
    asked = set(re.findall(r"uses-permission(?:-sdk-23)?: name='([^']+)'", badging))
    extra = {p for p in asked - NEEDED if not BADGES.match(p)}
    assert not extra, '多出不需要的權限：' + '、'.join(sorted(extra))
    target = int(re.search(r"targetSdkVersion:'(\d+)'", badging)[1])
    assert target >= 36, '目標 API %d，商店要求 36' % target
    assert 'application-debuggable' not in badging and "package: name='" + ID + "'" in badging
    flag = lambda name: re.search(name + r'\([^)]*\)=(\S+)', tree)
    assert flag('allowBackup')[1] == 'false'
    assert not flag('usesCleartextTraffic') or flag('usesCleartextTraffic')[1] == 'false'
    # 沒有這兩項時，桌面圖示會被縮小加白底，狀態列會變成一塊白色方形。
    assert re.search(r"application: label='[^']*' icon='[^']*\.xml'", badging), '沒有 Android 專用的桌面圖示'
    assert 'default_notification_icon' in tree, '沒有通知圖示'
    assert flag('localeConfig'), '沒有宣告可選的語言'
    for gone in ('FirebaseInitProvider', 'ExpoFirebaseMessagingService', 'FirebaseInstanceIdReceiver'):
        assert gone not in tree, '仍有遠端推播元件 ' + gone
    clean(packed(package))
    return {'權限': sorted(asked & NEEDED), '桌面角標宣告': len(asked) - len(asked & NEEDED), '目標 API': target, '最低 API': int(re.search(r"(?:minSdkVersion|sdkVersion):'(\d+)'", badging)[1]),
            '名稱': re.search(r"application-label:'([^']*)'", badging)[1], '版本': re.search(r"versionName='([^']*)'", badging)[1], '組建編號': re.search(r"versionCode='(\d+)'", badging)[1], '程式庫 16 KB 對齊': libraries(package, True), 'DEX 位元組': dex(package), '位元組': package.stat().st_size}


def aab(package):
    found = libraries(package, False)
    assert {'arm64-v8a', 'armeabi-v7a'} <= set(found), '缺少手機架構 ' + str(found)
    with zipfile.ZipFile(package) as z:
        assert not [n for n in z.namelist() if re.fullmatch(r'META-INF/.*\.(RSA|DSA|EC)', n)], '上架包不應在這裡簽署'
        assert 'base/assets/index.android.bundle' in z.namelist()
    clean(packed(package))
    return {'架構': found, '簽署': '無', 'DEX 位元組': dex(package), '位元組': package.stat().st_size}


def app(package):
    info = plistlib.loads((package / 'Info.plist').read_bytes())
    assert info['CFBundleIdentifier'] == ID and info['CFBundleDisplayName'] == 'noteonce'
    assert info['ITSAppUsesNonExemptEncryption'] is False
    asks = [k for k in info if k.endswith('UsageDescription')]
    assert not asks and not info.get('UIBackgroundModes'), '多出權限或背景執行：' + str(asks or info.get('UIBackgroundModes'))
    assert info['NSAppTransportSecurity'].get('NSAllowsArbitraryLoads') is False
    # 商店頁的語言看安裝包。沒有宣告時會顯示成英文。
    languages = set(info.get('CFBundleLocalizations', [])) | {x.stem for x in package.glob('*.lproj')} - {'Base'}
    assert languages == {'en', 'zh-Hans', 'zh-Hant'} and info['CFBundleDevelopmentRegion'] == 'en', '語言不是英文、簡體與繁體：%s %s' % (sorted(languages), info['CFBundleDevelopmentRegion'])
    major = int(re.match(r'[a-z]+(\d+)', info['DTSDKName'])[1])
    assert major >= 26, 'SDK %d，商店要求 26' % major
    assert float(re.match(r'\d+(\.\d+)?', info['MinimumOSVersion'])[0]) >= 13
    # 用到的系統介面都要在隱私清單內說明理由。
    privacy = plistlib.loads((package / 'PrivacyInfo.xcprivacy').read_bytes())
    assert privacy.get('NSPrivacyTracking') is False and not privacy.get('NSPrivacyCollectedDataTypes') and not privacy.get('NSPrivacyTrackingDomains')
    reasons = {x['NSPrivacyAccessedAPIType'].replace('NSPrivacyAccessedAPICategory', ''): x['NSPrivacyAccessedAPITypeReasons'] for x in privacy.get('NSPrivacyAccessedAPITypes', [])}
    # 內容由 core_profile.py 寫入，和各套件的說明合計相同。封裝後少了任何一項就停下來。
    missing = ['%s %s' % (kind, r) for kind, wanted in REASONS.items() for r in wanted if r not in reasons.get(kind, [])]
    assert not missing, '隱私清單缺少理由：' + '、'.join(missing)
    assert (package / 'Assets.car').exists() and info.get('CFBundleIcons')
    assert not (package / 'PlugIns').exists(), '不應有擴充元件'
    clean((str(f.relative_to(package)), f.read_bytes()) for f in package.rglob('*') if f.is_file())
    size = sum(f.stat().st_size for f in package.rglob('*') if f.is_file())
    return {'SDK': info['DTSDKName'], '最低系統': info['MinimumOSVersion'], '版本': info['CFBundleShortVersionString'], '組建編號': info['CFBundleVersion'], '權限說明': '無', '語言': sorted(languages), '隱私清單理由': reasons, '位元組': size}


if __name__ == '__main__':
    try:
        print(json.dumps({'apk': apk, 'aab': aab, 'app': app}[sys.argv[1]](Path(sys.argv[2])), ensure_ascii=False))
    except AssertionError as problem:
        sys.exit('上架條件不符：' + str(problem))
