# NoteOnce 工程進度

本專案以 GitHub 為唯一正式工程進度來源。[固定入口](https://github.com/pcedison/noteonce-app/blob/engineering/status/STATUS.md) · [驗收清單](ACCEPTANCE.md) · [進度異動紀錄](https://github.com/pcedison/noteonce-app/commits/engineering/status/STATUS.md)

## 2026-12-20 核對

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
| R3 搜尋與語意 | 本機規則、核算與原文回查 | 裝置能力偵測、語意模型與降級 |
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
