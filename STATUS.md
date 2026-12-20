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

目前以此提交建立追蹤起點。早期獨立快照未逐版補建，逐案 Issue、PR、自動測試與版本標籤尚待建立。
