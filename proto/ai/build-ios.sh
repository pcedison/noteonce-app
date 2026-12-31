#!/usr/bin/env bash
# 在拋棄式的 GitHub macOS 主機上編譯原型。不簽署、不安裝到手機。
# 用法：build-ios.sh prepare | simulator <輸出目錄> | open <輸出目錄> | device <輸出目錄>
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
root="$(cd "$(dirname "$0")/../.." && pwd)" id=com.pcedison.noteonce.ai package="$RUNNER_TEMP/ai"
export EXPO_NO_TELEMETRY=1 EXPO_OFFLINE=1 CI=1
# macOS 沒有 timeout。卡住就停下來並說是哪一步，不要空等。
within(){ local s="$1"; shift; echo "[$(date +%T)] $*" | cut -c1-160; perl -e 'alarm shift; exec @ARGV or die' "$s" "$@"; }
project(){ cd "$package/app/ios"; workspace=$(find . -maxdepth 1 -name '*.xcworkspace' | head -1); scheme=$(basename "$workspace" .xcworkspace); }
case "$1" in
prepare)
  python3 -B "$root/proto/ai/pack.py" "$package"
  # 沒有另外準備好的 TinyASR 時，走使用者 Mac 上的同一條路：在資料夾裡裝編譯工具、編實機用的程式庫。
  test -n "${NOTE_VOICE_KIT:-}" || within 900 /bin/bash "$package/voice.sh" "$package/app"
  within 900 /bin/bash "$package/prepare.sh" "$package/app" ;;
simulator)
  mkdir -p "$2"; project
  within 1500 xcodebuild -workspace "$workspace" -scheme "$scheme" -configuration Release -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' \
    -derivedDataPath "$RUNNER_TEMP/sim" ARCHS="$(uname -m)" ONLY_ACTIVE_ARCH=YES CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build -quiet
  app=$(find "$RUNNER_TEMP/sim/Build/Products/Release-iphonesimulator" -maxdepth 1 -name '*.app' | head -1)
  test -s "$app/main.jsbundle"
  test "$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")" = "$id"
  ditto "$app" "$RUNNER_TEMP/proto.app" ;;
open)
  mkdir -p "$2"
  within 60 xcrun simctl list runtimes available
  read -r kind runtime < <(xcrun simctl list runtimes available -j | python3 -c "
import json,sys
r=[x for x in json.load(sys.stdin)['runtimes'] if x['platform']=='iOS'][-1]
print([d['identifier'] for d in r['supportedDeviceTypes'] if 'iPhone' in d['name']][0],r['identifier'])")
  device=$(xcrun simctl create noteonce-ai "$kind" "$runtime"); echo "$kind $runtime" | tee "$2/device.txt"
  within 60 xcrun simctl boot "$device"
  within 600 xcrun simctl bootstatus "$device" -b | tail -2
  within 300 xcrun simctl install "$device" "$RUNNER_TEMP/proto.app"
  within 120 xcrun simctl launch "$device" "$id"
  sleep 30
  within 60 xcrun simctl io "$device" screenshot "$2/launch.png"
  within 120 xcrun simctl spawn "$device" log show --last 3m --style compact --predicate 'eventMessage CONTAINS "noteonce-ai model state"' | tee "$2/state.txt"
  grep -q 'noteonce-ai model state: ' "$2/state.txt"
  within 60 xcrun simctl spawn "$device" launchctl list | grep "$id"
  echo 'SIMULATOR OK' ;;
device)
  mkdir -p "$2"; project
  within 1800 xcodebuild -workspace "$workspace" -scheme "$scheme" -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' \
    -derivedDataPath "$RUNNER_TEMP/device" CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO build -quiet
  app=$(find "$RUNNER_TEMP/device/Build/Products/Release-iphoneos" -maxdepth 1 -name '*.app' | head -1)
  binary="$app/$(/usr/libexec/PlistBuddy -c 'Print CFBundleExecutable' "$app/Info.plist")"
  test "$(lipo -archs "$binary")" = arm64
  otool -L "$binary" | grep FoundationModels | tee "$2/link.txt"
  # 語音試用：TinyASR 有連進去，中文模型有放進 App。
  grep -q 'tinyasr' "$binary"
  test -s "$app/zh.tzf" -a -s "$app/silero_vad.onnx"
  otool -L "$binary" | grep -E 'Speech|AVF' | tee -a "$2/link.txt"
  echo 'DEVICE COMPILE OK' ;;
*) exit 64 ;;
esac
