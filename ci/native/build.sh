#!/usr/bin/env bash
# 由目前提交產生離線核心，建置可獨立執行的 Release 測試包。只在拋棄式 CI 主機執行。
# 用法：ci/native/build.sh ios|android <輸出目錄>
set -euo pipefail
platform="$1" out="$2"
root="$(cd "$(dirname "$0")/../.." && pwd)"
test "${GITHUB_ACTIONS:-}" = true
export EXPO_NO_TELEMETRY=1 EXPO_OFFLINE=1 CI=1
stage="$RUNNER_TEMP/core"
rm -rf "$stage" "$out"; mkdir -p "$out"
python3 "$root/R1-05/core_profile.py" "$stage"
cd "$stage"
node -e "
const e=require('./app.json').expo,a=require('node:assert/strict');
a.equal(e.ios.bundleIdentifier,'invalid.noteonce.lab.r110');a.equal(e.android.package,'invalid.noteonce.lab.r110');
require('node:fs').writeFileSync(process.argv[1],JSON.stringify({page:require('./src/r105.json').sha256}))" "$out/source.json"
npm ci --ignore-scripts --no-audit --no-fund
./node_modules/.bin/expo prebuild --platform "$platform" --no-install
if [ "$platform" = android ]; then
  cd android
  args=(:app:assembleRelease -PreactNativeArchitectures=x86_64 --no-daemon --max-workers=2 -x lintVitalAnalyzeRelease -x lintVitalReportRelease -x lintVitalRelease)
  if ! ./gradlew "${args[@]}" 2>&1 | tee "$RUNNER_TEMP/gradle.log" | tail -40; then
    # 只對下載失敗重試一次。編譯錯誤直接失敗。
    grep -Eq 'could not resolve|Read timed out|Connection reset|HTTP (429|5[0-9]{2})|status code (429|5[0-9]{2})' "$RUNNER_TEMP/gradle.log" || exit 1
    sleep 20; ./gradlew "${args[@]}" 2>&1 | tail -40
  fi
  apk=$(find app/build/outputs/apk/release -name '*.apk' | head -1)
  tools=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -1)
  # 金鑰當場產生、用後即丟，只供模擬器安裝。不使用範本的除錯金鑰。
  key="$RUNNER_TEMP/throwaway.jks"
  keytool -genkeypair -keystore "$key" -storepass throwaway -alias lab -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=noteonce emulator lab' >/dev/null 2>&1
  "$tools/zipalign" -f -p 4 "$apk" "$out/app.apk"
  "$tools/apksigner" sign --ks "$key" --ks-pass pass:throwaway "$out/app.apk"
  rm -f "$key" "$out/app.apk.idsig"
  unzip -l "$out/app.apk" | grep -q assets/index.android.bundle
  "$tools/aapt2" dump badging "$out/app.apk" > "$RUNNER_TEMP/badging.txt"
  grep -q "package: name='invalid.noteonce.lab.r110'" "$RUNNER_TEMP/badging.txt"
  if grep -q application-debuggable "$RUNNER_TEMP/badging.txt"; then echo 'Release package is debuggable'; exit 1; fi
else
  cd ios
  pod install
  workspace=$(find . -maxdepth 1 -name '*.xcworkspace' | head -1)
  scheme=$(basename "$workspace" .xcworkspace)
  xcodebuild -workspace "$workspace" -scheme "$scheme" -configuration Release -sdk iphonesimulator \
    -destination 'generic/platform=iOS Simulator' -derivedDataPath "$RUNNER_TEMP/build" \
    ARCHS=arm64 ONLY_ACTIVE_ARCH=YES CODE_SIGN_IDENTITY=- CODE_SIGNING_REQUIRED=NO build -quiet
  app=$(find "$RUNNER_TEMP/build/Build/Products/Release-iphonesimulator" -maxdepth 1 -name '*.app' | head -1)
  test -s "$app/main.jsbundle"
  test "$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$app/Info.plist")" = invalid.noteonce.lab.r110
  ditto "$app" "$out/NoteOnce.app"
fi
