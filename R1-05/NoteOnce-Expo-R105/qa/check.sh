#!/bin/bash
# Local Expo bundle export and role-limited mocks, never launch a server.
set -euo pipefail
cd "$(dirname "$0")/.."
export CI=1 EXPO_NO_TELEMETRY=1 EXPO_OFFLINE=1
unset NO_COLOR
mkdir -p evidence
node source/generate.cjs --check > evidence/html.log
bash -n Start-Mac.command
bash qa/launcher.sh > evidence/launcher.log
npm test > evidence/tests.log 2>&1
{
 node --version
 npm --version
 node - <<'JS'
const p=require('./package.json'),lock=require('./package-lock.json');
const native=require('./node_modules/expo/bundledNativeModules.json');
const assert=require('assert').strict;
assert.equal(lock.name,p.name);
assert.equal(lock.version,p.version);
assert.deepEqual(lock.packages[''].dependencies,p.dependencies);
assert.deepEqual(lock.packages[''].devDependencies,p.devDependencies);
for(const [key,expected] of Object.entries({...p.dependencies,...p.devDependencies})) {
 const actual=require('./node_modules/'+key+'/package.json').version;
 assert.equal(actual,expected,key);
 assert.equal(lock.packages['node_modules/'+key].version,expected,key);
 if(key!=='expo'&&key in p.dependencies)assert.ok(require('semver').satisfies(actual,native[key]),key);
 console.log(key,actual,native[key]||'project lock')
}
JS
 ./node_modules/.bin/expo install --check
} >evidence/versions.log 2>&1
out="$(mktemp -d)"
if [ -n "${CHROMIUM:-}" ]; then
 python3 qa/browser.py "$CHROMIUM" >evidence/browser.log 2>&1 &
 view_id=$!
 python3 qa/device.py "$CHROMIUM" >evidence/device.log 2>&1 &
 device_id=$!
 python3 qa/rapid.py "$CHROMIUM" >evidence/rapid.log 2>&1 &
 rapid_id=$!
fi
./node_modules/.bin/expo export --platform all --max-workers 2 --output-dir "$out/export" >evidence/export.log 2>&1
(cd "$out/export" && test -f metadata.json && shasum -a 256 _expo/static/js/ios/*.hbc _expo/static/js/android/*.hbc) >evidence/bundles.log
cp "$out/export/metadata.json" evidence/metadata.json
echo "Local export directory: $out/export"
if [ -n "${CHROMIUM:-}" ]; then
 rc=0
 for pid in "$view_id" "$device_id" "$rapid_id"; do
   wait "$pid" || rc=1
 done
 if [ "$rc" != 0 ]; then
   echo 'A browser suite failed. See evidence/{browser,device,rapid}.log.' >&2
   exit 1
 fi
else
 echo 'SKIP browser and device bridge: CHROMIUM not set.'
fi
echo "R1-05 QA complete"
