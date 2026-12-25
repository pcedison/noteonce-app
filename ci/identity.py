"""證明只改 R1-05/core/identity.json 一個檔，就能把測試識別全部換成正式識別。儲存庫本身不會被改動。
用法：
  python3 ci/identity.py               在暫存副本填入明顯的假值，產出首發版並逐處核對，也確認改一半的設定會被拒絕
  python3 ci/identity.py same <提交>    用該提交與目前內容各產出一次首發版，逐位元比對
  python3 ci/identity.py try <指令...>  在填了假值的暫存副本裡執行其他檢查，例如 try python3 ci/core_profile.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG, ABOUT = 'R1-05/core/identity.json', 'R1-05/core/about.json'
SAMPLE = {
    'bundleIdentifier': 'com.example.placeholder',
    'package': 'com.example.placeholder_app',
    'slug': 'placeholder',
    'origin': 'https://placeholder.invalid/',
    'storageKey': 'placeholder.library',
    'notificationPrefix': 'placeholder-',
}
# 正式識別不接受待填的欄位，所以一併填上。
BLANKS = {'developer': 'Placeholder', 'effective': '2030-01-02', 'mailKept': '一年'}
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
SHELL = """
const a=require('node:assert/strict'),[dir,raw]=process.argv.slice(1),want=JSON.parse(raw);
const M=require('node:module'),load=M._load;M._load=(id,...x)=>id==='react-native'?{Platform:{OS:'android'},Settings:{}}:load(id,...x);
a.equal(require(dir+'/src/transport.js').origin,want.origin);
// 三種語言的頁面要用同一個儲存鍵，換語言時記事才會在。
for(const f of ['r105','page.en','page.hans']){const html=require(dir+'/src/'+f+'.json').html;
 a.equal(html.split("const LS_KEY = '"+want.storageKey+"';").length,2);}
const app=require(dir+'/app.json').expo;
a.deepEqual([app.ios.bundleIdentifier,app.android.package,app.slug],[want.bundleIdentifier,want.package,want.slug]);
for(const f of ['package.json','package-lock.json']){const p=require(dir+'/'+f);a.deepEqual([p.name,p.version],[want.slug,app.version])}
const {scheduler,route}=require(dir+'/src/alerts.js'),seen=[];
const api={setNotificationChannelAsync:async id=>{seen.push(id)},getExactAlarmPermissionsAsync:async()=>({granted:true}),requestPermissionsAsync:async()=>({granted:true}),
 getAllScheduledNotificationsAsync:async()=>[],scheduleNotificationAsync:async x=>{seen.push(x.identifier,x.trigger.channelId)}};
