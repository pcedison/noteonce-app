#!/usr/bin/env bash
# 用法：build.sh <輸出 apk>。只在 GitHub 的拋棄式主機執行，金鑰當場產生、用後即丟。
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)" out="$1" work="$(mktemp -d)"
tools=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 | sort -V | tail -1)
jar=$(find "$ANDROID_HOME/platforms" -name android.jar | grep -E 'android-3[6-9]' | sort -V | head -1)
"$tools/aapt2" compile --dir "$here/res" -o "$work/res.zip"
"$tools/aapt2" link -I "$jar" --manifest "$here/AndroidManifest.xml" -o "$work/raw.apk" "$work/res.zip"
javac --release 11 -cp "$jar" -d "$work/classes" "$here/Reader.java"
"$tools/d8" --lib "$jar" --min-api 34 --output "$work" $(find "$work/classes" -name '*.class')
(cd "$work" && zip -q raw.apk classes.dex)
"$tools/zipalign" -f 4 "$work/raw.apk" "$out"
keytool -genkeypair -keystore "$work/k.jks" -storepass throwaway -alias lab -keyalg RSA -keysize 2048 -validity 2 -dname 'CN=lab reader' >/dev/null 2>&1
"$tools/apksigner" sign --ks "$work/k.jks" --ks-pass pass:throwaway "$out"
rm -rf "$work"
