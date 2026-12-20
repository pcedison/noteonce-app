#!/usr/bin/env bash
# Read only. No login, installation, provisioning, or deployment.
set -eu
cd "$(dirname "$0")/../R1-05/NoteOnce-Expo-R105"
command -v node >/dev/null || { echo 'Node.js missing'; exit 1; }
node --version
node source/generate.cjs --check
shasum -a 256 -c SHA256SUMS >/dev/null
node - <<'NODE'
const p=require('./app.json').expo
if(!p.ios.bundleIdentifier.startsWith('invalid.noteonce.lab.')||p.android.package!==p.ios.bundleIdentifier)
  throw Error('Expected isolated test IDs')
console.log('Isolated identifier:',p.android.package)
NODE
for exe in xcodebuild xcrun pod java adb emulator; do
 if command -v "$exe" >/dev/null; then echo "$exe available"; else echo "$exe unavailable"; fi
done
