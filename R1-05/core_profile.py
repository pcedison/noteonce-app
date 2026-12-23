"""Stage a new offline test project without modifying the lab or generating native projects."""
import json
from pathlib import Path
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
    if skipping or sections != 6 or any(s in host for s in ('Linking','NoteQuery','queryPlan','queryStatus','openDay(')):
        raise ValueError('Review optional host entries')
    return host


def stage(target):
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    if not target.parent.is_dir():
        raise NotADirectoryError(target.parent)
    config = json.loads((APP / 'app.json').read_text())
    expo = config['expo']
    expo.pop('scheme')
    expo['plugins'] = [p for p in expo['plugins'] if not (isinstance(p, list) and p[0] == 'expo-widgets')]
    if expo['plugins'] != ['expo-notifications', ['expo-splash-screen', {
        'image': './assets/icon.png', 'imageWidth': 92,
        'backgroundColor': '#eef3e9', 'resizeMode': 'contain',
    }]]:
        raise ValueError('Review plugins')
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
        for f in ('index.js','assets/icon.png','src/local-notifications.js','src/io.js','src/alerts.js','src/transport.js'):
            (build / f).parent.mkdir(exist_ok=True)
            shutil.copyfile(APP / f, build / f)
        shutil.copyfile(ROOT / 'core/local-only.cjs', build / 'local-only.cjs')
        for name, data in [('app',config),('package',package),('package-lock',lock)]:
            (build / (name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        (build / 'App.js').write_text(host)
        shutil.copytree(build, target)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Specify a new output directory')
    stage(Path(sys.argv[1]))
