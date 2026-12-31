#!/usr/bin/env bash
# 把建好的 APK 裝到 GitHub 主機上的 Android 模擬器，打開後確認 40 秒內沒有當掉。
# 只證明「裝得上、開得起來」。模擬器沒有麥克風也不是真手機，語音要在真手機上試。用法：smoke.sh <apk> <紀錄資料夾>
set -euo pipefail
apk="$1" out="$2"
mkdir -p "$out"
export PATH="$PATH:$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin"
image='system-images;android-36;google_apis;x86_64'
yes | sdkmanager emulator "$image" >/dev/null 2>&1 || true
echo no | avdmanager create avd -f -n proto -k "$image" -d pixel_5 >/dev/null
nohup emulator @proto -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader_indirect -memory 3072 -timezone Asia/Taipei > "$out/emulator.log" 2>&1 &
adb wait-for-device
for i in $(seq 1 120); do
  [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
  sleep 5
done
[ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]
adb install -r "$apk" | tail -1
adb logcat -c
adb shell am start -W -n com.pcedison.noteonce.ai/.MainActivity | tail -4
sleep 40
adb logcat -d > "$out/logcat.txt" || true
adb exec-out screencap -p > "$out/opened.png" || true
if grep -E "FATAL EXCEPTION|Fatal signal" -A12 "$out/logcat.txt" | grep -q "com.pcedison.noteonce.ai\|notevoice\|notemind"; then
  grep -E "FATAL EXCEPTION|Fatal signal" -A20 "$out/logcat.txt" | head -60
  exit 1
fi
test -n "$(adb shell pidof com.pcedison.noteonce.ai | tr -d '\r')"
adb shell dumpsys activity activities | grep -m1 -E "ResumedActivity|topResumedActivity" | grep -q com.pcedison.noteonce.ai
echo 'ANDROID OPENS OK'
adb emu kill >/dev/null 2>&1 || true
