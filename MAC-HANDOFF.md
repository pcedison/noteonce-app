# NoteOnce · Mac 接手指令

> 2026-12-22 [iOS 匯入後快速終止與啟動畫面複查](evidence/postimport71/README.md)　舊包 7e45412 重新勾選及改名合併每日重複兩次冷開一致。PR #71 修正載入前範例日期。#39、#67 原生驗收尚未完成，RC1 未凍結。

> 2026-12-22 [啟動畫面修正及量測程序](evidence/startup69/README.md)　PR #69 已整合至 35aed98c072d627608a4d0ce7ca9be34bd210049。#67 原生效果、冷暖開及首次操作仍待驗。#39 尚未補齊，RC1 未凍結。舊包不計入新提交。

> 2026-12-22 [原生追驗](evidence/native67/README.md)　Android 搜尋冷開及重查通過。iOS 匯入與勾選變更保留，啟動白畫面另追蹤 #67。#39 未關閉，RC1 尚未凍結。

> 2026-12-22 [既有包補驗](evidence/rc1-7e45412/README.md)　7e45412 桌面補驗拒寫、雙頁衝突、匯入中斷、20,001 筆往返及回歸。Android 074501e 十次快速停止冷開相符。iOS 7e45412 回復後勾選冷開相符。分版記錄，#39 與 RC1 仍待驗。

> 2026-12-22 [原生補驗](evidence/rt62/README.md)　iOS Simulator 7e45412 完成 #39 空庫快速終止冷開 20／20、同版覆蓋與本機備份往返。Android 備份往返使用同樹的 074501e，仍需同 SHA 重驗。#39 保留，RC1 尚未凍結。

