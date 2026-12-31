"""打包給使用者自己安裝的資料夾。用法：python3 proto/ai/pack.py <全新資料夾> [zip 檔]"""
from pathlib import Path
import shutil
import sys
import zipfile

import stage

HERE = Path(__file__).resolve().parent
target = Path(sys.argv[1]).resolve()
target.mkdir()
stage.stage(target / 'app')
for f in sorted((HERE / 'phone').iterdir()):
    shutil.copy2(f, target / f.name)
# 語音試用：TinyASR 在使用者的 Mac 上照固定的版本取得並編譯，這裡只放做這件事的腳本與檔案雜湊。
(target / 'voice').mkdir()
for name in ('build.sh', 'files.sha256'):
    shutil.copy2(HERE / 'voice' / name, target / 'voice' / name)
exam = target / 'exam'
shutil.copytree(HERE / 'engine', exam / 'engine')
shutil.copytree(HERE / 'bank', exam / 'bank', ignore=shutil.ignore_patterns('*.cjs'))
shutil.copyfile(HERE / 'native/Mind.swift', exam / 'Mind.swift')
shutil.copyfile(HERE / 'mac/main.swift', exam / 'main.swift')
for f in target.glob('*.command'):
    f.chmod(0o755)
if len(sys.argv) > 2:
    # 保留可執行的權限，解壓縮後才能直接打開。
    with zipfile.ZipFile(sys.argv[2], 'x', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(p for p in target.rglob('*') if p.is_file()):
            z.write(f, 'NoteOnce-AI-原型/' + f.relative_to(target).as_posix())
print(target.name)
