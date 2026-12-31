#!/usr/bin/env bash
# 把建好的 APK 裝到 GitHub 主機上的 Android 模擬器，打開後確認 40 秒內沒有當掉。
# 只證明「裝得上、開得起來」。模擬器沒有麥克風也不是真手機，語音要在真手機上試。用法：smoke.sh <apk> <紀錄資料夾>
set -euo pipefail
apk="$1" out="$2"
mkdir -p "$out"
export PATH="$PATH:$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin"
image='system-images;android-36;google_apis;x86_64'
# 模擬器和建立工具預設找的資料夾不同，明講放哪裡。
export ANDROID_AVD_HOME="$RUNNER_TEMP/avd"
mkdir -p "$ANDROID_AVD_HOME"
step(){ echo "[$(date +%T)] $*"; }
step 'emulator and system image'
(yes || true) | timeout 900 sdkmanager emulator "$image" > "$out/sdkmanager.log" 2>&1 || { tail -20 "$out/sdkmanager.log"; exit 1; }
echo no | timeout 120 avdmanager create avd -f -n proto -k "$image" -d pixel_5 >/dev/null
step 'start'
nohup emulator @proto -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader_indirect -memory 3072 -timezone Asia/Taipei > "$out/emulator.log" 2>&1 &
sleep 5; grep -q "Unknown AVD" "$out/emulator.log" && { cat "$out/emulator.log"; exit 1; }
timeout 240 adb wait-for-device || { tail -30 "$out/emulator.log"; exit 1; }
booted=''
for i in $(seq 1 96); do
  booted="$(timeout 20 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
  [ "$booted" = 1 ] && break
  sleep 5
done
[ "$booted" = 1 ] || { tail -30 "$out/emulator.log"; exit 1; }
step 'install'
timeout 300 adb install -r "$apk" | tail -1
adb logcat -c || true
step 'open'
timeout 120 adb shell am start -W -n com.pcedison.noteonce.ai/.MainActivity | tail -4
sleep 40
timeout 60 adb logcat -d > "$out/logcat.txt" || true
timeout 30 adb exec-out screencap -p > "$out/opened.png" || true
if grep -E "FATAL EXCEPTION|Fatal signal" -A12 "$out/logcat.txt" | grep -q "com.pcedison.noteonce.ai\|notevoice\|notemind"; then
  grep -E "FATAL EXCEPTION|Fatal signal" -A20 "$out/logcat.txt" | head -60
  exit 1
fi
test -n "$(timeout 20 adb shell pidof com.pcedison.noteonce.ai | tr -d '\r')"
timeout 30 adb shell dumpsys activity activities | grep -E "ResumedActivity|topResumedActivity" | grep -q com.pcedison.noteonce.ai
echo 'ANDROID OPENS OK'
adb emu kill >/dev/null 2>&1 || true
