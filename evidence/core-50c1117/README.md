# v1.1 離線核心桌面驗收

2026-12-22，測試來源 [50c1117b7cd3cd088e966f700c4a2678ea2b83fe](https://github.com/pcedison/noteonce-app/tree/50c1117b7cd3cd088e966f700c4a2678ea2b83fe)，macOS arm64、Node 24、Chromium 140.0.7339.16、台北時區、虛構資料。詳見 [量測](results.json)。測試來源與合併提交分列。沒有 APK、iPhone 安裝包或原生截圖。

## 修補與反例

- [#55](https://github.com/pcedison/noteonce-app/pull/55) 量測完整快照，三種庫各 20 次提交。快照大小按 UTF-8 位元組，JS heap 為提交後最大採樣，冷開從啟動新 Chromium 程序至 ready，每組一次。短記事結果不可外推到長篇、原生配額或整機峰值。
- [#56](https://github.com/pcedison/noteonce-app/pull/56) 修前兩個模擬宿主在未確認時清除回應 1 次，預期 0。現由頁面確認日頁後才消耗同一筆，忙碌時可重試或取消，過期回覆不得清除新通知。仍需真通知、多次點擊、鎖屏與程序回收。佇列在記憶體，跨程序只能依 OS 最後回應。
- [#57](https://github.com/pcedison/noteonce-app/pull/57) 「虛構茶樣寫了什麼？」純規則原回零筆，修後僅命中兩筆非私人記事。限定詞及時間限制另驗。G27 原句「上次提醒我去拿包裹是哪一天？」另測 320、393 寬度，來源依序為 #11、#16，核對寫下 12/09 10:22、排定 12/10 18:00、勾選 19:12、送達與實際完成未知，點回 #11 原日且資料不變。合成組字未提前提交，提醒被阻擋，結束組字後送出一次、頁面重載仍一筆。
- [#58](https://github.com/pcedison/noteonce-app/pull/58) 沿用原測試庫及提醒，新裝與同來源 lab 切換到核心版均無模型請求，舊同意偏好不啟用模型。僅用拋棄式瀏覽器來源觸及 localStorage 配額，拒寫保留文字及舊庫，釋放合成占位資料後連按重試只新增一次。無實體磁碟填滿測試。真實升級及舊 Widget、捷徑安全失效仍待驗。

## 重現與判讀

1. 取上述完整提交的乾淨副本，依 [核心版說明](https://github.com/pcedison/noteonce-app/blob/50c1117b7cd3cd088e966f700c4a2678ea2b83fe/R1-05/OFFLINE-CORE.md) 產生新目錄，執行 ci/core_profile.py。裸頁與嵌入頁 SHA256 分列。
2. 另以同一來源的 regression 目錄及核心版 source/trial.html 作為其上層 index.html，執行 durability、resilience、checkpoint_scale、audit、extended、more、safety、perf、accessibility 等。測試名 q21native 實為瀏覽器合成來源，未操作真機。I1、F1、W1 另驗選檔預覽不落地、確認、重載、匯出回讀等於轉換結果及復原回原始庫。轉換結果由相同轉換器生成，仍需獨立舊版真值和覆蓋安裝驗證。
3. 另在核心嵌入 HTML 執行 40 個獨立新 profile，固定 HTTPS 測試來源，攔截網路，僅替代原生訊息接收端。各新增一筆，奇數輪再勾選。觀測 ready、提交結束與 baseline 後，核對自建瀏覽器 PID 與 profile 再立即終止。延遲由測試端讀到確認起算至發出終止前，非實際程序死亡時間。冷開比完整 baseline、筆數、文字及勾選，勾選組另核對已提交 checkpoint。這些次數不抵扣 #39 的 Android 與 iOS 各 20 次。
4. [#39](https://github.com/pcedison/noteonce-app/issues/39) 保留 927e5e0 失敗及 3c59758 復原歷史。原生建置空間不足。未啟動外接試驗、模擬器或簽署。首發必要項仍以 [分層表](../../RC1.csv) 及 [RC1 決議](../../RC1.md) 判斷。

## 整合後複核

[#58 合併](https://github.com/pcedison/noteonce-app/commit/f6311451b33267e36a7c1caaca56c95fbaaf6270) 的兩個父提交是 2e8121b、50c1117。整合樹與受審來源相同。重跑 baseline、宿主 QA 22 項與核心新裝、升級、真實瀏覽器配額測試通過。另以整合版重產的嵌入頁在 40 個獨立 profile 重跑，新增、勾選各 20 次，全庫一致，確認觀測至終止前 4.04～9.14 毫秒。兩輪獨立，不累加或轉作手機成績。

[PR CI](https://github.com/pcedison/noteonce-app/actions/runs/50866913773) 與 [PR 回歸](https://github.com/pcedison/noteonce-app/actions/runs/50866913784) 通過。native 跳過。Expo 匯出涵蓋 lab，核心版檢查涵蓋來源產生及 Chromium，未宣稱原生包通過。#55 與 #57 的部分整合推送 CI 因相鄰推送取消，保留執行歷史，均未採為成功。
