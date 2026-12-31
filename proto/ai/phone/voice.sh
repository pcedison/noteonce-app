#!/bin/bash
# 語音試用用的 TinyASR（Telegram 的離線語音辨識，Apache 2.0）。
# 下載固定的那一版原始碼和中文模型，檢查內容和記下來的一樣，再編成 iPhone 用的程式庫，放進 App 專案。
# 編譯工具（Rust）只裝在這個資料夾的 voice/rust 裡，不改電腦上其他地方的設定，編完就刪。用法：voice.sh <app 資料夾>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)" app="$1"
ios="$app/modules/mind/ios"
test -d "$ios"
test ! -e "$ios/TinyASR.xcframework"
export RUSTUP_HOME="$here/voice/rust/rustup" CARGO_HOME="$here/voice/rust/cargo" RUSTUP_INIT_SKIP_PATH_CHECK=yes
export PATH="$CARGO_HOME/bin:$PATH" TINYASR_WORK="$here/voice/src"
if ! test -x "$CARGO_HOME/bin/cargo"; then
  curl --proto '=https' --tlsv1.2 -fsS https://sh.rustup.rs -o "$here/voice/rustup-init.sh"
  sh "$here/voice/rustup-init.sh" -y --no-modify-path --profile minimal --default-toolchain stable -t aarch64-apple-ios
fi
test "$(command -v cargo)" = "$CARGO_HOME/bin/cargo"
bash "$here/voice/build.sh" "$here/voice/kit" phone
cp -R "$here/voice/kit/TinyASR.xcframework" "$ios/"
for f in tinyasr.h zh.tzf silero_vad.onnx TinyASR-LICENSE.txt TinyASR-commit.txt; do cp "$here/voice/kit/$f" "$ios/"; done
# 編譯工具和原始碼用完就刪，省下約 1 GB。
rm -rf "$here/voice/rust" "$here/voice/src" "$here/voice/kit" "$here/voice/rustup-init.sh"
echo 'TinyASR ready'
