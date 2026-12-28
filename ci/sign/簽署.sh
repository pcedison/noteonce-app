#!/bin/bash
# 在你自己的 Mac 上簽署 NoteOnce 的 Android 上架包。密碼只在這台電腦輸入，不會傳出去。
# 用法：打開「終端機」，輸入 bash 和一個空格，把這個檔案拖進視窗，按 Enter。
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
input="$here/noteonce-1.1.0-1228-unsigned.aab"
output="$here/noteonce-1.1.0-1228-signed.aab"
keys="$HOME/NoteOnce-Keys"
key="$keys/noteonce-upload.jks"
name=noteonce-upload
# Java 會依電腦語言改變訊息。固定用英文，核對結果才讀得到。
english='-J-Duser.language=en -J-Duser.country=US'

# 找 Java。只找，不安裝。
java=''
for home in "${JAVA_HOME:-}" "$(/usr/libexec/java_home 2>/dev/null || true)" \
  "/Applications/Android Studio.app/Contents/jbr/Contents/Home" /opt/homebrew/opt/openjdk /usr/local/opt/openjdk; do
  if [ -n "$home" ] && [ -x "$home/bin/jarsigner" ] && "$home/bin/keytool" -help >/dev/null 2>&1; then java="$home/bin"; break; fi
done
if [ -z "$java" ]; then echo '這台電腦找不到 Java，所以沒有簽署，也沒有改動任何檔案。請把這句話告訴 Claude。'; exit 1; fi

(cd "$here" && grep unsigned.aab SHA256SUMS | shasum -a 256 -c -) || { echo '上架包和原本的不一樣，已停止。請重新下載。'; exit 1; }
if [ -e "$output" ]; then echo "已經有簽好的檔案：$output"; exit 1; fi

mkdir -p "$keys"; chmod 700 "$keys"
if [ -e "$key" ]; then
  echo '使用你之前建立的上傳金鑰。'
else
  echo '第一次使用，要建立上傳金鑰。請自己想一組至少 6 個字的密碼，輸入兩次。輸入時畫面不會顯示，這是正常的。'
  "$java/keytool" $english -genkeypair -keystore "$key" -storetype PKCS12 -alias "$name" -keyalg RSA -keysize 4096 -validity 10000 \
    -dname 'CN=NoteOnce Upload, O=Vibebrick LLC, C=US'
  chmod 600 "$key"
fi
echo '請再輸入一次金鑰密碼來簽署。'
if ! "$java/jarsigner" $english -keystore "$key" -sigalg SHA256withRSA -digestalg SHA-256 -signedjar "$here/signing.part" "$input" "$name" > "$here/signing.log"; then
  tail -2 "$here/signing.log"; echo '簽署沒有完成，多半是密碼不對。可以再執行一次。'; exit 1
fi
if ! "$java/jarsigner" $english -verify "$here/signing.part" | grep -q 'jar verified'; then echo '簽署後核對沒過，已停止。'; exit 1; fi
mv "$here/signing.part" "$output"
echo
echo "簽好了：$output"
echo "金鑰在：$key"
echo '請把金鑰檔備份到另一個安全的地方，密碼記在你的密碼管理工具。之後每次更新都要用同一把。'
