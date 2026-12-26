"""Stage a new offline test project without modifying the lab or generating native projects."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'core'))
import translate

APP = ROOT / 'NoteOnce-Expo-R105'
IDENTITY = ROOT / 'core/identity.json'
# 原始碼一律是測試識別。首發版的識別只從 identity.json 來，兩者相同時輸出不變。
# 第一次公開後，identity.json 裡除了 slug 都不能再改，否則使用者的記事或提醒會看似消失。
LAB = {
    'bundleIdentifier': 'invalid.noteonce.lab.r110',
    'package': 'invalid.noteonce.lab.r110',
    'slug': 'noteonce-r110-device-lab',
    'origin': 'https://noteonce-r110-device.invalid/',
    'storageKey': 'noteonce.r110.expo.device.20261220',
    'notificationPrefix': 'noteonce-r110-',
}
PAGE_KEY = 'noteonce.r110.sandbox.20261220'
SHAPES = {
    # invalid. 開頭一律視為測試識別，不能當成正式值。
    'bundleIdentifier': r'(?!invalid\.)[A-Za-z][A-Za-z0-9-]*(\.[A-Za-z0-9][A-Za-z0-9-]*)+',
    'package': r'(?!invalid\.)[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+',
    'slug': r'[a-z0-9]+(-[a-z0-9]+)*',
    # 虛構網域，不會連線。結尾斜線要保留，外殼逐字比對網址。
    'origin': r'https://[a-z0-9-]+(\.[a-z0-9-]+)*\.invalid/',
    # noteonce.v1 是最早的網頁版用過的鍵，generate.cjs 會拒絕。
    'storageKey': r'(?!.*noteonce\.v1)[a-z0-9]+([.-][a-z0-9]+)*',
    'notificationPrefix': r'[a-z0-9]+(-[a-z0-9]+)*-',
}
TRACE = re.compile(r'r110|device\.invalid|expo\.device|(?<![a-z])(lab|dev|sandbox)(?![a-z])', re.I)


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


def identity():
    """讀取識別。只接受全部是測試值，或全部是正式值，改一半就拒絕。"""
    values = json.loads(IDENTITY.read_text())
    if values == LAB:
        return values
    if set(values) != set(LAB):
        raise ValueError('identity.json needs exactly: ' + ', '.join(LAB))
    for name, shape in SHAPES.items():
        if not isinstance(values[name], str) or not re.fullmatch(shape, values[name]) or TRACE.search(values[name]):
            raise ValueError('Review %s in identity.json: %r' % (name, values[name]))
    return values


def version():
    """版本給使用者看，組建編號給商店看。每次上傳都要比上一次大，兩端共用同一個數字。"""
    values = json.loads((ROOT / 'core/version.json').read_text())
    if set(values) != {'version', 'build'} or not re.fullmatch(r'\d+\.\d+\.\d+', str(values['version'])) or type(values['build']) is not int or not 1 <= values['build'] <= 2100000000:
        raise ValueError('Review core/version.json: %r' % values)
    return values


def swap(path, old, new):
    text = path.read_text()
    if text.count(old) != 1:
        raise ValueError('Expected one %s in %s' % (old, path.name))
    path.write_text(text.replace(old, new))


def traces(folder):
    """列出留在產出檔裡的測試識別。鎖檔只看專案自己的欄位，其餘是第三方套件的名稱與摘要。"""
    found = []
    for f in sorted(p for p in folder.rglob('*') if p.is_file() and p.suffix != '.png'):
        text = f.read_text()
        if f.name == 'package-lock.json':
            lock = json.loads(text)
            text = json.dumps([lock['name'], lock['version'], lock['packages']['']])
        found += ['%s: %s' % (f.relative_to(folder), text[max(0, m.start() - 30):m.end() + 30]) for m in TRACE.finditer(f.name + '\n' + text)]
    return found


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
    values = identity()
    release = values != LAB
    config = json.loads((APP / 'app.json').read_text())
    expo = config['expo']
    expo.pop('scheme')
    expo['name'] = 'noteonce'
    expo['slug'] = values['slug']
    number = version()
    expo['version'] = number['version']
    expo['ios']['buildNumber'] = str(number['build'])
    expo['android']['versionCode'] = number['build']
    expo['ios']['bundleIdentifier'] = values['bundleIdentifier']
    expo['android']['package'] = values['package']
    # 只用 SHA-256 核對內容，沒有加密功能。
    expo['ios']['config'] = {'usesNonExemptEncryption': False}
    expo['ios']['entitlements'] = {'com.apple.developer.usernotifications.time-sensitive': True}
    # 沒有宣告語言時，App Store 會標錯，系統選檔與日期畫面也不會跟著換。其他語言的手機一律用英文。
    expo['ios']['infoPlist'] = {'CFBundleDevelopmentRegion': 'en', 'CFBundleLocalizations': ['en', 'zh-Hans', 'zh-Hant']}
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
    expo['plugins'][1][1].update(image='./assets/splash.png', dark={'image': './assets/splash.png', 'backgroundColor': '#152320'})
    # 由使用者自己到系統設定打開，提醒才會準時。沒有打開也能用，只是系統可能延後。
    expo['android']['permissions'] = ['android.permission.SCHEDULE_EXACT_ALARM']
    expo['android']['adaptiveIcon'] = {'foregroundImage': './assets/adaptive.png', 'backgroundImage': './assets/adaptive-back.png', 'monochromeImage': './assets/monochrome.png'}
    # 深色的底由系統提供，著色版要自帶黑底。
    expo['ios']['icon'] = {'light': './assets/icon.png', 'dark': './assets/ios-dark.png', 'tinted': './assets/ios-tinted.png'}
    # First in the list means last to run, so remote-push defaults cannot come back.
    expo['plugins'].insert(0, './local-only.cjs')
    package = json.loads((APP / 'package.json').read_text())
    lock = json.loads((APP / 'package-lock.json').read_text())
    package['dependencies'].pop('expo-widgets')
    lock['packages']['']['dependencies'].pop('expo-widgets')
    lock['packages'].pop('node_modules/expo-widgets')
    package['scripts'].pop('test')
    if release:
        for own in (package, lock, lock['packages']['']):
            own.update(name=values['slug'], version=expo['version'])

    host = offline_host((APP / 'App.js').read_text())

    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        build = tmp / APP.name
        (build / 'source').mkdir(parents=True)
        (build / 'src').mkdir()
        for name in ('generate.cjs','page-bridge.js'):
            shutil.copyfile(APP / 'source' / name, build / 'source' / name)
        subprocess.run([sys.executable, 'build.py', '--core', build / 'source/trial.html'], cwd=ROOT / 'work', check=True)
        swap(build / 'source/generate.cjs', LAB['storageKey'], values['storageKey'])
        if release:
            for name in ('trial.html', 'generate.cjs'):
                swap(build / 'source' / name, PAGE_KEY, values['storageKey'])
        subprocess.run(['node', 'source/generate.cjs'], cwd=build, check=True)
        html = json.loads((build / 'src/r105.json').read_text())['html']
        if any(x in html for x in ('deviceAsk','queryStatus','queryPlan','consent110','fakeService','fakePurchase','demo105')):
            raise ValueError('Unexpected optional page entry')
        # 繁體頁面是原稿，另外兩份由它翻譯而來，漏一句就停下來。
        pages = {name: translate.translate(html, name) for name in translate.LANGUAGES}
        for name, text in pages.items():
            (build / 'src' / ('page.%s.json' % name)).write_text(json.dumps({'html': text}, ensure_ascii=False) + '\n')
        for f in ('index.js','assets/icon.png','assets/opening.png','assets/opening@2x.png','assets/opening@3x.png','assets/opening@4x.png',
                  'src/local-notifications.js','src/io.js','src/copies.js','src/alerts.js','src/transport.js','src/opening.js'):
            (build / f).parent.mkdir(exist_ok=True)
            shutil.copyfile(APP / f, build / f)
        swap(build / 'src/transport.js', LAB['origin'], values['origin'])
        swap(build / 'src/alerts.js', LAB['notificationPrefix'], values['notificationPrefix'])
        shutil.copyfile(ROOT / 'core/local-only.cjs', build / 'local-only.cjs')
        for f in ('adaptive.png', 'adaptive-back.png', 'monochrome.png', 'notification.png', 'splash.png', 'ios-dark.png', 'ios-tinted.png'):
            shutil.copyfile(ROOT / 'core/assets' / f, build / 'assets' / f)
        for name, data in [('app',config),('package',package),('package-lock',lock)]:
            (build / (name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        (build / 'App.js').write_text(host)
        shutil.copyfile(ROOT / 'core/top.js', build / 'src/top.js')
        shutil.copyfile(ROOT / 'core/language.js', build / 'src/language.js')
        # 首發版不得露出測試字樣。
        shipped = html + ''.join(pages.values()) + host + ''.join(f.read_text() for f in (build / 'src').glob('*.js'))
        for word in ('虛構', '驗收', '隔離試用', '測試庫', '測試版', 'dev.1', '1.1 dev'):
            if word in shipped:
                raise ValueError('Test wording in the release: ' + word)
        left = traces(build) if release else []
        if left:
            raise ValueError('Test identity in the release:\n' + '\n'.join(left))
        settled(shipped, expo)
        shutil.copytree(build, target)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Specify a new output directory')
    stage(Path(sys.argv[1]))
