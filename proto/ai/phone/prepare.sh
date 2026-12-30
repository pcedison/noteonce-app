#!/bin/bash
# 裝套件、產生 iPhone 專案。GitHub 主機與使用者的 Mac 跑同一份。用法：prepare.sh <app 資料夾>
set -euo pipefail
cd "$1"
export EXPO_NO_TELEMETRY=1 CI=1
npm ci --ignore-scripts --no-audit --no-fund
./node_modules/.bin/expo prebuild --platform ios --no-install
cd ios
pod install
grep -q NoteMind Podfile.lock
# 從 Xcode 按執行時直接裝完整版，不用再開開發伺服器。
scheme=$(find . -maxdepth 4 -name '*.xcscheme' -path '*xcshareddata*' -not -path './Pods/*' | head -1)
test -n "$scheme"
/usr/bin/python3 - "$scheme" <<'PY'
import re, sys
path = sys.argv[1]
text = open(path).read()
new, n = re.subn(r'(<LaunchAction\s+buildConfiguration = )"Debug"', r'\1"Release"', text)
assert n == 1, n
open(path, 'w').write(new)
PY
