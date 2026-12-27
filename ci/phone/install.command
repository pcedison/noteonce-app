#!/bin/bash
# 把 noteonce 測試版裝到接著線的 iPhone。只會動到這個資料夾，不會上傳，也不會改到其他專案。
# 可以重複執行。做過的步驟會跳過。
set -u
unset CDPATH
cd -P -- "$(dirname -- "$0")" || exit 1
here="$PWD"
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin" LANG=en_US.UTF-8 EXPO_NO_TELEMETRY=1 EXPO_OFFLINE=1
[ -d /Applications/Xcode.app ] && export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
bundle=com.pcedison.noteonce.test
log="$here/install.log"
: > "$log"

pause(){ if [ -t 0 ]; then printf '\n按 Return 結束。'; IFS= read -r unused || :; fi; }
stop(){ printf '\n✋ %s\n' "$1"; [ $# -lt 2 ] || printf '%s\n' "$2"; printf '\n處理好之後，再點兩下這個檔案就會接著做。\n'; pause; exit 1; }
step(){ printf '\n%s\n' "$1"; printf '\n==== %s\n' "$1" >> "$log"; }

printf '\n📱 noteonce 測試版 → iPhone\n'

step '1/6 檢查 Mac'
xcodebuild -version >> "$log" 2>&1 || stop '找不到 Xcode，或 Xcode 還沒打開過。' '請先打開一次 Xcode，照畫面完成設定。'
command -v node >/dev/null && command -v npm >/dev/null || stop '找不到 Node.js。' '請把這個畫面拍給 Claude。'
command -v pod >/dev/null || stop '找不到 CocoaPods。' '請把這個畫面拍給 Claude。'
free=$(df -g "$here" | awk 'NR==2{print $4}')
[ -d app/build ] || [ "${NOTEONCE_DRY:-}" = 1 ] || [ "$free" -ge 15 ] || stop "Mac 只剩 ${free} GB，需要 15 GB。" '請先清出空間。'
echo "    可以，剩 ${free} GB。"

step '2/6 找 iPhone'
phone=''
if [ "${NOTEONCE_DRY:-}" != 1 ]; then
  xcrun devicectl list devices --timeout 20 --json-output "$here/.devices.json" >> "$log" 2>&1
  phone=$(node -e '
    const fs=require("fs");let d=[];try{d=JSON.parse(fs.readFileSync(process.argv[1],"utf8")).result.devices}catch{}
    d=d.filter(x=>x.hardwareProperties?.platform==="iOS"&&x.hardwareProperties?.reality!=="simulated"&&x.hardwareProperties?.deviceType==="iPhone"&&x.connectionProperties?.pairingState==="paired"&&x.connectionProperties?.tunnelState!=="unavailable");
    d.sort((a,b)=>(b.connectionProperties?.transportType==="wired")-(a.connectionProperties?.transportType==="wired"));
    const x=d[0];if(x)console.log([x.identifier,x.hardwareProperties.udid,x.deviceProperties?.developerModeStatus||"unknown",x.deviceProperties?.osVersionNumber||"?",(x.hardwareProperties.marketingName||"iPhone").replace(/\|/g," ")].join("|"))' "$here/.devices.json")
  rm -f "$here/.devices.json"
  [ -n "$phone" ] || stop '還沒看到 iPhone。' '1. 用線把 iPhone 接到 Mac，並解鎖。
2. iPhone 跳出「信任這部電腦？」時按「信任」。
3. 第一次接上要等一兩分鐘。'
  IFS='|' read -r device udid devmode os model <<< "$phone"
  echo "    找到 ${model}，iOS ${os}。"
  [ "$devmode" != disabled ] || stop 'iPhone 的「開發者模式」還沒打開。' '1. 先打開一次 Xcode，讓它認得這支 iPhone。
2. iPhone：設定 → 隱私權與安全性 → 最下面「開發者模式」→ 打開 → 重新開機。
3. 開機後解鎖，按「打開」確認。'
fi

step '3/6 找 Xcode 裡的 Apple 帳號'
team=''
if [ "${NOTEONCE_DRY:-}" != 1 ]; then
  defaults export com.apple.dt.Xcode "$here/.xcode.plist" >> "$log" 2>&1
  teams=$( { /usr/bin/plutil -extract IDEProvisioningTeamByIdentifier json -o - "$here/.xcode.plist" 2>/dev/null || /usr/bin/plutil -extract IDEProvisioningTeams json -o - "$here/.xcode.plist" 2>/dev/null; } | node -e '
    let s="";process.stdin.on("data",c=>s+=c).on("end",()=>{let o={};try{o=JSON.parse(s)}catch{}
    const seen=new Map();for(const list of Object.values(o))for(const t of [].concat(list))if(t?.teamID)seen.set(t.teamID,(t.isFreeProvisioningTeam?"免費":"付費")+"，"+(t.teamName||""));
    for(const [k,v] of seen)console.log(k+"|"+v)})')
  rm -f "$here/.xcode.plist"
  if [ -z "$teams" ]; then
    open -a Xcode
    stop 'Xcode 還沒登入 Apple 帳號。已經幫你打開 Xcode。' '1. 上方選單 Xcode → Settings… → Apple Accounts（或 Accounts）→ 左下角「＋」。
2. 用你自己的 Apple 帳號登入。密碼只在 Xcode 裡輸入，不要貼到聊天。'
  fi
  if [ "$(printf '%s\n' "$teams" | wc -l)" -gt 1 ]; then
    echo '    有好幾個，請選一個。建議選「免費」的個人帳號：'
    printf '%s\n' "$teams" | awk -F'|' '{print "    " NR ". " $2}'
    printf '    輸入號碼後按 Return：'; IFS= read -r n
    team=$(printf '%s\n' "$teams" | sed -n "${n:-1}p" | cut -d'|' -f1)
  else
    team=${teams%%|*}
  fi
  [ -n "$team" ] || stop '沒有選到帳號。'
  echo '    可以。'
fi

cd app || stop '找不到 app 資料夾。'
step '4/6 準備套件（第一次約 5～10 分鐘）'
if [ ! -f node_modules/.done ]; then
  npm ci --ignore-scripts --no-audit --no-fund >> "$log" 2>&1 && touch node_modules/.done || stop '下載套件失敗。' '請確認網路後再試一次。'
fi
if [ ! -f ios/Pods/.done ]; then
  rm -rf ios
  CI=1 ./node_modules/.bin/expo prebuild --platform ios --no-install >> "$log" 2>&1 || stop '產生 iPhone 專案失敗。' "請把 install.log 交給 Claude。"
  (cd ios && pod install) >> "$log" 2>&1 && touch ios/Pods/.done || stop '安裝 iPhone 套件失敗。' '請確認網路後再試一次。還是不行就把 install.log 交給 Claude。'
fi
echo '    好了。'

step '5/6 建置（第一次約 10～25 分鐘，Mac 會變慢）'
echo '    如果跳出「codesign 想要使用鑰匙圈」，輸入 Mac 的登入密碼，按「永遠允許」。'
workspace=$(find ios -maxdepth 1 -name '*.xcworkspace' | head -1)
scheme=$(basename "$workspace" .xcworkspace)
args=(-workspace "$workspace" -scheme "$scheme" -configuration Release -derivedDataPath build)
if [ "${NOTEONCE_DRY:-}" = 1 ]; then
  args+=(-destination 'generic/platform=iOS' CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO)
else
  args+=(-destination "id=$udid" -allowProvisioningUpdates -allowProvisioningDeviceRegistration DEVELOPMENT_TEAM="$team" CODE_SIGN_STYLE=Automatic)
fi
if ! xcodebuild "${args[@]}" build >> "$log" 2>&1; then
  printf '\n'; grep -E '(^|[: ])error:' "$log" | sort -u | tail -6
  stop '建置沒有成功。' '請把 install.log 交給 Claude，它在這個資料夾裡。'
fi
product=$(find build/Build/Products/Release-iphoneos -maxdepth 1 -name '*.app' | head -1)
[ -s "$product/main.jsbundle" ] || stop '建置的 App 不完整。' '請把 install.log 交給 Claude。'
[ "$(/usr/libexec/PlistBuddy -c 'Print CFBundleIdentifier' "$product/Info.plist")" = "$bundle" ] || stop 'App 的識別不對，已停止。'
echo '    好了。'

step '6/6 裝到 iPhone'
[ "${NOTEONCE_DRY:-}" != 1 ] || { echo "    試跑：$product"; exit 0; }
xcrun devicectl device install app --device "$device" "$product" >> "$log" 2>&1 || { tail -5 "$log"; stop '沒有裝進去。' '請確認 iPhone 已解鎖、線有接好。'; }
echo '    裝好了，桌面上會看到「noteonce 測試」。'
if ! xcrun devicectl device process launch --device "$device" "$bundle" >> "$log" 2>&1; then
  printf '\n    第一次還要信任一次：\n    iPhone：設定 → 一般 → VPN 與裝置管理 → 點你的 Apple 帳號 → 信任。\n    然後點桌面上的「noteonce 測試」。\n'
fi
printf '\n✅ 完成。這個測試版 7 天後會打不開，再點兩下這個檔案就能重裝，記事會留著。\n   只放測試用的記事，不要放真的資料。\n'
pause
