#!/bin/bash
# noteonce AI 原型。另一個 App，不會動到 noteonce 或「noteonce 測試」。
set -u
cd -P -- "$(dirname -- "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
stop(){ printf '\n%s\n' "$1"; printf '按 Return 結束。\n'; read -r _ || :; exit 1; }
printf '\nnoteonce AI 原型：準備 iPhone 專案\n\n'
[ -f app/package-lock.json ] && [ -f prepare.sh ] && [ -f voice.sh ] && [ -f voice/build.sh ] || stop '檔案不完整，請重新解壓縮整個資料夾。'
xcodebuild -version >/dev/null 2>&1 || stop '找不到 Xcode。請先從 App Store 安裝 Xcode，打開一次並同意條款。'
xcodebuild -version | head -1
major=$(xcodebuild -version | awk 'NR==1{split($2,a,".");print a[1]}')
[ "$major" -ge 26 ] || stop '需要 Xcode 26 以上，才認得手機的內建 AI。'
[ "$major" -ge 27 ] || printf '提醒：你的 iPhone 是 iOS 27，Xcode 26 可能裝不進去。裝不進去時請先更新 Xcode。\n'
command -v node >/dev/null || stop '找不到 Node.js。請到 https://nodejs.org 安裝 LTS 版後重開。'
command -v pod >/dev/null || stop '找不到 CocoaPods。請把這句話貼給 Claude，會告訴你怎麼裝。'
free=$(df -g . | awk 'NR==2{print $4}')
[ "$free" -ge 15 ] || stop "可用空間只剩 ${free} GB，需要 15 GB。先清出空間再跑。"
if [ ! -d app/ios ]; then
  if [ ! -e app/modules/mind/ios/TinyASR.xcframework ]; then
    printf '\n準備語音辨識 TinyASR：下載約 300 MB、暫時用掉約 1 GB，大約 5 分鐘。編譯工具只放在這個資料夾，用完就刪。\n'
    if ! /bin/bash voice.sh app > voice.log 2>&1; then
      tail -5 voice.log
      ( cd app/modules/mind/ios && rm -rf TinyASR.xcframework tinyasr.h zh.tzf silero_vad.onnx TinyASR-LICENSE.txt TinyASR-commit.txt )
      printf '\nTinyASR 沒有準備成功。其他功能不受影響，語音試用只會有 Apple 內建那一邊。可以把 voice.log 傳給 Claude。\n'
    fi
  fi
  printf '\n安裝套件並產生專案，大約 5 到 10 分鐘，請不要關掉視窗。\n'
  /bin/bash prepare.sh app > prepare.log 2>&1 || { tail -20 prepare.log; stop '準備失敗。請把同資料夾的 prepare.log 傳給 Claude。'; }
fi
workspace=$(find app/ios -maxdepth 1 -name '*.xcworkspace' | head -1)
[ -n "$workspace" ] || stop '沒有產生 Xcode 專案。請把 prepare.log 傳給 Claude。'
open "$workspace"
cat <<'T'

準備好了，Xcode 正在打開。接下來 5 步：

1. 用線把 iPhone 接到 Mac，手機跳出「信任這部電腦」時按信任。
2. Xcode 左邊點最上面的藍色圖示，中間選 Signing & Capabilities，Team 選你的 Apple 帳號。
3. Xcode 上方中間的裝置選你的 iPhone。
4. 按左上角的三角形（執行），第一次要編譯十幾分鐘。
5. 手機說「不受信任的開發者」時，到 設定 → 一般 → VPN 與裝置管理，信任你的帳號，再打開 noteonce AI。

這個測試版 7 天後會打不開，再按一次三角形就能續用。
T
printf '\n按 Return 關閉這個視窗。\n'; read -r _ || :
