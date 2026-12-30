#!/usr/bin/env bash
# 在拋棄式的 GitHub macOS 主機上，把原型編成模擬器版並打開，再編一次實機版證明能編譯。不簽署、不安裝到手機。
# 用法：proto/ai/build-ios.sh <輸出目錄>
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
root="$(cd "$(dirname "$0")/../.." && pwd)" out="$1" id=com.pcedison.noteonce.ai
export EXPO_NO_TELEMETRY=1 EXPO_OFFLINE=1 CI=1
mkdir -p "$out"; stage="$RUNNER_TEMP/ai"
python3 -B "$root/proto/ai/stage.py" "$stage"; cd "$stage"
npm ci --ignore-scripts --no-audit --no-fund
./node_modules/.bin/expo prebuild --platform ios --no-install
cd ios; pod install; grep -q NoteMind Podfile.lock
workspace=$(find . -maxdepth 1 -name '*.xcworkspace' | head -1) scheme=''
scheme=$(basename "$workspace" .xcworkspace)
xcodebuild -workspace "$workspace" -scheme "$scheme" -configuration Release -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' \
  -derivedDataPath "$RUNNER_TEMP/sim" ARCHS="$(uname -m)" ONLY_ACTIVE_ARCH=YES CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build -quiet
app=$(find "$RUNNER_TEMP/sim/Build/Products/Release-iphonesimulator" -maxdepth 1 -name '*.app' | head -1)
test -s "$app/main.jsbundle"
test "$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")" = "$id"
device=$(xcrun simctl list devices available -j | python3 -c "
import json,sys
d=json.load(sys.stdin)['devices']
print([x['udid'] for k in sorted(d) if 'iOS' in k for x in d[k] if x['name'].startswith('iPhone')][-1])")
xcrun simctl boot "$device"; xcrun simctl bootstatus "$device" -b >/dev/null
xcrun simctl install "$device" "$app"
xcrun simctl launch "$device" "$id"; sleep 25
xcrun simctl io "$device" screenshot "$out/launch.png"
xcrun simctl spawn "$device" log show --last 3m --style compact --predicate 'eventMessage CONTAINS "noteonce-ai model state"' | tee "$out/state.txt"
grep -q 'noteonce-ai model state:' "$out/state.txt"
xcrun simctl spawn "$device" launchctl list | grep -q "$id"
echo "SIMULATOR OK"
xcodebuild -workspace "$workspace" -scheme "$scheme" -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' \
  -derivedDataPath "$RUNNER_TEMP/device" CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO build -quiet
app=$(find "$RUNNER_TEMP/device/Build/Products/Release-iphoneos" -maxdepth 1 -name '*.app' | head -1)
binary="$app/$(/usr/libexec/PlistBuddy -c 'Print CFBundleExecutable' "$app/Info.plist")"
test "$(lipo -archs "$binary")" = arm64
otool -L "$binary" | grep FoundationModels | tee "$out/link.txt"
echo "DEVICE COMPILE OK"
