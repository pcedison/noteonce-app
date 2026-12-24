"""在自己的 Mac 上跑 iOS 模擬器驗證。只動新的工作資料夾，以及自己建立的專用模擬器 noteonce-core-lab。

用法：python3 ci/native/local.py <尚不存在的工作資料夾> [先前的工作資料夾]
給了先前的資料夾，而且產品內容完全相同時，沿用那次的 App 包，只重跑測試。環境變數 ONLY 可指定項目。
不使用 sudo、不改全域設定、不刪除任何既有檔案、不簽署、不上傳。空間或記憶體不足時只結束自己啟動的程序。
"""
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
START, PAUSE, STOP, BOOT = 15, 12, 10, 11  # GiB：開始建置、不再新增負載、安全停止、啟動模擬器
state = {'lowest': 1e9, 'child': None, 'stopped': None}


def free(folder):
    return shutil.disk_usage(folder).free / 2 ** 30


def pressure():
    """1 綠燈、2 黃燈、4 紅燈。"""
    return int(subprocess.run(['sysctl', '-n', 'kern.memorystatus_vm_pressure_level'], capture_output=True, text=True).stdout.strip() or 0)


def verdict(space, level, needed):
    if space < needed:
        return '可用空間 %.1f GiB，低於 %d GiB' % (space, needed)
    if level != 1:
        return '記憶體壓力不是綠燈（%s）' % level
    return None


def finish(child):
    for how, wait in ((signal.SIGTERM, 20), (signal.SIGKILL, 5)):
        try:
            os.killpg(child.pid, how)
            child.wait(wait)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            pass


def watch(folder):
    while True:
        space = free(folder)
        state['lowest'] = min(state['lowest'], space)
        child = state['child']
        if child and child.poll() is None and (space < STOP or pressure() == 4) and not state['stopped']:
            state['stopped'] = '安全停止：可用空間 %.1f GiB，記憶體壓力 %s' % (space, pressure())
            print(state['stopped'], flush=True)
            finish(child)
        time.sleep(5)


def step(name, needed, folder, command, env):
    problem = state['stopped'] or verdict(free(folder), pressure(), needed)
    if problem:
        print('停在「%s」之前：%s' % (name, problem), flush=True)
        return 1
    print('開始 %s，可用空間 %.1f GiB' % (name, free(folder)), flush=True)
    began = time.time()
    with open(folder / (name + '.log'), 'w') as log:
        state['child'] = subprocess.Popen(command, env=env, start_new_session=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in state['child'].stdout:
            log.write(line)
            if name == '測試':
                print(line, end='', flush=True)
    code = state['child'].wait()
    print('%s 結束，結束碼 %s，%d 秒' % (name, code, time.time() - began), flush=True)
    if code and name != '測試':
        print((folder / (name + '.log')).read_text()[-3000:])
    return code or (1 if state['stopped'] else 0)


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    if sys.platform != 'darwin' or platform.machine() != 'arm64':
        raise SystemExit('只能在 Apple 晶片的 Mac 上執行')
    folder = Path(sys.argv[1]).expanduser().resolve()
    if folder.exists():
        raise SystemExit('工作資料夾已存在，請換一個新的名稱')
    missing = [x for x in ('xcodebuild', 'xcrun', 'node', 'npm', 'pod', 'git') if not shutil.which(x)]
    if missing:
        raise SystemExit('缺少工具：' + '、'.join(missing))
    major = subprocess.run(['node', '-p', 'process.versions.node.split(".")[0]'], capture_output=True, text=True).stdout.strip()
    if major != '24':
        raise SystemExit('需要 Node 24，目前是 ' + major + '。請把 Node 24 放在 PATH 最前面')
    booted = subprocess.run(['xcrun', 'simctl', 'list', 'devices', 'booted'], capture_output=True, text=True).stdout
    if '(Booted)' in booted:
        raise SystemExit('已有模擬器在執行。為避免影響其他工作，請自行確認並關閉後再試')
    root = HERE.parents[1]
    git = lambda *a: subprocess.run(['git', '-C', str(root), *a], capture_output=True, text=True, check=True).stdout.strip()
    if git('status', '--porcelain'):
        raise SystemExit('來源有未提交的修改，結果無法對應到單一提交')
    package = folder / 'package'
    if len(sys.argv) == 3:
        package = Path(sys.argv[2]).expanduser().resolve() / 'package'
        if json.loads((package / 'source.json').read_text()).get('product') != git('rev-parse', 'HEAD:R1-05'):
            raise SystemExit('先前的包不是同一份產品內容，不能沿用')
    folder.mkdir(parents=True)
    subprocess.Popen(['caffeinate', '-i', '-w', str(os.getpid())])
    threading.Thread(target=watch, args=(folder,), daemon=True).start()
    env = {**os.environ, 'NOTEONCE_LOCAL': '1', 'RUNNER_TEMP': str(folder), 'SOURCE_SHA': git('rev-parse', 'HEAD'), 'PYTHONUNBUFFERED': '1'}
    code = 1
    try:
        fresh = package.parent == folder
        code = (fresh and step('建置', START, folder, ['bash', str(HERE / 'build.sh'), 'ios', str(package)], env)) or \
            step('測試', max(BOOT, PAUSE), folder, [sys.executable, str(HERE / 'run.py'), 'ios', str(package), str(folder / 'evidence')], env) or \
            (fresh and step('實機版編譯', PAUSE, folder, ['bash', str(HERE / 'build.sh'), 'store-ios', str(folder / 'store')], env)) or 0
    except KeyboardInterrupt:
        finish(state['child'])
    finally:
        # 正常結束時 run.py 已關機。中途停止時在這裡補關，只關自己的裝置。
        subprocess.run(['xcrun', 'simctl', 'shutdown', 'noteonce-core-lab'], capture_output=True)
        size = subprocess.run(['du', '-sh', str(folder)], capture_output=True, text=True).stdout.split('\t')[0]
        print('最低可用空間 %.1f GiB，工作資料夾 %s。結果在 evidence/report.json' % (state['lowest'], size))
        print('通過' if code == 0 else '未通過或未完成')
    return code


if __name__ == '__main__':
    sys.exit(main())
