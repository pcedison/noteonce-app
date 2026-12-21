# v1.1 離線核心第二輪桌面證據

2026-12-22，來源 [d097bd87e4b06ff6eca86f1f63d9abce785cbbb2](https://github.com/pcedison/noteonce-app/tree/d097bd87e4b06ff6eca86f1f63d9abce785cbbb2)。macOS arm64、Node 24、Chromium 140.0.7339.16、台北時區、虛構資料。見 [兩份 HTML 的 SHA256、逐輪結果及測項](results.json)、[查詢量測](perf.json)、[前版矩陣](../core-50c1117/matrix.csv)。前版結果獨立保存，未累加。

## 本輪修補與失敗

- [#59](https://github.com/pcedison/noteonce-app/pull/59) 修前 Q06 週日首欄、Q07 預覽六筆不合規。改為週一首欄、每日筆數、十二個月的各月總數、預覽四筆。回歸含閏日、跨年、狀態不變。見桌面 [月曆](month.png) 與 [月份選擇](twelve-months.png)。
- 2472963 [首次 CI 失敗](https://github.com/pcedison/noteonce-app/actions/runs/50868050303/job/157007278205)。320、390 寬度各 10 個日期按鈕名稱不符，單獨隱藏數字仍失敗。改由按鈕內容提供日期與總數，避免重讀。原 axe 規則不變，10 組畫面、16 組外觀與鍵盤焦點重驗無報錯。沒有實際 VoiceOver、TalkBack。
- lab 宿主原測試直接套用核心版時兩端均找不到已移除的 src/query。保留 lab 測試，另用 [核心宿主測試](probes/core.test.cjs) 拒絕任何未列入的模組、確認舊模型訊息無回覆並保留通知確認、取消、舊回覆、選檔與重開測試。核心宿主 3 項及本機通知與檔案傳輸 19 項通過。#33 使用 JS 套件實際依賴圖、原生替身，套件根入口仍可重現註冊，App 匯入未觸發。未檢查手機 Keychain 或實際送達。

## 重現及限制

1. 依 [核心產生方式](https://github.com/pcedison/noteonce-app/blob/d097bd87e4b06ff6eca86f1f63d9abce785cbbb2/R1-05/OFFLINE-CORE.md) 產生全新 host。ci/core_profile.py 新裝、同來源 lab 升級、瀏覽器配額拒寫與重試通過。未填滿主機。將同版 regression 與 tools 置於隔離的 R1-05 下，以 host/source/trial.html 為 R1-05/index.html。依 [上一輪程序](../core-50c1117/README.md) 重跑，另測五尺寸流程、快速輸入、合成組字與 G27 原句及 #11、#16 的時間及未知欄位。lab 的 25 項模擬另列，不能代表核心版或 OS。
2. 把 probes 的 independent.py、move.py、verify_entry.py 放入該 regression 目錄並從該目錄執行，保留來源 proof/migration.json。I1 另按來源核對日期排序、原文、完成狀態、建立時區及原日，F1 核對移日、保留狀態與主題，W1 比完整庫。三組預覽未變更、確認重載、再匯出與復原一致。未涵蓋所有舊版未知欄位、私人標誌、提醒及例外組合。刪除復原、批次移日、單筆移日各自終止後重開，完整 baseline 與 committed checkpoint 相符。
3. 在隔離根目錄執行 python3 probes/cold_probe.py host/src/r105.json。只對 PID 和唯一暫存 profile 核對成功的自建 Chromium 終止。新增 20、勾選 20，各用獨立空庫。確認狀態被測試端觀測至發出終止前 4.07～10.27 ms，非程序死亡時間。40 次完整 baseline 一致，勾選另核對 committed checkpoint。不得抵扣 #39 雙端各至少 20 次。
4. 從來源 qa 複製 alerts、notification-imports、transfer 的 test.cjs 與 probes/core.test.cjs 到 host/qa，於 host 以鎖定依賴跑 node --test qa/*.test.cjs。原 lab 另測。實際裝置、原生權限、系統選檔、通知、舊入口、同識別升級與簽署未驗。
5. 1 千、1 萬、5 萬筆合成短文各 20 次提交，P50／P95 分別 14.5／16、58／63、162.5／171 ms。各一次新程序啟動至 ready 為 149、180.6、215.8 ms。最大提交後 JS heap 採樣 190447596 bytes。無原生或整機峰值。實驗期間有其他桌面測試，數值只供比較。

[PR CI](https://github.com/pcedison/noteonce-app/actions/runs/50868534369) 與 [回歸](https://github.com/pcedison/noteonce-app/actions/runs/50868534263)。Expo 涵蓋 lab 匯出。native 跳過。仍依 [RC1 決議](../../RC1.md) 阻擋凍結。

## 合併後獨立重測

[26c747ebaec04ef9031ea6bd2e25bd416797aea9](https://github.com/pcedison/noteonce-app/commit/26c747ebaec04ef9031ea6bd2e25bd416797aea9) 與 d097bd8 目錄樹同為 49c53eb9648e049c47113cd4226d5932e92bc02e。PR 五項檢查通過，native 跳過。合併後另取乾淨工作樹，重跑 ci/verify.sh、ci/core_profile.py、核心版 22 項 Node 測試通過。重新產生兩份 HTML，trial 與嵌入 JSON 分別逐位元組一致。[合併版獨立冷開](merged-cold.jsonl) 新增及勾選各 20 次，40 次全庫一致，3.72～5.93 ms。仍以 PR 來源記錄分層表，兩輪不累加。

合併後工作流另見 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50869761003) 與 [回歸](https://github.com/pcedison/noteonce-app/actions/runs/50869761091)。沒有 APK、iOS 包、原生結果或發布授權。
