#!/bin/bash
# 不裝到手機，先看這台 Mac 的內建 AI 答得怎樣。題目和記事都是虛構的，不連網。
set -u
cd -P -- "$(dirname -- "$0")" || exit 1
stop(){ printf '\n%s\n' "$1"; printf '按 Return 結束。\n'; read -r _ || :; exit 1; }
major=$(sw_vers -productVersion | cut -d. -f1)
[ "$major" -ge 26 ] || stop "這台 Mac 是 macOS $(sw_vers -productVersion)，需要 26 以上才有內建 AI 可以測。可以跳過這步，直接用 iPhone 考。"
command -v swiftc >/dev/null || stop '找不到 Swift。請先安裝 Xcode 並打開一次。'
tool=$(mktemp -d)
printf '\n準備中…\n'
swiftc -O -swift-version 5 exam/Mind.swift exam/main.swift -o "$tool/exam" 2> exam/build.log || { tail -8 exam/build.log; stop '準備失敗。請把 exam 裡的 build.log 傳給 Claude。'; }
"$tool/exam" exam/engine exam/bank 考試結果-Mac.json all
code=$?
[ "$code" = 2 ] && stop '請到 系統設定 → Apple Intelligence 與 Siri，把 Apple Intelligence 打開，等它下載完再跑一次。'
[ "$code" = 0 ] || stop '考到一半停了。請把上面的字傳給 Claude。'
printf '\n考完了。把同資料夾的「考試結果-Mac.json」傳給 Claude。\n按 Return 關閉。\n'; read -r _ || :
