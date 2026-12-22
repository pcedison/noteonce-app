# iOS 啟動修正與驗證邊界

[產品 PR #69](https://github.com/pcedison/noteonce-app/pull/69)，修正分支 c3c94ee9d14614258d6261daaac6d5987cf7c209。參見 [舊包取樣](../native67/README.md) 及 [冷暖開和操作驗證程序](PROTOCOL.md)。

## 調查及修改

- 原包 Info.plist 指向 SplashScreen，編譯後的 storyboard 參照 SplashScreen 圖片。現有 Expo 產生範本只見 AppIcon 資產，原專案也沒有宣告啟動圖插件。這可以解釋原生等待期間缺乏品牌內容。尚未藉修正包驗明實際白屏長度及系統影響。
- WebView 載入期間原先只有宿主小字，無記事區等待提示。加入覆蓋提示避免提早操作。宿主在未收到合格 ready 之前維持等待，unconfirmed 允許進入頁面處理復原。25 秒逾時或內容程序失敗時顯示重新載入提示，仍須先確認草稿風險。
- 鎖定 Expo SDK 58 對應的 expo-splash-screen 58.0.15，使用既有圖示和同一背景，保留插件預設於 React Native 內容出現後自動隱藏的行為。離線核心允許清單與 CI 同步限制插件參數。沒有修改儲存協定或停用資料完整性核對。

## 證據

1. 新增測試修前出現三個失敗，分別為缺少原生設定、iOS 與 Android 缺載入提示。修後 Node 24 的 qa/*.test.cjs 共 29 項通過。含宿主替身、無效回條、逾時、內容程序中止、重載及無法核對時的救援入口。以腳本核對 SHA256SUMS、內嵌頁及實際套件的 storyboard 轉換輸出。此層不驗證安裝包。
2. 舊版 7e45412 嘗試在專用模擬器已開機穩定後量測。進入系統設定準備測試時可用容量接近暫停線且記憶體壓力轉黃，在啟動 NoteOnce 前已安全中止。這輪未產生 App 冷啟動、暖啟動或首次操作時間。
3. 原生修正包尚未驗證。保留 #67、#39 及 RC1 阻擋，雙端同提交須重驗。前輪結果留作歷史證據。

## 合併確認

產品整合提交 35aed98c072d627608a4d0ce7ca9be34bd210049。PR 及分支兩組檢查各五項通過，包括 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50963432568) 和 [回歸](https://github.com/pcedison/noteonce-app/actions/runs/50963432559)。native 依現有工作流分支條件跳過。Expo 匯出與原生啟動驗收需分開記錄。
