"""診斷用：最新系統映像上 App 為何沒有啟動。"""
import subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run


def show(*args):
    done = subprocess.run(['adb', 'shell', *args], capture_output=True, text=True, timeout=120)
    print('$', *args, '→', done.returncode, '\n' + (done.stdout + done.stderr)[-6000:], flush=True)


proof = Path(sys.argv[2]); proof.mkdir(parents=True, exist_ok=True)
p = run.Android(Path(sys.argv[1]), proof)
print(p.info)
show('getprop ro.build.version.sdk; getprop ro.build.version.codename; getconf PAGE_SIZE; df /data | tail -1; free -m | head -3')
for i in range(3):
    show('logcat -c')
    show('am start -W -n ' + run.ID + '/.MainActivity')
    time.sleep(15)
    show('pidof ' + run.ID)
    show('dumpsys window | grep -E "mCurrentFocus|mFocusedApp"')
    show('logcat -b crash -d | tail -60')
    show('logcat -d | grep -iE "ActivityTaskManager|ActivityManager|noteonce|ReactNative|WebView" | tail -50')
    run.thumbnail(p, 'launch-%d' % i)
    p.stop()
