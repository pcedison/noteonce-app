"""「關於」與隱私權政策：沒填好的欄位在測試識別只提醒，正式識別一律停止。只用標準函式庫。"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('stage', ROOT / 'R1-05/core_profile.py')
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


def identity(ios, android):
    return {'ios': {'bundleIdentifier': ios}, 'android': {'package': android}}


lab = identity('invalid.noteonce.lab.r110', 'invalid.noteonce.lab.r110')
real = identity('com.example.app', 'com.example.app')
profile.settled('提供者：〔待填：開發者名稱〕', lab)
for config in (real, identity('com.example.app', 'invalid.x'), identity('invalid.x', 'com.example.app')):
    for text in ('提供者：〔待填：開發者名稱〕', '提供者：待填'):
        try:
            profile.settled(text, config)
        except ValueError as error:
            assert '待填' in str(error)
        else:
            raise AssertionError('正式識別放行了待填的內容')
profile.settled('提供者：某公司', real)

with tempfile.TemporaryDirectory() as folder:
    tree = Path(folder) / 'R1-05'
    shutil.copytree(ROOT / 'R1-05', tree, ignore=shutil.ignore_patterns('node_modules', '__pycache__', 'out', 'evidence'))
    about = json.loads((tree / 'core/about.json').read_text())
    # 這裡驗的是測試識別的行為。正式識別的由 ci/identity.py 核對。
    (tree / 'core/identity.json').write_text(json.dumps(profile.LAB))
    count = 0

    def build(values):
        global count
        count += 1
        (tree / 'core/about.json').write_text(json.dumps(values))
        target = Path(folder) / ('core%d' % count)
        done = subprocess.run([sys.executable, tree / 'core_profile.py', target], capture_output=True, text=True, env=ENV)
        assert (done.returncode == 0) == target.exists(), done.stderr[-2000:]
        return done, json.loads((target / 'src/r105.json').read_text())['html'] if target.exists() else None

    done, page = build({**about, 'developer': '', 'effective': '', 'mailKept': ''})
    assert 'WARNING' in done.stderr and all('〔待填：%s〕' % x in page for x in ('開發者名稱', '生效日期', '信件保存期限'))
    done, page = build({**about, 'developer': 'A & <B>', 'effective': '2027-01-05', 'mailKept': '結案後 12 個月'})
    assert 'WARNING' not in done.stderr and '待填' not in page
    # 頁面裡是轉義後的字串，開發者名稱不能變成標籤。
    assert '提供者：A &amp; &lt;B&gt;' in page and '生效日期：2027 年 1 月 5 日' in page and '信件最多保存結案後 12 個月。' in page
    assert about['support'] in page and about['policyUrl'] in page
    for wrong in ({**about, 'effective': '2027-02-30'}, {**about, 'effective': '上架日'}, {k: v for k, v in about.items() if k != 'support'}, {**about, 'developer': None}):
        done, page = build(wrong)
        assert done.returncode and page is None, wrong
print('PASS about')
