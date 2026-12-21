#!/usr/bin/env bash
# Instrument only the ephemeral runner copy. Prove WebView ready and module
# registration on two separate launches. Synthetic questions only, no notes or user data.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "$GITHUB_REPOSITORY" = pcedison/noteonce-app
id=invalid.noteonce.lab.r110
log="$RUNNER_TEMP/metro.log"
model_log="$RUNNER_TEMP/notequery-diagnostics.log"
model_log_pid=''
cleanup() {
  local exit_status=$?
  local child_pid
  trap - EXIT
  if [[ -n "$model_log_pid" ]]; then
    # Check this shell's live children before signalling the captured PID.
    for child_pid in $(jobs -pr); do
      if [[ "$child_pid" == "$model_log_pid" ]]; then
        kill "$model_log_pid" 2>/dev/null || true
        break
      fi
    done
    wait "$model_log_pid" 2>/dev/null || true
  fi
  cp "$RUNNER_TEMP/App.orig" App.js || true
  if [[ -n "$model_log_pid" && -f "$model_log" ]]; then
    grep -F 'NoteQueryDiagnostic' "$model_log" || true
  fi
  tail -40 "$log" || true
  exit "$exit_status"
}
start_model_log() {
  xcrun simctl spawn "$sim" log stream --style compact --level debug \
    --predicate 'subsystem == "invalid.noteonce.lab.r110" AND category == "FoundationModels"' \
    > "$model_log" 2>/dev/null &
  model_log_pid=$!
}
cp App.js "$RUNNER_TEMP/App.orig"
trap cleanup EXIT
node <<'JS'
const fs=require('fs'),a=require('assert/strict')
a.equal(require('./app.json').expo.ios.bundleIdentifier,'invalid.noteonce.lab.r110')
let src=fs.readFileSync('App.js','utf8')
let needle='if(!check(r))return;'
a.equal(src.split(needle).length,2)
fs.writeFileSync('App.js',src.replace(needle,needle+`
     const moduleProbe=requireOptionalNativeModule('NoteQuery');
     if(typeof moduleProbe?.status==='function' && typeof moduleProbe?.parse==='function')
       readCapability(()=>moduleProbe).then(async s=>{
         const proof=new File(Paths.document,'ready.txt');
         if(s!=='apple' && s!=='nano'){proof.write('ready-'+s);return}
         const samples=[['上個月買燕麥奶一共花了多少錢？','buy','燕麥奶'],['下一次牙醫預約是幾點？','visit','牙醫'],['幫我查雨傘的記事','text','雨傘']];
         const results=[];
         let reason='timeout'
         const observed={async parse(input){
           reason='timeout'
           try{
             const text=await moduleProbe.parse(input)
             reason=/^SIMERROR[A-Za-z0-9]+$/.test(text)?text:text?'format':'empty'
             return text
           }catch(e){
             reason='native'
             throw e
           }
         }}
         const port=queryPort(()=>observed,(_,raw)=>{
           const [,intent,topic]=samples[results.length],plan=raw&&JSON.parse(raw);
           results.push(!plan?reason:plan.intent===intent&&plan.topic===topic?'ok':'mismatch');
         });
         for(const [question] of samples)await port({event:'queryPlan',key:'1'.repeat(36),v:2,question});
         proof.write('ready-'+s+'-'+results.join('-'));
       });
`))
JS
EXPO_OFFLINE=1 ./node_modules/.bin/expo start --localhost --port 8081 > "$log" 2>&1 &
for i in {1..60}; do
  if curl -fsS http://127.0.0.1:8081/status 2>/dev/null | grep -q running; then break; fi
  sleep 1
done
curl -fsS http://127.0.0.1:8081/status | grep -q running
if [[ "$RUNNER_OS" == macOS ]]; then
  xcrun simctl list devices -j > "$RUNNER_TEMP/sim-devices.json"
  xcrun simctl list runtimes -j > "$RUNNER_TEMP/sim-runtimes.json"
  selection="$RUNNER_TEMP/noteonce-selected-udid"
  rm -f "$selection"
  python3 ../../ci/select-simulator.py \
    --devices "$RUNNER_TEMP/sim-devices.json" --runtimes "$RUNNER_TEMP/sim-runtimes.json" \
    --sdk-version "$(xcrun --sdk iphonesimulator --show-sdk-version)" \
    --os-version "$(sw_vers -productVersion)" --selection-output "$selection"
  sim=$(cat "$selection")
  xcrun simctl bootstatus "$sim" -b
  start_model_log
  app=$(find "$RUNNER_TEMP/build/Build/Products/Debug-iphonesimulator" -maxdepth 1 -name '*.app' -print -quit)
  xcrun simctl install "$sim" "$app"
  proof="$(xcrun simctl get_app_container "$sim" "$id" data)/Documents/ready.txt"
  start_app(){ xcrun simctl launch --terminate-running-process "$sim" "$id"; }
  read_proof(){ cat "$proof"; }
  clear_proof(){ rm -f "$proof"; }
else
  if [[ ! -r /dev/kvm || ! -w /dev/kvm ]]; then
    echo 'Android emulator requires a compatible runner with KVM access'; exit 1
  fi
  export PATH="$ANDROID_HOME/emulator:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
  image='system-images;android-35;google_apis;x86_64'
  sdkmanager 'emulator' "$image"
  echo no | avdmanager create avd -n once -k "$image"
  emulator @once -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader_indirect > "$RUNNER_TEMP/emulator.log" 2>&1 &
  timeout 300 adb wait-for-device || { tail -40 "$RUNNER_TEMP/emulator.log"; exit 1; }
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
checks=0
for n in 1 2; do
  clear_proof
  start_app
  for i in {1..120}; do
    result=$(read_proof 2>/dev/null || true)
    if [[ "$result" =~ ^ready-(notReady|unsupported|language|(apple|nano)(-(ok|SIMERROR[A-Za-z0-9]+|native|format|empty|timeout|mismatch)){3})$ ]]; then break; fi
    sleep 3
  done
  [[ "$result" =~ ^ready-(notReady|unsupported|language|(apple|nano)(-(ok|SIMERROR[A-Za-z0-9]+|native|format|empty|timeout|mismatch)){3})$ ]]
  if [[ "$result" == *-ok-ok-ok ]]; then checks=$((checks+1)); fi
  echo "Launch $n, WebView ready, module registered, status $result"
done
if [[ "$RUNNER_OS" == macOS && "$checks" -ne 2 ]]; then
  echo 'Traditional Chinese model validation incomplete'; exit 1
fi
