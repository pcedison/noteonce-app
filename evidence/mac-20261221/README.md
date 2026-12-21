# Mac 接手增量證據

[Android SDK-only準備／已實跑Java控制](android-sdk-probe-preparation.md)不代表SDKruntime或模型通過；Apple後續V2單compiler已捕捉cleanup PermissionError1，模型仍0、原run因果不回填，詳[停止增量](apple-topic-order-first-attempt-stopped.md)。

最新[iOS真Widget加入／點擊](ios-widget-3c.md)：加入通過、真tap未啟Main，普通launch控制不抵銷；[Apple欄位順序首次實驗](apple-topic-order-first-attempt-stopped.md)於compile階段因guard與tooling收尾問題停止，0模型／無新分數。原始失敗與所有gate保留。

最新分項另見[3c真注音與Android Launcher入口](ime-and-entrypoints-3c.md)：iOS軟Return組字範圍已有證據，硬鍵／手機未驗；Android Widget暖開保留草稿，原3c static shortcut暖開P1保留；[PR42來源809的真Launcher暖／程序冷開](android-shortcut-80922.md)已有修後增量證據與獨立複核，尚未列screen-wake／midnight及全R4通過。原失敗與歷史統計保留。

exact7f已另完成[真正iphoneos未簽署Release編譯與產物檢查](ios-generic-device-7f84.md)，runtime=false；原工具失敗與postcheck暫停完整保留。Apple官方Simulator宿主前提及d3 host不符合的證據見[診斷界線](apple-simulator-host-prerequisite.md)，不推斷1026因果或改原8/12。PR41最新4abaa759的72 work／45合成UI／CI與回歸全綠，仍只有有限固定回歸、未原生／OS驗證，最新來源與失敗proof見[設計](https://github.com/pcedison/noteonce-app/blob/4abaa75955c382fbaa17594d6af862da07dbd54c/docs/conditional-topic-confirmation-design.md)。

這是工程驗證摘要，沒有原始記事庫、帳號、金鑰或題目／模型回答。GitHub 為正式進度來源；本機產物不能自行改判驗收。

環境：macOS 27.3 arm64、16 GiB RAM、Xcode 27.2、iOS 27.2 runtime、Node 24.24.0、Python 3.12.14、CocoaPods 1.17.0、JDK 17；Android API35 Google APIs arm64 AVD，專用 ADB server 與空資料。這不是舊 CI 的 Xcode 26 環境。

目前隔離整合為 [`58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87`](https://github.com/pcedison/noteonce-app/commit/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87)，已包含#35、#37、#34、#40、#42，complete tree與已審查809相同，native產物仍標809；[等值紀錄](shortcut-integration-equivalence-58fc.json)。合併後CI50728878531與regression50728878530均success、native job skipped。以下7f CI保留當輪快照：固定標籤與舊候選未變。[整合CI 50718104746](https://github.com/pcedison/noteonce-app/actions/runs/50718104746)及[回歸50718104771](https://github.com/pcedison/noteonce-app/actions/runs/50718104771)均success，native job為skipped。以下各列為所列SHA當輪快照，最新整合／原型狀態以[STATUS](../../STATUS.md)為準，不把CI綠燈當原生或手機驗收。

| 來源 | 結果與證據層級 |
|---|---|
| db80a21 work／app／Hermes | 23 個 work、每副本 16 個 app 測試通過，雙平台 Hermes 匯出成功 |
| db80a21 桌面回歸 | 14 組腳本全部執行。13 組成功；resilience 原先在 Mac 的 `/proc` 核對失敗，未送訊號。修補後兩個隔離 Chromium 確實強制結束／重開，12 項資料檢查通過 |
| 2361fb4／#35 | 14 個 PID/profile 正反例，在正常、`-O`、`PYTHONOPTIMIZE=1` 皆通過；[CI](https://github.com/pcedison/noteonce-app/actions/runs/50699590641)及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50699590612)成功 |
| d3a0d90／#36 最新CI | [completed macOS job](https://github.com/pcedison/noteonce-app/actions/runs/50715998548/job/156497191760) App SDK/runtime26.5相符、兩cold available仍六次完整1026鏈，0plan無語意score；host plain／typed均deviceNotEligible，guard skip、0次生成，無host NSError或語意分數，不是0/4失敗。host非阻擋step不抵App smoke failure；A raw topic8/12未過、PR36 draft，詳[安全比較](apple-ci-50715998548.md) |
| b14b36b／#36 前次CI | [macos-26 completed job](https://github.com/pcedison/noteonce-app/actions/runs/50713071507/job/156487782019)編譯與安全診斷通過；host26.7.3，available iOS26.2／26.4.1／26.5，選SDK相符26.5。兩cold均available／繁中true，仍六次生成失敗且完整同1026鏈、truncated=false；0plan無語意score，smoke失敗。其餘四CI jobs／兩regression jobs成功不抵原生失敗，詳[安全inventory摘要](apple-ci-50713071507.md) |
| a869d61／#36 前次CI | [macos-26 completed job](https://github.com/pcedison/noteonce-app/actions/runs/50709356012/job/156476178105)編譯與安全診斷測試通過；兩次冷開皆available、繁中支援true，runtime26.4.1／SDK26.5.0，但每次三題均SIMERRORNSError1。六筆完整鏈為GenerationError -1 → 同domain -1 → ModelManagerError1026，truncated=false；0可用plan，無語意score，smoke仍失敗。runtime可用清單unknown，1026含義／版本因果未定，詳[安全摘要](apple-ci-50709356012.md) |
| d735842／#36 前次 | Mac iOS unsigned 編譯、兩次 App 冷開，各六題經真實 Expo 原生模組；生成 12/12、意圖 12/12、主題 8/12、NSError 0。安全診斷、Release 排除及七個 CI cleanup 案例通過。[前次 CI26 工作](https://github.com/pcedison/noteonce-app/actions/runs/50699456818/job/156444724328)編譯與安全診斷測試通過，但兩次冷開 ready-notReady、未進推論、未取得新 NSError 鏈。Mac raw topic8/12仍未通過，與最新六次生成錯誤分列 |
| 原生 WebView 資料／AI | iOS 13 項 DOM 自動操作檢查，確認金額核算、私人排除、原文、明確允許、真實模型計畫與撤銷；再冷開保留三筆虛構資料、AI 關閉及相同核算。DOM 操作不等於真鍵盤或讀屏 |
| db80a21 Android | arm64 APK build 成功，DEX 有 NoteQuery；兩次冷開皆 notReady，空庫摘要一致；14 項 UI 流程及撤銷冷開資料摘要一致。實際 Nano 推論未驗 |
| #34 · 0d5a751 原生增量／023ee1a CI | 22 項測試執行實際鎖定套件的模組圖，阻止伺服器註冊副作用並保留本機 API；最終 head 的 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50702899769)與[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50702899806)成功，已合併至 927e5e0。Android UI 權限與排程、診斷 bridge 送達及點擊路由分開驗；iOS 拒絕／設定允許、Settings 背景送達及取消跨期亦通過，這些增量尚非同 SHA 完整重新建置 |
| f1266ea／#37 | 新增問句框架回歸先有三組失敗，修後 work27／app16 通過，衍生內容精確同步；模型主題分數不改判 |
| 927e5e0 iOS 離線 Release | 完整來源、39 項 manifest、535 項生成輸入、7 份 Release archives 預檢通過；unsigned arm64 Simulator Release 編譯及產物核對成功。兩次完整程序冷開均保留虛構庫 3 筆／0 規則，UI 資料碼同為 f33f89da4cb25588；無 hook／自有 Metro，使用 app 內 main.jsbundle。主機網路仍啟用，不宣稱完整流量審計；原生檔案／通知等完整流程另記 |
| a1853f9 Android 舊升級包 | 完整舊來源在獨立副本生成一次並編譯成功；另一拋棄式 upgrade package、versionCode1、testOnly、原 Debug signer，內嵌 bundle，無 NoteQuery 符合原版。尚待空 AVD 實際裝舊／建庫／備份，再以相同 upgrade ID 的 927 versionCode2 覆蓋，不能先判跨版通過 |
| 927e5e0 Android 嵌入 bundle Debug 包 | 完整來源 arm64 APK 編譯成功，69,373,553 bytes，NoteQuery、原 Debug signer 及專用 dev port18089 核對通過；APK SHA256 `79b7ff0ccc03388e252da27c45787a95dd2e6a076b40cb1626bf5a35b1dd0210`。內嵌 Hermes 1,692,440 bytes，摘要 `b148f0d8ff78d8ba507c744cfc3058b4da15e6d356b81761ed78f20748fe85b0`；此時尚未安裝／驗 AVD 離線 runtime，不能以 build 代替 |

固定資料效能題的一萬／五萬筆命中為 244／1220，漏答及誤答皆零；這只是一個已知固定問題，不是任意問題準確率。桌面 app 有 141 項 assertion、32 個瀏覽器情境、25 個替身檢查、5 個尺寸流程與 26 次可達性檢查，彼此重疊，不加總成 Q01–40 或 G01–60 的完整覆蓋。

同一 `927e5e06761ab047cfdad87e2a78529a41a2f5df` 的雙平台離線包與獨立升級測試正在進行，整組尚未完成。iOS main.jsbundle SHA256 為 `3821f1742b5992d2f42ed9c6c23f974e07590007d72bfc5b953fda0f9493c30b`，執行檔為 `5c44957f71cb31669b0b08aaf6fc8d0dce03723edf8bf9c0a013d5f1b21507dc`，app 相對檔案清單摘要為 `b6c6604680a27f161fb5e6bed97595578f8805fb0bd38d05d72f1f574e8cc0fb`。編譯後兩份 ExpoModulesProvider 只有 build script 依既有 entitlement 加入相同 App Group 的可核對生成差異，沒有重算原 frozen 清單；產物再次核對與原 checksum 一致。原生 build exit 與產物驗證分欄，runtime 另有證據，不以 exit0 代替完整通過。

#34 的 JS 匯入圖證據不代表原生套件不含遠端元件或全面零網路，詳見[識別／權限盤點](release-audit.md)及[設定摘要](release-configuration.json)。AI 原嚴格門檻仍為兩次啟動、每次三題原始 intent/topic 全符並核對本機答案／原文；規則答案不抵銷模型 mismatch，notReady 或未執行題目不算推論通過。#36 尚未整合；最新CI已選SDK相符26.5仍有六次完整1026安全鏈，含義、舊CI對應及跨環境因果仍待查，不把0可用plan當語意品質分數；CI host單次plain／typed比較已完成但deviceNotEligible守門零生成，無host NSError或語意分數，不能稱0/4失敗，亦未證實1026因果。

[雙機集中驗收準備稿](../../plans/mac-dual-device-acceptance.md)僅整理開始條件與一次驗收程序，尚未安排手機操作；[P01–P60 規格草案](../../proposals/mac-screen-scenarios-v0.md)未採用，不替代遺失的 G 原稿。

已知限制：G01–G60 定義缺少可追溯來源；實際注音／讀屏／鎖屏、同識別跨版升級、離線獨立安裝、正式識別／App Group、完整簽署與真人回訪仍未完成。debug Metro 包與修補 JS 混合測試只支持對應功能的增量判定，不能當最終雙機候選。主線、原候選與回滾點保留，不部署、不發布、不啟用付費或外部服務。
