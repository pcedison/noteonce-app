# noteonce 極簡記事 · v1.1.0-dev.1

歷史目錄名稱 R1-05 僅用於保持建置路徑相容。[工程進度](https://github.com/pcedison/noteonce-app/blob/engineering/status/STATUS.md) · [驗收清單](https://github.com/pcedison/noteonce-app/blob/engineering/status/ACCEPTANCE.md)

開發中，僅用虛構資料。[離線展示頁](index.html) 可使用規則及待辦預覽。裝置模型需含 NoteQuery 的獨立安裝版，Expo Go 和離線頁無法驗證模型。新測試識別為 invalid.noteonce.lab.r110，連接埠 8110，與舊庫分離。套件鎖檔沿用 1.0.5 的相依版本。原生測試設定使用 1.1.0。不得覆蓋舊安裝或使用正式帳戶。

## 從儲存庫根目錄重現

在乾淨副本執行，使用 Node 24、Python 3、Git。先核對 SHA，再在隔離副本重建。Linux 使用 bash ci/verify.sh。macOS 使用 bash ci/preflight.sh，再依 .github/workflows/noteonce-ci.yml 的對應平台步驟執行。ci/refresh.sh 僅供修改來源後重新產生衍生檔，不能代替校驗。

## 操作及驗收界線

- 搜尋 → 問一句，試「上個月買燕麥奶一共花了多少」。僅採計已確認事件，未填金額另列。點選結果可回查原文。
- 裝置模型預設關閉。在「設定 → AI 與隱私」允許後，按「用裝置 AI 理解問題」才傳遞本次問題到本機原生模組。回傳僅允許意圖與問題中出現的主題。模型無權接觸記事庫、執行動作或決定金額。無法解析或裝置不支援時保留規則結果。不可據此宣稱所有問法皆可辨識。
- 「今天還有哪些待辦」可預覽今日的非私人非週期項目。選取後再確認，驗取消、復原及重新開啟。
- 交易、外部授權皆為隔離替身。禁止正式付費、外部同步與正式發布。
- 回退至標籤 v1.0.5-candidate.1 請另取新的目錄及舊版隔離庫。保留目前庫及校驗過的匯出，不向下覆寫。
