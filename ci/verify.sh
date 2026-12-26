#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p R1-05/out R1-05/work/r105/candidate
node --test R1-05/work/*.test.cjs R1-05/core/*.test.cjs
python3 R1-05/regression/process-check.test.py
python3 ci/native/local.test.py
python3 ci/identity.py
python3 ci/about.test.py
python3 R1-05/core/brand.py check
(
  cd R1-05/NoteOnce-Expo-R105
  sha256sum --check --quiet SHA256SUMS
  node source/generate.cjs --check
  bash -n Start-Mac.command
  bash qa/launcher.sh
  node --test qa/alerts.test.cjs qa/transfer.test.cjs
  python3 qa/shortcut.test.py
)
(cd R1-05/work && python3 build.py)
cmp R1-05/index.html R1-05/out/NoteOnce-R1-05.html
cmp R1-05/index.html R1-05/NoteOnce-Expo-R105/source/trial.html
git diff --exit-code -- R1-05
