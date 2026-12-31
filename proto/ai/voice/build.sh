#!/usr/bin/env bash
# 取得 TinyASR（Telegram 的離線語音辨識，Apache 2.0）固定的那一版，編成 iPhone 用的程式庫，連同中文模型放到輸出目錄。
# 只在 macOS 上跑。GitHub 主機和使用者的 Mac 用同一支。
# 用法：build.sh <輸出目錄> [ios|phone|host|android]。ios：iPhone 實機加模擬器；phone：只編 iPhone 實機；
# host：只編這台電腦用的版本，給測試用；android：Android 手機（arm64），可在 Linux 上跑。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)" out="$1" kind="${2:-ios}"
commit=c2e03f26442ab2e4b9e14c3919a85eede2f86d84
work="${TINYASR_WORK:-${RUNNER_TEMP:-${TMPDIR:-/tmp}}/tinyasr-src}"
rm -rf "$work" "$out"; mkdir -p "$work" "$out"
cd "$work"
git init -q .
git remote add origin https://github.com/dkaraush/tinyasr.git
git sparse-checkout set --no-cone /Cargo.toml /LICENSE /src/ /include/ /models/zh.tzf.gz /models/silero_vad.onnx.gz
git fetch -q --depth 1 --filter=blob:none origin "$commit"
git checkout -q FETCH_HEAD
test "$(git rev-parse HEAD)" = "$commit"
# 檔案內容要和記下來的一樣，不一樣就停。
shasum -a 256 -c "$here/files.sha256"
if test "$kind" = host; then
  cargo build -q --release --features c-api
  cp target/release/libtinyasr.a "$out/"
elif test "$kind" = android; then
  # arm64 給真手機，x86_64 給 GitHub 主機上的模擬器。只要靜態程式庫，不必有 Android 的連結器；連結留給 App 專案的 CMake。
  for pair in aarch64-linux-android:arm64-v8a x86_64-linux-android:x86_64; do
    rustup target add "${pair%%:*}" >/dev/null
    cargo rustc -q --release --lib --features c-api --target "${pair%%:*}" --crate-type staticlib
    mkdir -p "$out/${pair##*:}"
    cp "target/${pair%%:*}/release/libtinyasr.a" "$out/${pair##*:}/"
  done
elif test "$kind" = phone; then
  rustup target add aarch64-apple-ios >/dev/null
  IPHONEOS_DEPLOYMENT_TARGET=16.0 cargo build -q --release --features c-api --target aarch64-apple-ios
  xcodebuild -create-xcframework -library target/aarch64-apple-ios/release/libtinyasr.a -output "$out/TinyASR.xcframework" >/dev/null
else
  rustup target add aarch64-apple-ios aarch64-apple-ios-sim >/dev/null
  for t in aarch64-apple-ios aarch64-apple-ios-sim; do IPHONEOS_DEPLOYMENT_TARGET=16.0 cargo build -q --release --features c-api --target "$t"; done
  xcodebuild -create-xcframework -library target/aarch64-apple-ios/release/libtinyasr.a -library target/aarch64-apple-ios-sim/release/libtinyasr.a -output "$out/TinyASR.xcframework" >/dev/null
fi
cp include/tinyasr.h "$out/"
cp LICENSE "$out/TinyASR-LICENSE.txt"
gunzip -c models/zh.tzf.gz > "$out/zh.tzf"
gunzip -c models/silero_vad.onnx.gz > "$out/silero_vad.onnx"
echo "$commit" > "$out/TinyASR-commit.txt"
ls -l "$out"
