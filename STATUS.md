# NoteOnce 工程進度

本專案以 GitHub 為唯一正式工程進度來源。[固定入口](https://github.com/pcedison/noteonce-app/blob/engineering/status/STATUS.md) · [驗收清單](ACCEPTANCE.md) · [進度異動紀錄](https://github.com/pcedison/noteonce-app/commits/engineering/status/STATUS.md)

## Mac 接手進度 · 2026-12-21

**電腦端工作持續進行，尚未安排雙機驗收。** [接手追蹤 #32](https://github.com/pcedison/noteonce-app/issues/32)。已全文核對三份交接文件、Issues、相關 PR 與 Actions，固定起點為 `db80a21748196bd6a20e012151cd3633b50cd90c`；只整合已通過項，現已經 #35、#37、#34 前進至 [`927e5e06761ab047cfdad87e2a78529a41a2f5df`](https://github.com/pcedison/noteonce-app/commit/927e5e06761ab047cfdad87e2a78529a41a2f5df)，沒有倒推或覆蓋既有成果。主線、舊候選、標籤及回滾點保留。

- [#35](https://github.com/pcedison/noteonce-app/pull/35) 修復 Mac 無 `/proc` 造成的測試阻塞，並補齊 fix 分支與 integration PR 的回歸觸發。最新提交 `2361fb4d191d046de7e99c67ddf9edf722b2fbc6` 的 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50699590641) 與[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50699590612) 成功，已隔離整合（merge `61c7580719b44fe3ecc24afdf86247e69a81cfdf`）。行程所有權檢查在正常與兩種 Python 最佳化模式皆通過；只對專屬測試 profile 強制結束並驗重開。
- [#34](https://github.com/pcedison/noteonce-app/pull/34)／[#33](https://github.com/pcedison/noteonce-app/issues/33) 分開處理本機通知匯入與伺服器註冊的 Keychain 副作用。最終 head `023ee1a63b83d36dd94c2ca6531b71a68c0c3ef6` 的 22 項測試、[CI](https://github.com/pcedison/noteonce-app/actions/runs/50702899769)及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50702899806)成功，已隔離整合（merge `927e5e06761ab047cfdad87e2a78529a41a2f5df`）；另修正獨立 App 的 Expo Go 舊指引。Android 實際拒絕、允許、排程、取消、背景送達與點擊回日期已有增量證據；本輪以基線原生 APK 加該 JS 修補驗證，不是完整重新建置或離線候選。iOS 已實測拒絕後無排程、設定允許、切 Settings 背景真送達，以及取消後跨過原定時間未送達；三筆虛構資料與 AI 關閉狀態保留。這些仍是分層增量，不是完整離線候選。
- [#36](https://github.com/pcedison/noteonce-app/pull/36) 以 `d735842f3d608ba2842a2844448384819a38fea8` 保留安全 NSError 完整代碼與 underlying 鏈，重跑[原 macos-26 工作](https://github.com/pcedison/noteonce-app/actions/runs/50699456818/job/156444724328)；編譯與安全診斷測試通過，但兩次 App 冷開均為 `ready-notReady`，沒有進入推論、沒有新 NSError 鏈，驗收閘門維持失敗，舊 NSError 根因仍未知。Mac 的 macOS 27.3／Xcode 27.2／iOS 27.2 原生編譯成功，兩次冷開、每輪六題均完成推論，意圖 12/12、主題 8/12，沒有重現舊 CI 的 NSError。**不能據此宣告 #30／#31 已修復或整合。** 主機提示／Guide 變體仍有誤判，未採用產品變更。[決策 #38](https://github.com/pcedison/noteonce-app/issues/38)記錄原門檻與主題確認方案；未經決策不更動流程或驗收。
- [#37](https://github.com/pcedison/noteonce-app/pull/37) 修正「下一次預約」「的記事」框架使正確主題仍漏答的本機問題。`f1266ea428e687102e10e181c02273a1906c119c` 的 27 項 work 測試、16 項 app 測試與獨立審查通過，與新整合基線核對後，head `6735613932927d75c082a22659fcc9bef27356e3` 的 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50700605409)／[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50700605376) 通過，已隔離整合；原生重驗接續進行。規則答案與模型主題分開計分。

`927e5e0` 的[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50703402185)及[整合回歸](https://github.com/pcedison/noteonce-app/actions/runs/50703402207)均成功。同一 `927e5e06761ab047cfdad87e2a78529a41a2f5df` 的雙平台嵌入 bundle 已編譯／核對：iOS unsigned Simulator Release 無 hook 或自有 Metro 的兩次冷開，保留 3 筆虛構資料與相同 UI 資料碼；Android arm64 Debug APK 含 NoteQuery，AVD 離線 runtime 尚待執行。完整舊來源 a1853f9 的另一測試識別 Android 升級包亦已編譯，新舊兩包將在全新空 AVD 驗證。整組離線與獨立升級尚未完成，不能視為同 SHA 候選驗收通過。

環境、測試範圍與缺口見 [Mac 增量證據](evidence/mac-20261221/README.md)及[驗收清單](ACCEPTANCE.md)。既有 debug 混合 JS 增量與本次完整來源建置分列；雙平台完整離線驗收、同識別升級、完整情境與正式識別／App Group 後台核對尚未完成，G01–G60 逐項定義仍缺可追溯來源。[新編 P01–P60 草案](proposals/mac-screen-scenarios-v0.md)未採用，不回填舊統計；[雙機驗收準備稿](plans/mac-dual-device-acceptance.md)尚未安排手機操作。#34 的 JS 匯入圖證據不代表原生套件不含遠端元件或全面零網路，詳見[權限盤點](evidence/mac-20261221/release-audit.md)。AI 原門檻仍是兩次啟動、每次三題原始 intent/topic 全符並核對本機答案／原文；規則答案不抵銷模型 mismatch。未部署、未發布、未啟用外部 AI、推播或付費服務。

## 前次隔離開發進度 · 2026-12-20

**下一步移到 Mac 做原生診斷，暫緩手機驗收。** [v1.1.0-dev.1](https://github.com/pcedison/noteonce-app/tree/v1.1.0-dev.1) 為固定開發版。[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50620456195) 和[整合回歸](https://github.com/pcedison/noteonce-app/actions/runs/50620456261) 通過。

[#30](https://github.com/pcedison/noteonce-app/actions/runs/50620411172) 原生結果 0/6。[#31](https://github.com/pcedison/noteonce-app/actions/runs/50622343358) 採結構化輸出，iOS 模擬器兩次冷啟動均成功，模型回報可用，但三題共六次在原生呼叫處發生 NSError，沒有可採用結果。此分支的瀏覽器、Expo、[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50622343382) 及 Android APK 編譯通過。Android 模擬器未通過。#30、#31 均保留在整合版之外。未簽署通知的 Keychain 錯誤另查。以下進度依時間保留。

[Mac 工程接手指令](MAC-HANDOFF.md) · [固定程式碼](https://github.com/pcedison/noteonce-app/tree/db80a21748196bd6a20e012151cd3633b50cd90c/R1-05)

## 前次隔離整合紀錄

**v1.1.0-dev.1 · 隔離工程整合，不供上架。** [integration/next](https://github.com/pcedison/noteonce-app/tree/integration/next) 已快轉至 db80a21，包含 #17–29 的開發與驗證工作。主線與舊候選保留。回退整合前狀態取 f7f8d97 的新副本。資料庫不可直接降版。

- [#27](https://github.com/pcedison/noteonce-app/pull/27) 修正查詢範圍與品項限制。[#28](https://github.com/pcedison/noteonce-app/pull/28) 裝置 AI 預設關閉，設定允許後仍需手動啟動。[#29](https://github.com/pcedison/noteonce-app/pull/29) 增加容器資料邊界測試。CI 及回歸已通過，詳見[增量證據](ACCEPTANCE.md)。
- [#26](https://github.com/pcedison/noteonce-app/actions/runs/50618900992) 的 iOS 模擬器啟動兩次均回報 ready-apple。Android APK 驗證成功，但模擬器受阻。[#30](https://github.com/pcedison/noteonce-app/pull/30) 另測繁中原生推論，尚未納入本整合點。硬體、正式帳戶及發行皆未驗收。

[Mac 工程接手指令](MAC-HANDOFF.md) · [固定程式碼](https://github.com/pcedison/noteonce-app/tree/db80a21748196bd6a20e012151cd3633b50cd90c/R1-05)

## 以下保留原候選及歷次核對

**v1.0.5 為隔離工程候選，尚未達到正式發布條件。** R1 到 R5 是並行工程領域，均未完整結案。歷史路徑 R1-05 保留供追溯。

| 類別 | GitHub 基準 |
|---|---|
| 工程候選 | [v1.0.5 · a1853f9](https://github.com/pcedison/noteonce-app/tree/a1853f9712fe54a22139ca1e130cb3f066219260/R1-05) |
| 產品變更 | [相對推送前基準新增 42 個檔案](https://github.com/pcedison/noteonce-app/compare/e7636794e3628426bd29bf8f4221084f99de5ef5...a1853f9712fe54a22139ca1e130cb3f066219260) |
| 主線與推送前回滾點 | [e763679](https://github.com/pcedison/noteonce-app/commit/e7636794e3628426bd29bf8f4221084f99de5ef5) · [rollback/pre-r1-05](https://github.com/pcedison/noteonce-app/tree/rollback/pre-r1-05) |

回滾點保留舊主線程式，不能用於回復手機資料。若要撤回產品異動，先從目標版本另開分支，驗證回退後的相容性，再經審查處理。保留既有提交歷史。

## 工程領域

| 領域 | 已有成果 | 尚待驗證或開發 |
|---|---|---|
| R1 資料可靠性 | 儲存重試、防重、備份及還原 | 中文輸入、原生遷移及離線更新 |
| R2 操作體驗 | 首頁、月曆、設定、多尺寸檢查 | 完整情境、讀屏及鍵盤 |
| R3 搜尋與語意 | 本機規則、裝置能力檢查、解析介面與原文核算 | 真機推論、繁中命中率與不可用時的操作 |
| R4 系統整合 | 通知及授權模擬、小工具來源 | 實際送達、系統入口、授權隔離 |
| R5 發布驗收 | 雙平台工程與程式匯出 | 原生編譯、簽署、安裝升級、發布範圍及真人回訪 |

## 每次交接與變更

1. 先讀本頁，用固定提交核對產品與回滾基準。聊天、交接包與本機工作只供參考，未同步的變更標記為待登錄。
2. 以產品版本識別候選，以 R 編號分類工作，以 Q 編號對照驗收。每項工作連結 Issue、分支、提交及 PR，尚未建立者明列待辦。
3. 完成宣告要附測試環境、範圍、結果與證據。模擬、瀏覽器、原生及實機分列。未驗項目不得轉記為通過。
4. 整合或發布前更新本頁及驗收清單，列出版本、固定 SHA、回滾點與已知限制。文件提交不改變產品版本。公開紀錄不含密鑰、個人記事或原始測試資料。

## 追蹤與審查

- [v1.0.5-candidate.1](https://github.com/pcedison/noteonce-app/tree/v1.0.5-candidate.1) 已核對指向 a1853f9。這是工程候選標籤，尚未發布。早期快照沒有補造提交。
- 14 張 [Issues](https://github.com/pcedison/noteonce-app/issues) 已逐項對照 [驗收清單](ACCEPTANCE.md)。原有 26 組通過保留作回歸基準，未因 CI 成功改判任何受阻項。
- [草稿 PR #15](https://github.com/pcedison/noteonce-app/pull/15) 在 ci/v1.0.5-checks 新增唯讀檢查。[首次 Actions](https://github.com/pcedison/noteonce-app/actions/runs/50615367229) 的 baseline、expo 成功，涵蓋重建、啟動替身、Node／React 測試、iOS 與 Android Hermes 匯出。尚未併入候選或主線，未設為強制檢查。非原生安裝或實機驗證。
- [草稿 PR #16](https://github.com/pcedison/noteonce-app/pull/16) 提出產品、主線與回退方案，已核准隔離開發，未授權合併主線。回滾分支與主線未變動。
- ops/record-v1.0.5-candidate-1 僅用於一次性標記，不併入產品。版本標籤的寫入權限與日常唯讀 CI 分離。

## 隔離開發啟動 · v1.1.0-dev.1

- integration/next 自 d206bda 建立，產品基準延續 a1853f9，帶入 PR #15 的 CI，不更新歷史候選。
- [PR #17](https://github.com/pcedison/noteonce-app/pull/17) 實作裝置端問題解析及原文查詢。1ea4dc6 前測兩項失敗，修正後 11 項本地測試通過。模型僅解析問題，不接外部服務。原生模型實測仍待驗。
- [PR #18](https://github.com/pcedison/noteonce-app/pull/18) 恢復 31 項虛構資料回歸。d31108f 已通過基線和 Expo 匯出，瀏覽器選擇器待修，原生編譯進行中。未關閉任何驗收案例。

## 電腦端整合 · f7f8d97

- [隔離整合點](https://github.com/pcedison/noteonce-app/commit/f7f8d9771b6974ce29c2490a867ae54aac5e2987) 包含 PR #17–21 的變更。4d94c3c 修正瀏覽器使用已隱藏的搜尋按鈕。#19 增加待辦預覽、取消與確認復原。#20 修正快速重排可能漏掉取消或授權的兩項失敗。#21 增加四類回歸及環境預檢。
- [電腦 CI](https://github.com/pcedison/noteonce-app/actions/runs/50617737680) 與 [回歸工作](https://github.com/pcedison/noteonce-app/actions/runs/50617737722) 通過。32 項虛構操作、25 項模擬檢查、5 種寬度。固定題 10,000 筆命中 244 筆，50,000 筆命中 1,220 筆，兩組漏答及誤答皆零。未測任意問題準確率。這些測試互有重疊，不與 Q01–40 加總。
- 先前原生工作發現小工具使用 iOS 17 API 及 Nano 要求 API 26，#22 處理隔離建置相容性。#23 將實驗識別、通知、連接埠及新資料庫與舊候選分開。原生建置、硬體模型、安裝與升級仍需驗證。不得將測試結果解讀為可上架。

## 裝置 AI 與原生驗證進展

- [#24 離線恢復](https://github.com/pcedison/noteonce-app/actions/runs/50618291959) 的隔離瀏覽器強制關閉重開及自動無障礙檢查已通過。不能替代原生升級或讀屏操作。
- [#23 建置](https://github.com/pcedison/noteonce-app/actions/runs/50618081851) 的 iOS 模擬器編譯成功。Android assembleDebug 成功，但隨後檢查錯誤目錄，整項失敗。[#26](https://github.com/pcedison/noteonce-app/pull/26) 改讀 APK 內的 DEX 並加上兩次啟動檢查。Android 實驗版最低 API 26，首發支援範圍待定。
- [#25](https://github.com/pcedison/noteonce-app/pull/25) 新增無內容的模型狀態檢查。[#27](https://github.com/pcedison/noteonce-app/pull/27) 修正日期範圍與模型省略品項，修前 3 項失敗，修後 19 個本機查詢測試通過。[#28](https://github.com/pcedison/noteonce-app/pull/28) 加入裝置端選擇開關，預設關閉。尚需驗證原生模型、撤銷、實機及更新。以後續記錄為準。

## v1.1.0-dev.1 固定點與模型阻塞

- [開發標籤](https://github.com/pcedison/noteonce-app/tree/v1.1.0-dev.1) 指向 db80a21748196bd6a20e012151cd3633b50cd90c。[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50620456195) 及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50620456261) 通過，原生工作由獨立功能分支驗證。
- [#30 原生工作](https://github.com/pcedison/noteonce-app/actions/runs/50620411172) 兩端編譯成功，Android 僅驗 APK。iOS 模擬器兩次啟動可讀取裝置模型狀態，購買、預約、一般記事共 6 次均回到本機規則，採用 0/6，驗證失敗。另有未簽署環境的通知 Keychain 權限錯誤，和模型失敗的因果關係未確定。不得將狀態可用視為 AI 完成。
- [#31](https://github.com/pcedison/noteonce-app/pull/31) 在隔離分支試驗結構化產生與失敗分類，未修改固定版本。
