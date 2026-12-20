#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../R1-05"
mkdir -p out work/r105/candidate
(cd work && python3 build.py)
cp out/NoteOnce-R1-05.html index.html
cd NoteOnce-Expo-R105
node source/generate.cjs
git ls-files -z | grep -zv '^SHA256SUMS$' | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS
