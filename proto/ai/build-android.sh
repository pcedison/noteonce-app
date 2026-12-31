#!/usr/bin/env bash
# 把內建 AI 原型建成一個可以裝到 Android 手機上試的 APK（arm64，另含模擬器用的 x86_64）。只在 GitHub 主機上跑。
# 用法：build-android.sh <輸出目錄>。NOTE_VOICE_KIT_ANDROID 指向 voice/build.sh android 的輸出。
# 簽署用當場產生、用後即丟的金鑰，和上架用的金鑰無關，也不是範本的除錯金鑰。每次建出來的簽章都不同，
# 所以裝新的一版之前要先移除舊的。
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
out="$1"
root="$(cd "$(dirname "$0")/../.." && pwd)"
export EXPO_NO_TELEMETRY=1 EXPO_OFFLINE=1 CI=1
stage="$RUNNER_TEMP/ai-android"
rm -rf "$stage" "$out"; mkdir -p "$out"
python3 -B "$root/proto/ai/stage.py" "$stage"
cd "$stage"
npm ci --ignore-scripts --no-audit --no-fund
./node_modules/.bin/expo prebuild --platform android --no-install
cd android
args=(:app:assembleRelease -PreactNativeArchitectures=arm64-v8a,x86_64 --no-daemon --max-workers=2 -x lintVitalAnalyzeRelease -x lintVitalReportRelease -x lintVitalRelease)
for pause in 30 90 0; do
  if ./gradlew "${args[@]}" > "$RUNNER_TEMP/gradle.log" 2>&1; then break; fi
  grep -E "^e: |error:|FAILED|What went wrong" -A6 "$RUNNER_TEMP/gradle.log" | head -80 || true
  tail -30 "$RUNNER_TEMP/gradle.log"
  [ "$pause" != 0 ] || exit 1
  grep -Eiq 'could not (resolve|get)|timed out|Connection reset|(HTTP|status code) (429|5[0-9]{2})' "$RUNNER_TEMP/gradle.log" || exit 1
  sleep "$pause"
done
tail -3 "$RUNNER_TEMP/gradle.log"
apk=$(find app/build/outputs/apk/release -name '*.apk' | head -1)
tools=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -1)
key="$RUNNER_TEMP/throwaway.jks" pass="$(openssl rand -hex 16)"
keytool -genkeypair -keystore "$key" -storepass "$pass" -alias trial -keyalg RSA -keysize 2048 -validity 30 -dname 'CN=noteonce AI prototype trial' >/dev/null 2>&1
"$tools/zipalign" -f -P 16 4 "$apk" "$out/noteonce-ai-prototype.apk"
"$tools/apksigner" sign --ks "$key" --ks-pass "pass:$pass" "$out/noteonce-ai-prototype.apk"
rm -f "$key" "$out/noteonce-ai-prototype.apk.idsig"
"$tools/apksigner" verify "$out/noteonce-ai-prototype.apk"
"$tools/aapt2" dump badging "$out/noteonce-ai-prototype.apk" > "$out/badging.txt"
grep -qF "package: name='com.pcedison.noteonce.ai'" "$out/badging.txt"
if grep -q application-debuggable "$out/badging.txt"; then echo 'Release package is debuggable'; exit 1; fi
grep -E "^package:|uses-permission|native-code|sdkVersion|application-label:" "$out/badging.txt"
unzip -l "$out/noteonce-ai-prototype.apk" > "$out/files.txt"
grep -q 'assets/index.android.bundle' "$out/files.txt"
grep -q 'lib/arm64-v8a/libnotevoice.so' "$out/files.txt"
grep -q 'lib/x86_64/libnotevoice.so' "$out/files.txt"
grep -q 'assets/zh.tzf' "$out/files.txt"
grep -q 'assets/silero_vad.onnx' "$out/files.txt"
# 沒有網路權限：語音和記事都離不開手機。
if grep -q "android.permission.INTERNET" "$out/badging.txt"; then echo 'The prototype must not ask for network access'; exit 1; fi
ls -l "$out/noteonce-ai-prototype.apk"
shasum -a 256 "$out/noteonce-ai-prototype.apk" | tee "$out/sha256.txt"
echo 'ANDROID PACKAGE OK'