scheduler(api,true)({enabled:true,ask:true,items:[{id:'one-1',day:'2030-01-02',time:Date.now()+3600000}]}).then(state=>{
 a.equal(state,'ready');
 a.deepEqual(seen,[want.notificationPrefix+'reminders',want.notificationPrefix+'one-1',want.notificationPrefix+'reminders']);
 a.equal(route({identifier:want.notificationPrefix+'one-1',content:{data:{day:'2030-01-02'}}}),'2030-01-02');
}).catch(e=>{console.error(e);process.exitCode=1});
"""


def copy(folder, values):
    """暫存副本。只帶原始碼，不帶安裝過的套件。"""
    skip = shutil.ignore_patterns('node_modules', '__pycache__', 'out', 'evidence')
    for name in ('R1-05', 'ci'):
        shutil.copytree(ROOT / name, folder / name, ignore=skip)
    (folder / CONFIG).write_text(json.dumps(values, indent=2) + '\n')
    about = json.loads((folder / ABOUT).read_text())
    (folder / ABOUT).write_text(json.dumps({**about, **BLANKS}, ensure_ascii=False, indent=2) + '\n')
    return folder


def stage(tree, target):
    return subprocess.run([sys.executable, tree / 'R1-05/core_profile.py', target], capture_output=True, text=True, env=ENV)


def placeholder(folder):
    committed = {**json.loads((ROOT / CONFIG).read_text()), **json.loads((ROOT / ABOUT).read_text())}
    assert not [v for v in committed.values() if 'example' in v or 'placeholder' in v.lower()], '設定檔裡是假值'
    tree = copy(folder / 'tree', SAMPLE)
    done = stage(tree, folder / 'core')
    assert done.returncode == 0, done.stderr[-2000:]
    subprocess.run(['node', '-e', SHELL, str(folder / 'core'), json.dumps(SAMPLE)], check=True)
    # lab 版不受影響，仍是測試識別。
    lab = json.loads((tree / 'R1-05/NoteOnce-Expo-R105/app.json').read_text())['expo']
    known = {'bundleIdentifier': lab['ios']['bundleIdentifier'], 'package': lab['android']['package'], 'slug': lab['slug'],
             'origin': 'https://noteonce-r110-device.invalid/', 'storageKey': 'noteonce.r110.expo.device.20261220', 'notificationPrefix': 'noteonce-r110-'}
    # 測試工具從同一個設定讀識別，自己不留一份。
    read = lambda name, *args: subprocess.run([sys.executable, '-c', 'import sys;sys.argv=sys.argv[1:];import ' + name + ';print(' + name + '.ID)', name, *args],
                                              cwd=tree / 'ci/native', capture_output=True, text=True, check=True, env=ENV).stdout.strip()
    assert [read('run', 'ios'), read('run', 'android')] == [SAMPLE['bundleIdentifier'], SAMPLE['package']]
    assert [read('audit', 'app'), read('audit', 'apk'), read('audit', 'aab')] == [SAMPLE['bundleIdentifier'], SAMPLE['package'], SAMPLE['package']]
    for f in sorted((ROOT / 'ci/native').rglob('*')):
        if f.is_file() and f.suffix != '.pyc':
            fixed = [v for k, v in known.items() if k != 'notificationPrefix' and v in f.read_text()]
            assert not fixed, '%s 寫死了 %s' % (f.name, fixed)
    # 漏改一項、格式不對、少一項都要停下來，不能產出。
    wrong = [{**SAMPLE, k: v} for k, v in known.items()]
    wrong += [{k: v for k, v in SAMPLE.items() if k != 'slug'}, {**SAMPLE, 'origin': 'https://placeholder.invalid'}, {**SAMPLE, 'origin': 'https://example.com/'},
              {**SAMPLE, 'package': 'com.example.place-holder'}, {**SAMPLE, 'bundleIdentifier': 'placeholder'}, {**SAMPLE, 'bundleIdentifier': 'invalid.placeholder'}, {**SAMPLE, 'package': 'invalid.placeholder'}, {**SAMPLE, 'storageKey': 'noteonce.v1'}, {**SAMPLE, 'storageKey': "x';"}]
    for i, values in enumerate(wrong):
        (tree / CONFIG).write_text(json.dumps(values))
        target = folder / ('wrong%d' % i)
        done = stage(tree, target)
        assert done.returncode and 'identity.json' in done.stderr and not target.exists(), values
    (tree / CONFIG).write_text(json.dumps(SAMPLE))
    # 正式識別下，開發者名稱等三項少填任何一項都不能產出。
    filled = json.loads((tree / ABOUT).read_text())
    for name in BLANKS:
        (tree / ABOUT).write_text(json.dumps({**filled, name: ''}))
        done = stage(tree, folder / name)
        assert done.returncode and 'about.json' in done.stderr and not (folder / name).exists(), name
    (tree / ABOUT).write_text(json.dumps(filled))
    # 原始碼多了一處沒對應到的測試識別時，產出也要停下來。
    with (tree / 'R1-05/NoteOnce-Expo-R105/src/io.js').open('a') as f:
        f.write("// noteonce-r110-extra\n")
    done = stage(tree, folder / 'extra')
    assert done.returncode and 'Test identity in the release' in done.stderr and not (folder / 'extra').exists()
    print('PASS 假值全部換到，%d 種錯誤設定、待填欄位與漏網的測試識別都被拒絕' % len(wrong))


def same(folder, commit):
    (folder / 'old').mkdir()
    archive = subprocess.run(['git', '-C', ROOT, 'archive', commit, 'R1-05'], capture_output=True, check=True).stdout
    subprocess.run(['tar', '-x', '-C', folder / 'old'], input=archive, check=True)
    for tree, name in ((folder / 'old', 'before'), (ROOT, 'after')):
        done = stage(tree, folder / name)
        assert done.returncode == 0, done.stderr[-2000:]
    found = subprocess.run(['diff', '-r', 'before', 'after'], cwd=folder, capture_output=True, text=True)
    assert found.returncode == 0, found.stdout[:3000]
    print('PASS 與 %s 產出的首發版逐位元相同，%d 個檔案' % (commit, sum(f.is_file() for f in (folder / 'after').rglob('*'))))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as top:
        if sys.argv[1:] == []:
            placeholder(Path(top))
        elif len(sys.argv) == 3 and sys.argv[1] == 'same':
            same(Path(top), sys.argv[2])
        elif len(sys.argv) > 2 and sys.argv[1] == 'try':
            sys.exit(subprocess.run(sys.argv[2:], cwd=copy(Path(top) / 'tree', SAMPLE), env=ENV).returncode)
        else:
            raise SystemExit(__doc__)