> 2026-12-22 更新　[PR #62](https://github.com/pcedison/noteonce-app/pull/62) 已合併至 7e4541234dd3f568185f4cbc4f7cc60915517125。Android 本機測試包已驗證安裝、離線冷開、快速終止與提醒停用修復。見 [分版本證據](evidence/android-22c3b0a/README.md) 及 [分層表](RC1.csv)。#39 尚缺 iOS 與同提交雙端核對。RC1 未凍結。以下舊紀錄保留供追溯。

> 2026-12-22 已整合 #55～59 至 [26c747ebaec04ef9031ea6bd2e25bd416797aea9](https://github.com/pcedison/noteonce-app/commit/26c747ebaec04ef9031ea6bd2e25bd416797aea9)。見 [最新桌面證據](evidence/calendar-d097bd8/README.md) 與 [分層表](RC1.csv)。37 列部分通過、78 列受阻、155 列未測。#39、原生建置容量、同版雙端安裝與升級驗證仍阻擋 RC1。下一步先複核建置資源，再按 Android、iOS 順序驗證。舊版紀錄不併計。

> 2026-12-22 以 [RC1 決議](RC1.md) 及 [分層紀錄](RC1.csv) 為準。未達標進階模型與系統入口、外部授權及 G45、同步與交易已准延後。安全回歸保留。#39 仍阻擋。尚未凍結。

請在 Mac 的 Codex 讀取本頁後直接執行。沿用 GitHub 作為唯一進度來源，使用繁體中文。先讀 [工程進度](STATUS.md)、[驗收清單](ACCEPTANCE.md)、Issues 與相關 PR 和 Actions。以下為工程用原始碼，尚未到手機驗收。舊 ZIP、預設 main 與舊版 Expo Go 指引都不能當成本輪裝置模型基準。

## 2026-12-22 首發收斂

先讀 [首發計畫](RELEASE-PLAN.md)、[驗收清單](RELEASE-CHECKLIST.md)、[阻擋項](RELEASE-BLOCKERS.md) 與 [雙機流程](DEVICE-ACCEPTANCE.md)。#52 已整合原始規格，#53 已合入 `integration/next` 的 `bd5d290599695a35c289953543f71b1f6d8793dc`。先前 ZIP 缺失及 58fc9e2 原句失敗保留為歷史。合併後 CI 和回歸成功，native 跳過。最新[電腦檢查](evidence/release-bd5d290.json)不替代原生驗收。

未凍結 RC1，先保護新庫與快速終止資料，再驗遷移及離線升級。外接工作區只完成小型試驗。保留主線、候選與回滾點，未授權部署、收費、正式同步或對外送出記事。

## 歷史接續點 · 2026-12-21

固定起點 `v1.1.0-dev.1`／db80a21保留；工程整合已經PR35、37、34、40、42前進至 **`58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87`**。下方db80指令是原始起點紀錄，不得拿它重設新整合。接續先讀STATUS最新區段，再核對遠端差異。

PR40 strict持久化修補已完成分層電腦原生回歸，native包標3c、最新QA d37、整合7f的來源等值與限制見[證據](evidence/mac-20261221/durability-native-3c.md)。PR36 AI與PR41條件式確認仍draft；原raw8/12未達標。Android原3c真Launcher靜態捷徑暖tap的草稿遺失P1保留；PR42來源809已完成真Launcher暖／程序冷開修後回歸與獨立複核，已正常整合58fc9e2、complete tree與809相同（產物仍標809），合併後CI50728878531與regression50728878530均success、native job skipped；見[新證據](evidence/mac-20261221/android-shortcut-80922.md)；同包iOS實際注音軟Return增量不替代Q02實機，詳[入口／注音證據](evidence/mac-20261221/ime-and-entrypoints-3c.md)。指定原G01–G60 ZIP在可讀環境仍缺，未解壓不符檔、未另造60項替代。正式簽署／系統入口與同SHA雙機仍待完成，未部署或發布。

另已完成exact7f真正iphoneos arm64未簽署Release編譯／產物檢查，runtime仍false、正式簽署未開通，見[產物證據](evidence/mac-20261221/ios-generic-device-7f84.md)。PR41最新4abaa759的72 work／45合成UI／遠端CI與回歸成功，原失敗及raw8/12不改；仍draft、未完成原型原生／OS驗證，不將同題回歸或條件確認視為原AI品質通過。

[整合7f84a47 CI](https://github.com/pcedison/noteonce-app/actions/runs/50718104746)與[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50718104771)均已success；native job為skipped，不代替原生／手機驗收。PR41最新4abaa759的[CI](https://github.com/pcedison/noteonce-app/actions/runs/50722274752)與[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50722274767)亦成功但native job skipped，仍draft、未整合，原生／OS／雙機未驗。

PR36最新d3a0d90的[原生CI](https://github.com/pcedison/noteonce-app/actions/runs/50715998548/job/156497191760)仍failure：App兩cold available、SDK/runtime26.5相符，六次完整1026鏈／0plan；同CI host plain／typed均deviceNotEligible，guard跳過、0次生成，無host NSError或語意分數，不是0/4失敗。詳[安全比較](evidence/mac-20261221/apple-ci-50715998548.md)。只觀察availability差異，1026因果未知；不旁路guard、不開AI／下載模型、不以host step綠燈抵原App failure，A原raw topic8/12仍未達標。

PR41原26題附條件挑戰在c000各13/26的新P1及後續6／24題失敗均保留；最新4abaa的72 work／45合成UI及同題26/26＋30/30回歸已過，但已用於開發、不是新保留驗證集，亦不計A原模型成績。原型仍draft，有限語法的FP／FN及原生／OS未驗範圍不變。

本輪iOS真SpringBoard已成功加入Widget，但首次真tap未啟Main；一次無URL普通launch正控制成功不抵銷，暖開未跑，4筆／rule／skip與oldorigin exact、正常shutdown0。[iOS入口增量](evidence/mac-20261221/ios-widget-3c.md)。Apple topic-first ABBA首次在compile被guard foreign1阻擋，另有tooling cleanup錯誤，0模型／未查availability；原freeze/marker保留，先修工具不重試求綠。[停止證據](evidence/mac-20261221/apple-topic-order-first-attempt-stopped.md)。

## 取得固定版本

在空白工作目錄執行。若遠端 integration/next 已前進，先核對新舊差異與最新狀態，禁止倒推或重設遠端。

```bash
set -eu
git clone --single-branch --branch integration/next https://github.com/pcedison/noteonce-app.git noteonce-lab-db80a21
cd noteonce-lab-db80a21
git switch --detach db80a21748196bd6a20e012151cd3633b50cd90c
test "$(git rev-parse HEAD)" = db80a21748196bd6a20e012151cd3633b50cd90c
bash ci/preflight.sh
node --test R1-05/work/*.test.cjs
git worktree add --detach ../noteonce-android-db80a21 HEAD
```

- 使用 Node 24、Python 3、Xcode 26 和 iOS 模擬器、CocoaPods、Android SDK 與適用 JDK。檢查可用磁碟、工具、模擬器和 Git 狀態。若缺簽署身分或需登入，由本人在 Mac 完成，勿要求提供密碼、帳戶檔案或金鑰。不得自動開通、購買或註冊。
- 在 iOS、Android 各自的根目錄下執行以下共同安裝，僅用測試庫 invalid.noteonce.lab.r110。若識別碼被占用先停止。歷史資料夾名稱保留供相容。不得讀取正式或既有使用者資料。

```bash
cd R1-05/NoteOnce-Expo-R105
export EXPO_NO_TELEMETRY=1
npm ci --ignore-scripts --no-audit --no-fund --include=dev
npm test
```

iOS 副本只執行一次下列步驟。開啟產生的 xcworkspace，先跑 iPhone 模擬器。Android 副本只執行 Android 步驟。兩端都需載入原生 NoteQuery 模組。若須重建，在新副本執行，避免重複套用小工具修改。

```bash
./node_modules/.bin/expo prebuild --platform ios --no-install
node native/prepare.cjs ios
(cd ios && pod install && grep NoteQuery Podfile.lock)
open ios/*.xcworkspace
```

```bash
./node_modules/.bin/expo prebuild --platform android --no-install
node native/prepare.cjs android
(cd android && ./gradlew :app:assembleDebug --no-daemon --max-workers=2)
```

使用 .github/workflows/noteonce-ci.yml 核對編譯步驟。在 app 目錄執行 ./node_modules/.bin/expo start --localhost --port 8081 提供 debug bundle。Android 只連到指定測試模擬器，設定 adb reverse tcp:8081 tcp:8081 後安裝 debug APK。勿把 CI 觀測碼加入正式 App。Expo Go 只能補查介面。

## 先診斷原生阻塞

[開發標籤](https://github.com/pcedison/noteonce-app/tree/v1.1.0-dev.1) 和上方 SHA 為已通過電腦回歸的基準。另有兩個尚未整合的驗證分支。[#30](https://github.com/pcedison/noteonce-app/pull/30) 原生模型 0/6，[#31](https://github.com/pcedison/noteonce-app/pull/31) 結構化版本 0/6，模擬器回報 SIMERRORNSError1，僅保留類型和數字摘要，無法據此推論錯誤網域或根因。

另取第三個乾淨目錄，執行以下指令。不要將失敗分支合入整合版。

```bash
git clone --single-branch --branch feature/device-apple-typed https://github.com/pcedison/noteonce-app.git noteonce-query-investigation
cd noteonce-query-investigation
git switch --detach 98d724bd2b7d3b06efc4dd410a3af5b282bf49ab
bash ci/preflight.sh
```

- 在該副本另建修繕分支。參照 ci/smoke.sh 的三道合成題，用 Xcode 偵錯 modules/query/ios/DevicePlan.swift。不要在 Mac 手動偽造 GITHUB_ACTIONS 變數。先記錄 macOS、Xcode、模擬器系統、模型可用性、語言及錯誤 domain、完整數字代碼，勿蒐集原文、帳號或金鑰。對照最小 FoundationModels 呼叫與 Expo 介面，判斷主機模型資源、系統能力、權限或程式問題。修正後兩次冷開各驗 3 題，須核對主題、意圖及本機答案，再增加未見題。保留無模型時的本機功能。
- 另查未簽署環境 expo-notifications 的 Keychain entitlement 錯誤。分開測本機排程與伺服器註冊，不要開通推播。Android 在 Mac 使用相符架構的乾淨 AVD，先測 APK 冷開兩次，再驗可用性、降級和授權，禁止調降主機權限保障。
- 所有能在電腦完成的測試先跑完。正式開發者帳號授權、需付費、正式識別碼註冊、部署或產品範圍變更才回報決策。

## 五線並行，先做 AI

1. 查詢與裝置模型。驗證預設關閉、設定 → AI 與隱私 → 允許使用裝置 AI、搜尋 → 問一句 → 用裝置 AI 理解問題。測缺模組、不可用、離線、繁中、逾時、換題、關閉、撤銷重開。使用虛構「奶粉」已購事件 300 元、私人事件 999 元和未購待辦，核對金額只含 300 且能回查原文。再測多品項、否定、日期跨年。分開記錄實際模型和規則結果。模型只解析提問，無權寫入。外部模型、真實帳號和付費維持關閉。
2. 資料。用虛構舊庫和備份驗 Q03、Q09、Q15、Q18–22，包含損毀、衝突、重開、復原及斷線。第一次成功應直接完成，控制失敗後再快速雙擊重試，重開只能一筆。禁止覆蓋舊候選。雙版本同識別升級演練需另建專用的拋棄式測試識別與空模擬器。
3. 介面。Q02、Q34、Q35 對照 60 情境，在窄屏、大字、深色、鍵盤、讀屏逐項留下證據。待辦整理須經選擇與確認，可取消與復原。Q40 需真人回訪。
4. 系統。驗 Q16、Q17、Q31、Q38 通知拒絕、撤銷、重排、鎖屏隱私、冷啟動與捷徑小工具。勿宣稱已完成 Siri、外部帳號或付費。
5. 發布。驗 Q36、Q37 及兩端離線獨立安裝、重啟、升級。唯讀確認開發者後台正式識別碼與 App Group，實驗識別不可作為商店登記。確認 Android API 26 限制、隱私聲明、權限清單與正式簽署缺口。

每個故障先重現再修，記錄 Issue、獨立分支、PR、SHA、CI、裝置及結果。只整合已通過項至 integration/next。更新 engineering/status 下的 STATUS.md、ACCEPTANCE.md。禁止修改 main、舊候選、回滾點及部署發布。若需回退，另取 v1.0.5-candidate.1 或前一個已驗證提交建立乾淨副本，保留新庫與已核對的備份，勿降版覆寫。所有電腦端工作完成後再以同一 SHA 一次安排雙機注音、鎖屏、選檔、完整關閉重開、系統送達與裝置推論驗收。
