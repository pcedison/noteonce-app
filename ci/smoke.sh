#!/usr/bin/env bash
# Instrument only the ephemeral runner copy. Prove WebView ready and module
# registration on two separate launches. No question, test record or real data.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "$GITHUB_REPOSITORY" = pcedison/noteonce-app
id=invalid.noteonce.lab.r110
log="$RUNNER_TEMP/metro.log"
cp App.js "$RUNNER_TEMP/App.orig"
trap 'cp "$RUNNER_TEMP/App.orig" App.js; tail -40 "$log" || true' EXIT
node <<'JS'
const fs=require('fs'),a=require('assert/strict')
a.equal(require('./app.json').expo.ios.bundleIdentifier,'invalid.noteonce.lab.r110')
let src=fs.readFileSync('App.js','utf8')
let needle='if(!check(r))return;'
a.equal(src.split(needle).length,2)
fs.writeFileSync('App.js',src.replace(needle,needle+`
     const moduleProbe=requireOptionalNativeModule('NoteQuery');
     if(typeof moduleProbe?.status==='function' && typeof moduleProbe?.parse==='function')
       readCapability(()=>moduleProbe).then(s=>new File(Paths.document,'ready.txt').write('ready-'+s));
`))
JS
EXPO_OFFLINE=1 ./node_modules/.bin/expo start --localhost --port 8081 > "$log" 2>&1 &
for i in {1..60}; do
  if curl -fsS http://127.0.0.1:8081/status 2>/dev/null | grep -q running; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:8081/status | grep -q running
if [[ "$RUNNER_OS" == macOS ]]; then
  sim=$(xcrun simctl list devices available -j | python3 -c 'import json,sys; print(next(x["udid"] for k,v in json.load(sys.stdin)["devices"].items() if "iOS" in k for x in v if x["name"].startswith("iPhone")))')
  xcrun simctl bootstatus "$sim" -b
  app=$(find "$RUNNER_TEMP/build/Build/Products/Debug-iphonesimulator" -maxdepth 1 -name '*.app' -print -quit)
  xcrun simctl install "$sim" "$app"
  proof="$(xcrun simctl get_app_container "$sim" "$id" data)/Documents/ready.txt"
  start_app(){ xcrun simctl launch --terminate-running-process "$sim" "$id"; }
  read_proof(){ cat "$proof"; }
  clear_proof(){ rm -f "$proof"; }
else
  export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
  image='system-images;android-35;google_apis;x86_64'
  sdkmanager 'emulator' "$image"
  echo no | avdmanager create avd -n once -k "$image"
  emulator @once -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader_indirect > "$RUNNER_TEMP/emulator.log" 2>&1 &
  timeout 300 adb wait-for-device
  for i in {1..100}; do
    if adb shell getprop sys.boot_completed | grep -q 1; then break; fi
    sleep 3
  done
  adb reverse tcp:8081 tcp:8081
  adb install android/app/build/outputs/apk/debug/app-debug.apk
  start_app(){ adb shell am force-stop "$id"; adb shell am start -W -n "$id/.MainActivity"; }
  read_proof(){ adb exec-out run-as "$id" cat files/ready.txt; }
  clear_proof(){ adb shell run-as "$id" rm -f files/ready.txt; }
fi
for n in 1 2; do
  clear_proof
  start_app
  for i in {1..60}; do
    result=$(read_proof 2>/dev/null || true)
    if [[ "$result" =~ ^ready-(notReady|unsupported|apple|nano|language)$ ]]; then break; fi
    sleep 3
  done
  [[ "$result" =~ ^ready-(notReady|unsupported|apple|nano|language)$ ]]
  echo "Launch $n, WebView ready, module registered, status $result"
done
