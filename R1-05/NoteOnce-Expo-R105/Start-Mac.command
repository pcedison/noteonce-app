#!/bin/bash
# noteonce v1.1.0-dev.1 • Compatible with the macOS system Bash. No global installs or publishing.
set -u
unset CDPATH
cd -P -- "$(dirname -- "$0")" || exit 1
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
export EXPO_NO_TELEMETRY=1
unset EXPO_PACKAGER_PROXY_URL REACT_NATIVE_PACKAGER_HOSTNAME

noteonce_stop() {
  printf '\n%s\n' "$1" >&2
  if [ -t 0 ]; then
    printf '按 Return 結束。\n' >&2
    IFS= read -r unused || :
  fi
  exit 1
}

printf '\n🌿  noteonce  ·  v1.1.0-dev.1 實機驗收  ·  Expo Go\n'
printf '請用自己的可信任 Wi-Fi，Mac 與兩支手機連同一個網路。只輸入虛構記事。\n\n'
[ -f package.json ] && [ -f package-lock.json ] && [ -f index.js ] ||
  noteonce_stop '找不到完整專案。請先將整份 ZIP 解壓縮，再從資料夾內執行這個檔案。'
[ ! -L node_modules ] || noteonce_stop '這個目錄的 node_modules 是連結。請重新解壓到全新的資料夾再試。'

printf '1/4  檢查 Node.js\n'
command -v node >/dev/null && command -v npm >/dev/null ||
  noteonce_stop '請到 https://nodejs.org/ 下載 macOS 的 Node.js LTS 安裝程式。完成後關閉終端機並重開此檔案。'
node -e 'const [m,n]=process.versions.node.split(".").map(Number); console.log("Node.js "+process.version); process.exit((m===22&&n>=13)||(m===24&&n>=3)||m>=26?0:1)' ||
  noteonce_stop '需要 Node.js 22.13+（22 系列）、24.3+（24 系列）或 26 以上。請到 https://nodejs.org/ 安裝相容的 LTS 版本後重開。'

printf '\n2/4  檢查專案套件\n'
node source/generate.cjs --check ||
  noteonce_stop '試用頁與手機內嵌內容不一致。請重新解壓完整的 v1.1.0-dev.1 ZIP。'
EXPO=./node_modules/.bin/expo
STAMP=./node_modules/.noteonce-install
KEY=$(node -e 'const fs=require("node:fs"),h=require("node:crypto").createHash("sha256"); for (const f of ["package.json","package-lock.json"]) h.update(fs.readFileSync(f)); console.log([h.digest("hex"),process.versions.node,process.platform,process.arch].join("-"))') ||
  noteonce_stop '無法讀取套件清單，請重新解壓縮。'
if [ ! -x "$EXPO" ] || [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$KEY" ]; then
  printf '首次啟動或版本改變時會從 npm 安裝此專案的指定套件，請稍候。\n'
  npm ci --ignore-scripts --no-audit --no-fund --include=dev ||
    noteonce_stop '套件安裝未完成。請檢查網路及可用空間，將整份專案放在可寫入的資料夾後重試。'
  [ -x "$EXPO" ] || noteonce_stop '找不到專案內的 Expo CLI，請重新解壓至新的資料夾再試。'
  printf '%s\n' "$KEY" > "$STAMP" || noteonce_stop '無法寫入套件安裝記錄。請確認專案資料夾可寫入。'
else
  printf '套件與上次相同，直接使用。\n'
fi

printf '\n3/4  確認 Expo 帳號\n'
printf 'iPhone 實機請使用與 Mac 相同的 Expo 測試帳號。本版只可使用虛構資料。\n'
if "$EXPO" whoami; then
  printf '請在 iPhone 的 Expo Go 點右上角帳號圖示，確認與上面顯示的帳號相同。\n'
else
  printf '尚未確認 Mac 的登入狀態。按 Return 開啟 Expo 官方登入，或輸入 A 再按 Return 僅測 Android。\n'
  printf '請在瀏覽器登入，不要把密碼或驗證碼貼到聊天。按 Control + C 可取消。\n'
  IFS= read -r choice || noteonce_stop '請從 Mac「終端機」重新執行此啟動檔。'
  case "$choice" in
    A|a) printf '這次略過登入，僅供 Android 測試。\n' ;;
    '') "$EXPO" login --browser && "$EXPO" whoami ||
          noteonce_stop '登入未完成，請確認可以上網。重新執行後，可選擇登入或單獨測 Android。' ;;
    *) noteonce_stop '未開始登入。請重開後直接按 Return 或輸入 A。' ;;
  esac
fi

printf '\n4/4  啟動區域網路測試\n'
printf 'iPhone 請用「相機」掃下方 QR Code，再點提示以 Expo Go 開啟。\n'
printf 'Android 請在 Expo Go 選擇 Scan QR code，掃同一個 QR Code。\n'
printf '看不到 QR Code 可拉寬視窗再按小寫 c。若系統詢問，允許區域網路連線。\n'
printf '測試時保持 Mac 喚醒並保留本視窗。完成測試後按 Control + C 停止。\n\n'
"$EXPO" start --go --lan --port 8110
result=$?
if [ "$result" -ne 0 ] && [ "$result" -ne 130 ]; then
  noteonce_stop '啟動失敗。請記下上方第一個錯誤訊息，確認網路與帳號，再重新開啟。'
fi
