#!/usr/bin/env bash
# 在 Mac 上用系統的國語語音唸十句，交給真的 TinyASR 模型轉成文字，看日期時間有沒有聽對。
# 這是電腦合成的語音，只能證明程式庫和模型接得起來，不能代表真人說話的準確度。用法：spoken.sh <全新資料夾>
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)" out="$1"
mkdir -p "$out"
bash "$here/build.sh" "$out/kit" host
cc -O2 -I"$out/kit" "$here/spoken.c" "$out/kit/libtinyasr.a" -o "$out/spoken"
voice=$(say -v '?' | awk '$2=="zh_TW"{print $1; exit}')
if test -z "$voice"; then
  say -v '?' | grep -i 'zh_' || true
  echo 'SPOKEN NOT TESTED: 這台電腦沒有國語（台灣）的系統語音'
  exit 0
fi
echo "voice: $voice"
i=0
while IFS= read -r line; do
  test -n "$line" || continue
  i=$((i + 1))
  say -v "$voice" -o "$out/$i.aiff" "$line"
  afconvert -f WAVE -d LEF32@16000 -c 1 "$out/$i.aiff" "$out/$i.wav"
  /usr/bin/time -p "$out/spoken" "$out/kit/zh.tzf" "$out/kit/silero_vad.onnx" zh-Hant "$out/$i.wav" > "$out/$i.json" 2> "$out/$i.time" || { cat "$out/$i.time"; exit 1; }
done < "$here/spoken.txt"
# Android 用的那一小段接合程式，在這台電腦的 Java 上跑同樣十句，輸出要一字不差。
if command -v javac >/dev/null; then
  java_home="${JAVA_HOME:-$(/usr/libexec/java_home)}"
  cc -O2 -shared -fPIC -I"$java_home/include" -I"$java_home/include/darwin" -I"$out/kit" "$here/../android/cpp/voice_jni.c" "$out/kit/libtinyasr.a" -o "$out/libnotevoice.dylib"
  mkdir -p "$out/classes"
  javac -d "$out/classes" "$here/../android/test/expo/modules/notemind/Voice.java" "$here/../android/test/Spoken.java"
  for n in $(seq 1 "$i"); do
    java -Djava.library.path="$out" -cp "$out/classes" Spoken "$out/kit/zh.tzf" "$out/kit/silero_vad.onnx" zh-Hant "$out/$n.wav" > "$out/$n.jni.json"
    cmp "$out/$n.json" "$out/$n.jni.json"
  done
  echo "ANDROID BRIDGE: 十句的輸出和直接呼叫一字不差"
else
  echo 'ANDROID BRIDGE NOT TESTED: 這台電腦沒有 Java'
fi
grep -h real "$out"/*.time | sort -k2 -n | sed -n '5p' | sed 's/^/median /'
node "$here/spoken.cjs" "$here/spoken.txt" "$out"
