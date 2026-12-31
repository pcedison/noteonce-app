"""把首發版的 App 專案產生到暫存處，再疊上內建 AI 原型，輸出一份獨立的測試專案。

首發版的檔案一個字都不改：只呼叫 R1-05/core_profile.py，疊加都做在輸出的副本上。
識別、名稱與記事頁的來源都和首發版不同，裝在手機上是另一個 App。用法：python3 proto/ai/stage.py <全新目錄>"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ID = 'com.pcedison.noteonce.ai'


def edit(path, old, new, count=1):
    text = path.read_text()
    if text.count(old) != count:
        raise ValueError('Expected %d of %r in %s, found %d' % (count, old[:80], path.name, text.count(old)))
    path.write_text(text.replace(old, new))


def script(text):
    # 內嵌在 <script> 裡，結尾標記要避開。
    return text.replace('</', '<\\/')


def overlay():
    bank = {p.stem: p.read_text() for p in sorted((HERE / 'bank').glob('*.txt'))}
    parts = [(HERE / 'engine' / f).read_text() for f in ('dates.js', 'find.js', 'remind.js', 'make.js')] + [(HERE / 'bank/index.js').read_text()]
    code = '\n'.join(parts) + '\nglobalThis.NoteAIBank=' + json.dumps(bank, ensure_ascii=False) + ';\n' + (HERE / 'app/page.js').read_text()
    return '<style>' + (HERE / 'app/page.css').read_text() + '</style>\n<script>\n' + script(code) + '\n</script>\n</body>'


def stage(target):
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory() as folder:
        app = Path(folder) / 'app'
        subprocess.run([sys.executable, '-B', str(ROOT / 'R1-05/core_profile.py'), str(app)], check=True, stdout=subprocess.DEVNULL, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        extra = overlay()
        for name in ('r105.json', 'page.en.json', 'page.hans.json'):
            path = app / 'src' / name
            page = json.loads(path.read_text())
            if page['html'].count('</body>') != 1:
                raise ValueError('Review ' + name)
            page['html'] = page['html'].replace('</body>', extra)
            path.write_text(json.dumps(page, ensure_ascii=False) + '\n')
        config = json.loads((app / 'app.json').read_text())
        expo = config['expo']
        expo.update(name='noteonce AI', slug='noteonce-ai-proto', platforms=['ios', 'android'])
        expo['ios'].update(bundleIdentifier=ID)
        expo['android'].update(package=ID)
        # 個人 Apple 帳號不能簽這個權限，原型用一般通知。
        expo['ios'].pop('entitlements')
        expo['ios']['infoPlist']['CFBundleDisplayName'] = 'noteonce AI'
        # 記事頁的來源不同，和首發版的資料分開。
        edit(app / 'src/transport.js', 'https://noteonce.invalid/', 'https://noteonce-ai.invalid/')
        edit(app / 'src/alerts.js', "ns='noteonce-'", "ns='noteonce-ai-'")
        (app / 'app.json').write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n')
        alerts = app / 'src/alerts.js'
        edit(alerts, "body:x.id==='evening'?t('今晚，留一點時間整理。'):t('有一則記事提醒。')", "body:x.id==='evening'?t('今晚，留一點時間整理。'):morning(x)?t('今天有幾件事值得先看：')+x.count:t('有一則記事提醒。')")
        edit(alerts, "x.id==='evening'?'active':'timeSensitive'", "'active'")
        edit(alerts, 'function contentFor(x){', 'const morning=x=>/^morning-[0-6]$/.test(x.id)&&x.count>=1&&x.count<=3;\nfunction contentFor(x){')
        edit(alerts, '|evening)$/.test(x?.id)', '|evening|morning-[0-6])$/.test(x?.id)')
        edit(app / 'src/language.js', 'const WORDS={', "const WORDS={\n '今天有幾件事值得先看：':['今天有几件事值得先看：','Things worth a look today: '],")
        host = app / 'App.js'
        edit(host, "import * as Notifications from './src/local-notifications';", "import {requireOptionalNativeModule} from 'expo-modules-core';\nimport {mindPort} from './src/mind';\nimport * as Notifications from './src/local-notifications';")
        edit(host, ' const [source]=useState(', """ const mind=useRef(null);
 if(!mind.current)mind.current=mindPort(()=>requireOptionalNativeModule('NoteMind'),js=>{if(alive.current)web.current?.injectJavaScript(js)},async text=>{
   const file=new File(Paths.cache,'noteonce-ai-result.json');if(file.exists)file.delete();file.create();file.write(text);
   await Share.shareAsync(file.uri,{mimeType:'application/json',UTI:'public.json'})
 });
 const [source]=useState(""")
        edit(host, "   if(r.event==='exitHome')", "   if(r.event==='mind'){if(loaded||r.op!=='run')void mind.current(r);return}\n   if(r.event==='exitHome')")
        shutil.copyfile(HERE / 'app/mind.js', app / 'src/mind.js')
        ios = app / 'modules/mind/ios'
        ios.mkdir(parents=True)
        shutil.copyfile(HERE / 'native/expo-module.config.json', ios.parent / 'expo-module.config.json')
        for name in ('Mind.swift', 'NoteMindModule.swift', 'NoteMind.podspec'):
            shutil.copyfile(HERE / 'native' / name, ios / name)
        # 語音試用。NOTE_VOICE_KIT 指向 voice/build.sh 的輸出時，連 TinyASR 的程式庫和中文模型一起放進去。
        for name in ('Voice.swift', 'NoteTinyASR.h', 'NoteTinyASR.m'):
            shutil.copyfile(HERE / 'voice' / name, ios / name)
        kit = os.environ.get('NOTE_VOICE_KIT')
        if kit:
            kit = Path(kit)
            shutil.copytree(kit / 'TinyASR.xcframework', ios / 'TinyASR.xcframework')
            for name in ('tinyasr.h', 'zh.tzf', 'silero_vad.onnx', 'TinyASR-LICENSE.txt', 'TinyASR-commit.txt'):
                shutil.copyfile(kit / name, ios / name)
        # Android：原型外殼與語音試用。NOTE_VOICE_KIT_ANDROID 指向 voice/build.sh android 的輸出時，連 TinyASR 一起放進去。
        droid = app / 'modules/mind/android'
        source = droid / 'src/main/java/expo/modules/notemind'
        source.mkdir(parents=True)
        shutil.copyfile(HERE / 'android/build.gradle', droid / 'build.gradle')
        shutil.copyfile(HERE / 'android/AndroidManifest.xml', droid / 'src/main/AndroidManifest.xml')
        for name in ('NoteMindModule.kt', 'Voice.kt'):
            shutil.copyfile(HERE / 'android' / name, source / name)
        kit = os.environ.get('NOTE_VOICE_KIT_ANDROID')
        if kit:
            kit = Path(kit)
            cpp = droid / 'src/main/cpp'
            shutil.copytree(HERE / 'android/cpp', cpp)
            for abi in ('arm64-v8a', 'x86_64'):
                (cpp / 'tinyasr' / abi).mkdir(parents=True)
                shutil.copyfile(kit / abi / 'libtinyasr.a', cpp / 'tinyasr' / abi / 'libtinyasr.a')
            shutil.copyfile(kit / 'tinyasr.h', cpp / 'tinyasr/tinyasr.h')
            (droid / 'src/main/assets').mkdir()
            for name in ('zh.tzf', 'silero_vad.onnx', 'TinyASR-LICENSE.txt'):
                shutil.copyfile(kit / name, droid / 'src/main/assets' / name)
        # 首發版擋掉麥克風；原型的語音試用要用，只在這份副本放行。
        expo['android']['blockedPermissions'].remove('android.permission.RECORD_AUDIO')
        expo['android']['permissions'].append('android.permission.RECORD_AUDIO')
        plist = expo['ios']['infoPlist']
        plist['NSMicrophoneUsageDescription'] = '語音試用會用麥克風錄下你說的話，只在這支手機上轉成文字，轉完就刪除錄音。'
        plist['NSSpeechRecognitionUsageDescription'] = '語音試用會用 Apple 內建的語音辨識，在這支手機上把錄音轉成文字。'
        (app / 'app.json').write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n')
        if any('com.vibebrick' in f.read_text() for f in app.rglob('*') if f.suffix in ('.json', '.js', '.swift')):
            raise ValueError('Release identity left in the prototype')
        shutil.copytree(app, target)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Specify a new output directory')
    stage(Path(sys.argv[1]).resolve())
    print('noteonce AI prototype staged')
