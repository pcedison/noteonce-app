"""打包給使用者自己安裝的資料夾。用法：python3 proto/ai/pack.py <全新資料夾>"""
from pathlib import Path
import shutil
import sys

import stage

HERE = Path(__file__).resolve().parent
target = Path(sys.argv[1]).resolve()
target.mkdir()
stage.stage(target / 'app')
for f in sorted((HERE / 'phone').iterdir()):
    shutil.copy2(f, target / f.name)
exam = target / 'exam'
shutil.copytree(HERE / 'engine', exam / 'engine')
shutil.copytree(HERE / 'bank', exam / 'bank', ignore=shutil.ignore_patterns('*.cjs'))
shutil.copyfile(HERE / 'native/Mind.swift', exam / 'Mind.swift')
shutil.copyfile(HERE / 'mac/main.swift', exam / 'main.swift')
for f in target.glob('*.command'):
    f.chmod(0o755)
print(target.name)
