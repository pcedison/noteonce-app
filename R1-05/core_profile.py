"""Stage a new offline test project without modifying the lab or generating native projects."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
APP = ROOT / 'NoteOnce-Expo-R105'


def offline_host(source):
    # Exclude explicit optional sections only. Fail closed on unmatched markers.
    output = []
    skipping = False
    sections = 0
    for line in source.splitlines(keepends=True):
        if line.strip() == '// BEGIN OPTIONAL LAB' and not skipping:
            skipping = True
            sections += 1
        elif line.strip() == '// END OPTIONAL LAB' and skipping:
            skipping = False
        elif 'OPTIONAL LAB' in line:
            raise ValueError('Invalid host boundary')
        elif not skipping:
            output.append(line)
    host = ''.join(output)
    if skipping or sections != 6 or any(s in host for s in ('getInitialURL','Linking.addEventListener','openURL','NoteQuery','queryPlan','queryStatus','openDay(')):
        raise ValueError('Review optional host entries')
    return host


# 套件各自說明了用到哪些系統介面。靜態連結後商店只看主清單，所以全部寫進主清單。
# 內容必須等於 node_modules 裡各套件的 PrivacyInfo.xcprivacy 合計，由 ci/core_native.py 核對。
REASONS = {
    'DiskSpace': ['85F4.1', 'E174.1'],
    'FileTimestamp': ['0A2A.1', '3B52.1', 'C617.1'],
    'SystemBootTime': ['35F9.1'],
    'UserDefaults': ['CA92.1'],
}


def settled(shipped, expo):
    """開發者名稱、生效日期等還沒填好時，測試識別照常產出並提醒，正式識別一律停止。"""
    left = sorted(set(re.findall('〔?待填[^〕]{0,20}〕?', shipped)))
    if not left:
        return
    message = 'Fill in core/about.json: ' + '、'.join(left)
    if not all(x.startswith('invalid.') for x in (expo['ios']['bundleIdentifier'], expo['android']['package'])):
        raise ValueError(message)
    print('WARNING ' + message + '. A release identity will refuse to build.', file=sys.stderr)


def stage(target):
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    if not target.parent.is_dir():
        raise NotADirectoryError(target.parent)
    config = json.loads((APP / 'app.json').read_text())
    expo = config['expo']
    expo.pop('scheme')
    expo['name'] = 'noteonce'
    # 只用 SHA-256 核對內容，沒有加密功能。
    expo['ios']['config'] = {'usesNonExemptEncryption': False}
    # 介面只有繁體中文。沒有宣告時，App Store 會標成英文，系統選檔與日期畫面也會跟著用英文。
    expo['ios']['infoPlist'] = {'CFBundleDevelopmentRegion': 'zh-Hant', 'CFBundleLocalizations': ['zh-Hant']}
    expo['ios']['privacyManifests'] = {
        'NSPrivacyTracking': False, 'NSPrivacyTrackingDomains': [], 'NSPrivacyCollectedDataTypes': [],
        'NSPrivacyAccessedAPITypes': [{'NSPrivacyAccessedAPIType': 'NSPrivacyAccessedAPICategory' + kind, 'NSPrivacyAccessedAPITypeReasons': reasons} for kind, reasons in REASONS.items()],
    }
    expo['plugins'] = [p for p in expo['plugins'] if not (isinstance(p, list) and p[0] == 'expo-widgets')]
    if expo['plugins'] != ['expo-notifications', ['expo-splash-screen', {
        'image': './assets/icon.png', 'imageWidth': 92,
        'backgroundColor': '#eef3e9', 'resizeMode': 'contain',
    }]]:
        raise ValueError('Review plugins')
    # 沒有專用圖示時，Android 桌面會縮小原圖再加白底，狀態列則變成一塊白色方形。
    expo['plugins'][0] = ['expo-notifications', {'icon': './assets/notification.png', 'color': '#21633a'}]
    expo['android']['adaptiveIcon'] = {'foregroundImage': './assets/adaptive.png', 'monochromeImage': './assets/monochrome.png', 'backgroundColor': '#133f32'}
    # First in the list means last to run, so remote-push defaults cannot come back.
    expo['plugins'].insert(0, './local-only.cjs')
    package = json.loads((APP / 'package.json').read_text())
    lock = json.loads((APP / 'package-lock.json').read_text())
    package['dependencies'].pop('expo-widgets')
    lock['packages']['']['dependencies'].pop('expo-widgets')
    lock['packages'].pop('node_modules/expo-widgets')
    package['scripts'].pop('test')

    host = offline_host((APP / 'App.js').read_text())

    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        build = tmp / APP.name
        (build / 'source').mkdir(parents=True)
        (build / 'src').mkdir()
        for name in ('generate.cjs','page-bridge.js'):
            shutil.copyfile(APP / 'source' / name, build / 'source' / name)
        subprocess.run([sys.executable, 'build.py', '--core', build / 'source/trial.html'], cwd=ROOT / 'work', check=True)
        subprocess.run(['node', 'source/generate.cjs'], cwd=build, check=True)
        html = json.loads((build / 'src/r105.json').read_text())['html']
        if any(x in html for x in ('deviceAsk','queryStatus','queryPlan','consent110','fakeService','fakePurchase','demo105')):
            raise ValueError('Unexpected optional page entry')
        for f in ('index.js','assets/icon.png','src/local-notifications.js','src/io.js','src/copies.js','src/alerts.js','src/transport.js'):
            (build / f).parent.mkdir(exist_ok=True)
            shutil.copyfile(APP / f, build / f)
        shutil.copyfile(ROOT / 'core/local-only.cjs', build / 'local-only.cjs')
        for f in ('adaptive.png', 'monochrome.png', 'notification.png'):
            shutil.copyfile(ROOT / 'core/assets' / f, build / 'assets' / f)
        for name, data in [('app',config),('package',package),('package-lock',lock)]:
            (build / (name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        (build / 'App.js').write_text(host)
        shutil.copyfile(ROOT / 'core/top.js', build / 'src/top.js')
        # 首發版不得露出測試字樣。
        shipped = html + host + ''.join(f.read_text() for f in (build / 'src').glob('*.js'))
        for word in ('虛構', '驗收', '隔離試用', '測試庫', '測試版', 'dev.1', '1.1 dev'):
            if word in shipped:
                raise ValueError('Test wording in the release: ' + word)
        settled(shipped, expo)
        shutil.copytree(build, target)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Specify a new output directory')
    stage(Path(sys.argv[1]))
