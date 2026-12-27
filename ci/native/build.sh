#!/usr/bin/env bash
# 由目前提交產生離線核心，建置可獨立執行的 Release 測試包。在拋棄式 CI 主機執行，本機只能經 local.py 建 iOS。
# 用法：ci/native/build.sh ios|android|store-android|store-ios <輸出目錄>
# store-* 建出實機架構的未簽署包，只證明能編譯並核對上架條件，不能安裝、也不送出。
set -euo pipefail
platform="$1" out="$2"
root="$(cd "$(dirname "$0")/../.." && pwd)"
test "${GITHUB_ACTIONS:-}" = true || { test "${NOTEONCE_LOCAL:-}" = 1 && { test "$platform" = ios || test "$platform" = store-ios; }; }
export EXPO_NO_TELEMETRY=1 EXPO_OFFLINE=1 CI=1
identity(){ node -p 'require(process.argv[1])[process.argv[2]]' "$root/R1-05/core/identity.json" "$1"; }
ios_id="$(identity bundleIdentifier)" android_id="$(identity package)"
stage="$RUNNER_TEMP/core"
store=''
case "$platform" in store-*) store=1 platform="${platform#store-}";; esac
if [ -n "$store" ] && [ "$platform" = ios ] && [ -d "$stage/ios" ]; then
  # 沿用同一次產生的專案，不重做安裝步驟。
  mkdir -p "$out"; cd "$stage/ios"
  workspace=$(find . -maxdepth 1 -name '*.xcworkspace' | head -1)
  xcodebuild -workspace "$workspace" -scheme "$(basename "$workspace" .xcworkspace)" -configuration Release -sdk iphoneos \
    -destination 'generic/platform=iOS' -derivedDataPath "$RUNNER_TEMP/build-device" CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO build -quiet
  app=$(find "$RUNNER_TEMP/build-device/Build/Products/Release-iphoneos" -maxdepth 1 -name '*.app' | head -1)
  test "$(lipo -archs "$app/$(/usr/libexec/PlistBuddy -c 'Print CFBundleExecutable' "$app/Info.plist")")" = arm64
  python3 "$root/ci/native/audit.py" app "$app" | tee "$out/audit-device.json"
  exit
fi
rm -rf "$stage" "$out"; mkdir -p "$out"
python3 "$root/R1-05/core_profile.py" "$stage"
cd "$stage"
node -e "
const e=require('./app.json').expo,a=require('node:assert/strict');
a.equal(e.ios.bundleIdentifier,process.argv[3]);a.equal(e.android.package,process.argv[4]);
require('node:fs').writeFileSync(process.argv[1],JSON.stringify({page:require('./src/r105.json').sha256,product:process.argv[2]}))" \
  "$out/source.json" "$(git -C "$root" rev-parse HEAD:R1-05)" "$ios_id" "$android_id"
npm ci --ignore-scripts --no-audit --no-fund
./node_modules/.bin/expo prebuild --platform "$platform" --no-install
if [ "$platform" = android ]; then
  cd android
  goal=:app:assembleRelease abis=x86_64
  [ -z "$store" ] || { goal=:app:bundleRelease abis=armeabi-v7a,arm64-v8a,x86_64; }
  args=("$goal" -PreactNativeArchitectures="$abis" --no-daemon --max-workers=2 -x lintVitalAnalyzeRelease -x lintVitalReportRelease -x lintVitalRelease)
  # 只對下載失敗重試，逐次拉長間隔。編譯錯誤直接失敗。
  for pause in 30 90 180 0; do
    if ./gradlew "${args[@]}" > "$RUNNER_TEMP/gradle.log" 2>&1; then break; fi
    tail -40 "$RUNNER_TEMP/gradle.log"
    [ "$pause" != 0 ] || exit 1
    grep -Eiq 'could not (resolve|get)|timed out|Connection reset|(HTTP|status code) (429|5[0-9]{2})' "$RUNNER_TEMP/gradle.log" || exit 1
    sleep "$pause"
  done
  tail -4 "$RUNNER_TEMP/gradle.log"
  if [ -n "$store" ]; then
    python3 "$root/ci/native/audit.py" aab "$(find app/build/outputs/bundle/release -name '*.aab' | head -1)" | tee "$out/audit-aab.json"
    exit
  fi
  apk=$(find app/build/outputs/apk/release -name '*.apk' | head -1)
  tools=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -1)
  # 金鑰當場產生、用後即丟，只供模擬器安裝。不使用範本的除錯金鑰。
  key="$RUNNER_TEMP/throwaway.jks"
  keytool -genkeypair -keystore "$key" -storepass throwaway -alias lab -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=noteonce emulator lab' >/dev/null 2>&1
  "$tools/zipalign" -f -P 16 4 "$apk" "$out/app.apk"
  "$tools/apksigner" sign --ks "$key" --ks-pass pass:throwaway "$out/app.apk"
  rm -f "$key" "$out/app.apk.idsig"
  unzip -l "$out/app.apk" | grep -q assets/index.android.bundle
  "$tools/aapt2" dump badging "$out/app.apk" > "$RUNNER_TEMP/badging.txt"
  grep -qF "package: name='$android_id'" "$RUNNER_TEMP/badging.txt"
  if grep -q application-debuggable "$RUNNER_TEMP/badging.txt"; then echo 'Release package is debuggable'; exit 1; fi
  python3 "$root/ci/native/audit.py" apk "$out/app.apk" | tee "$out/audit.json"
else
  cd ios
  pod install
  workspace=$(find . -maxdepth 1 -name '*.xcworkspace' | head -1)
  scheme=$(basename "$workspace" .xcworkspace)
  xcodebuild -workspace "$workspace" -scheme "$scheme" -configuration Release -sdk iphonesimulator \
    -destination 'generic/platform=iOS Simulator' -derivedDataPath "$RUNNER_TEMP/build" \
    ARCHS="$(uname -m)" ONLY_ACTIVE_ARCH=YES CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build -quiet
  app=$(find "$RUNNER_TEMP/build/Build/Products/Release-iphonesimulator" -maxdepth 1 -name '*.app' | head -1)
  test -s "$app/main.jsbundle"
  test "$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")" = "$ios_id"
  cat > "$RUNNER_TEMP/sim.entitlements" <<PLIST
<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict>
<key>application-identifier</key><string>ABCDE12345.$ios_id</string><key>com.apple.developer.team-identifier</key><string>ABCDE12345</string>
<key>com.apple.developer.usernotifications.time-sensitive</key><true/><key>get-task-allow</key><true/></dict></plist>
PLIST
  codesign -d --entitlements - --xml "$app" 2>&1 | head -c 900; echo
  otool -s __TEXT __entitlements "$app/$(/usr/libexec/PlistBuddy -c 'Print CFBundleExecutable' "$app/Info.plist")" | head -4
  codesign --force --deep --sign - --entitlements "$RUNNER_TEMP/sim.entitlements" "$app"
  codesign -d --entitlements - --xml "$app" 2>&1 | head -c 1200; echo
  ditto "$app" "$out/NoteOnce.app"
  python3 "$root/ci/native/audit.py" app "$out/NoteOnce.app" | tee "$out/audit.json"
fi
