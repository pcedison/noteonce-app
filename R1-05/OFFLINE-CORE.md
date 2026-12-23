# v1.1 離線驗收工程

從受審查的乾淨提交執行 `python3 R1-05/core_profile.py <全新目錄>`。記錄來源 SHA、輸出的 trial 與 Device HTML SHA256。目標不得已存在。此步只產生測試來源，不執行 npm、原生 prebuild、簽署或安裝。一般 lab 仍保留原生模型及系統入口供隔離調查，不能作為首發包。

核心版沿用測試識別、儲存命名空間與提醒排程。只複製必要的宿主、檔案、通知及內嵌頁面，移除模型載入及訊息處理、外部授權與交易展示、Widget 設定、舊網址監聽及捷徑。先前偏好不會啟用模型。保留虛構資料測試工具，禁止用於正式發行。

執行 `python3 ci/core_profile.py` 驗證獨立新裝與沿用相同 Chromium 來源時的舊資料、已允許偏好、原文查詢、通知導航、儲存配額拒寫和連按重試。只在拋棄式來源占用有限 localStorage 配額。執行 `bash ci/core_regression.sh` 以同一份核心頁面跑資料可靠性、恢復、備份與介面回歸，CI 的 `core` 工作執行相同指令。未測原生升級、鎖屏、實際通知、已釘選舊入口及簽署。

原生階段須另核對套件鎖、生成的 Android Manifest、iOS targets 與 entitlements，拒絕非預期權限、Widget、模型或捷徑。

`expo prebuild` 會套用 `local-only.cjs`。它移除 iOS 遠端推播權限、Android 網路權限與 Firebase 訊息入口，並取消 Release 的除錯金鑰簽署。本機排程用的接收器保留。`python3 ci/core_native.py` 會生成兩平台專案並核對宣告，不編譯也不簽署。Debug 疊加層仍會加回 `SYSTEM_ALERT_WINDOW` 與明文流量，判定隱私須看 Release 合併產物。
不要執行 lab 的 native/prepare.cjs。禁止使用預設 debug 金鑰簽署 Release。新安裝與同識別覆蓋都要驗舊入口失效及全庫一致。
