# Mac 接手增量證據

這是工程驗證摘要，沒有原始記事庫、帳號、金鑰或題目／模型回答。GitHub 為正式進度來源；本機產物不能自行改判驗收。

環境：macOS 27.3 arm64、16 GiB RAM、Xcode 27.2、iOS 27.2 runtime、Node 24.24.0、Python 3.12.14、CocoaPods 1.17.0、JDK 17；Android API35 Google APIs arm64 AVD，專用 ADB server 與空資料。這不是舊 CI 的 Xcode 26 環境。

| 來源 | 結果與證據層級 |
|---|---|
| db80a21 work／app／Hermes | 23 個 work、每副本 16 個 app 測試通過，雙平台 Hermes 匯出成功 |
| db80a21 桌面回歸 | 14 組腳本全部執行。13 組成功；resilience 原先在 Mac 的 `/proc` 核對失敗，未送訊號。修補後兩個隔離 Chromium 確實強制結束／重開，12 項資料檢查通過 |
| 2361fb4／#35 | 14 個 PID/profile 正反例，在正常、`-O`、`PYTHONOPTIMIZE=1` 皆通過；[CI](https://github.com/pcedison/noteonce-app/actions/runs/50699590641)及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50699590612)成功 |
| d735842／#36 | iOS unsigned 編譯、兩次 App 冷開，各六題經真實 Expo 原生模組；生成 12/12、意圖 12/12、主題 8/12、NSError 0。安全診斷、Release 排除及七個 CI cleanup 案例通過。原 CI26 [重跑](https://github.com/pcedison/noteonce-app/actions/runs/50699456818)兩次 notReady、未進推論，閘門仍失敗 |
| 原生 WebView 資料／AI | iOS 13 項 DOM 自動操作檢查，確認金額核算、私人排除、原文、明確允許、真實模型計畫與撤銷；再冷開保留三筆虛構資料、AI 關閉及相同核算。DOM 操作不等於真鍵盤或讀屏 |
| db80a21 Android | arm64 APK build 成功，DEX 有 NoteQuery；兩次冷開皆 notReady，空庫摘要一致；14 項 UI 流程及撤銷冷開資料摘要一致。實際 Nano 推論未驗 |
| 0d5a751／#34 | 22 項測試執行實際鎖定套件的模組圖，阻止伺服器註冊副作用並保留本機 API。Android UI 權限與排程、診斷 bridge 送達及點擊路由分開驗；iOS 拒絕／設定允許、Settings 背景送達及取消跨期亦通過，尚非同 SHA 完整重新建置 |
| f1266ea／#37 | 新增問句框架回歸先有三組失敗，修後 work27／app16 通過，衍生內容精確同步；模型主題分數不改判 |

固定資料效能題的一萬／五萬筆命中為 244／1220，漏答及誤答皆零；這只是一個已知固定問題，不是任意問題準確率。桌面 app 有 141 項 assertion、32 個瀏覽器情境、25 個替身檢查、5 個尺寸流程與 26 次可達性檢查，彼此重疊，不加總成 Q01–40 或 G01–60 的完整覆蓋。

已知限制：G01–G60 定義缺少可追溯來源；實際注音／讀屏／鎖屏、同識別跨版升級、離線獨立安裝、正式識別／App Group、完整簽署與真人回訪仍未完成。debug Metro 包與修補 JS 混合測試只支持對應功能的增量判定，不能當最終雙機候選。主線、原候選與回滾點保留，不部署、不發布、不啟用付費或外部服務。
