# 首發阻擋與範圍決策

> 2026-12-28 #117～#121 已整合至 80538d60。仍阻擋 RC1：一、正式簽署與兩支手機的實機驗收尚未開始。二、**iOS 27 的提醒要用真 iPhone 確認**，模擬器排不進去。三、實機要特別看三件模擬器上各出現一次、原因未確認的事：App 完全關閉後點通知沒有打開 App；編輯時按「明天」日期沒有變；第一下點擊沒有反應。首發不含 AI 與語音記事（負責人 12-28 決定）。

> 2026-12-27 #114 已整合至 d980818。Android 離開再打開後讀屏讀不到的問題已修，實機仍要用 TalkBack 看。新增一項待查：iPhone 模擬器有一次按了打勾沒有反應，原因未確認，**實機驗收要特別看按鈕有沒有漏**。

> 2026-12-27 #112 已整合至 a8a90e53。仍阻擋 RC1：一、正式簽署與兩支手機的實機驗收尚未開始。二、iOS 27 模擬器上提醒排不進去，推測是模擬器的問題，**送審前一定要用 iOS 27 的真 iPhone 確認**。三、讀屏資料偶爾和畫面不一致，實機要用 VoiceOver 與 TalkBack 看。

> 2026-12-27 #109 已整合至 f911ffaa。仍阻擋 RC1：一、正式簽署與兩支手機的實機驗收尚未開始。二、模擬器上曾有兩次讀屏資料和畫面不一致，重跑通過，原因未確認，實機要用 VoiceOver 與 TalkBack 看。三、外部健檢結果還沒回來。

> 2026-12-27 #107 已整合至 5f57f134。仍阻擋 RC1：一、#109（存檔中按復原救錯則、存檔中打的字不見）待測試與合併。二、正式簽署與兩支手機的實機驗收尚未開始。

> 2026-12-26 五色版已整合至 d4c3427c。仍阻擋 RC1：一、存檔的瞬間與剛打開月曆時，按鈕會沒有反應，修正在 #107，待測試與合併。二、正式簽署與兩支手機的實機驗收尚未開始。

> 2026-12-26 夜藍版已整合至 c8a7dc84。仍阻擋 RC1：一、正式簽署與兩支手機的實機驗收尚未開始。二、iPhone 模擬器上，App 剛打開後的第一下點擊曾經沒有反應，專門實驗 66 次未重現，原因未明，實機驗收時要特別看。

> 2026-12-25 三語言版已整合至 3650cb5f，下一則的 Android 時間欄位已由 #99 修正，#33、#39 已結案，#67 已有逐格畫面。仍阻擋 RC1：一、正式簽署與兩支手機的實機驗收尚未開始。二、iPhone 時效性通知在專注模式的效果、讀屏實際操作、注音選字，都要實機。三、Apple 公司帳號審核中。

> 2026-12-25 新增阻擋：繁體中文 Android 的提醒時間看不出上午與晚上，修正在 #99。#39 的條件已在合併提交 316cb4d 上達成，待負責人結案。

> 2026-12-25 #96 已整合至 316cb4dd60f1212d8d48fe212e658d3c5965ce6c，上一則的第一、二項已補齊模擬器證據，見 [雙平台模擬器證據](evidence/native-rc-20261224/README.md)。仍阻擋 RC1：一、正式簽署與兩支手機的實機驗收尚未開始。二、iPhone 時效性通知在專注模式的效果、讀屏實際操作、注音選字，都要實機。三、#67 還缺暖啟動與首次可操作時間。

> 2026-12-25 [雙平台模擬器證據](evidence/native-rc-20261224/README.md)　七支首發 PR 已整合至 66dba5bc2c01f7f87931b958244bebaaaf3f7740。仍阻擋 RC1：一、該提交本身的原生整輪結果未出，#39 要等兩端各 20 次在同一提交完成。二、#96 的正式識別與準時提醒未合併，合併後內容改變，要全部重測。三、#67 沒有分列暖啟動與首次可操作時間。四、P0 案例仍有電腦上能驗的子項未完成，見 [分層表](RC1.csv) 各列。五、實機全部未測，正式簽署未定。「網頁程序被收回」已由 #93 修正，不再阻擋，實機 TalkBack 列為必測。

> 2026-12-23 #73～#78、#80 已整合至 4d679f5f。仍阻擋 RC1：雙端同一提交的原生驗證（#39、#67）、App 內副本 #82 的原生效果、#79 的 Release 設定。

> 2026-12-23 [接手健檢與資料可靠性修補](evidence/opus-20261223/README.md)　新發現新增中斷後整庫永久唯讀的 P0，修補與恢復路徑見 #73～#80，均待審。全部為桌面證據，#39、#67、#33 保持開啟，RC1 未凍結。

> 2026-12-22 [iOS 匯入後快速終止與啟動畫面複查](evidence/postimport71/README.md)　舊包 7e45412 重新勾選及改名合併每日重複兩次冷開一致。PR #71 修正載入前範例日期。#39、#67 原生驗收尚未完成，RC1 未凍結。

> 2026-12-22 [啟動畫面修正及量測程序](evidence/startup69/README.md)　PR #69 已整合至 35aed98c072d627608a4d0ce7ca9be34bd210049。#67 原生效果、冷暖開及首次操作仍待驗。#39 尚未補齊，RC1 未凍結。舊包不計入新提交。

> 2026-12-22 [原生追驗](evidence/native67/README.md)　Android 搜尋冷開及重查通過。iOS 匯入與勾選變更保留，啟動白畫面另追蹤 #67。#39 未關閉，RC1 尚未凍結。

> 2026-12-22 [既有包補驗](evidence/rc1-7e45412/README.md)　7e45412 桌面補驗拒寫、雙頁衝突、匯入中斷、20,001 筆往返及回歸。Android 074501e 十次快速停止冷開相符。iOS 7e45412 回復後勾選冷開相符。分版記錄，#39 與 RC1 仍待驗。

> 2026-12-22 [原生補驗](evidence/rt62/README.md)　iOS Simulator 7e45412 完成 #39 空庫快速終止冷開 20／20、同版覆蓋與本機備份往返。Android 備份往返使用同樹的 074501e，仍需同 SHA 重驗。#39 保留，RC1 尚未凍結。

> 2026-12-22 更新　[PR #62](https://github.com/pcedison/noteonce-app/pull/62) 已合併至 7e4541234dd3f568185f4cbc4f7cc60915517125。Android 本機測試包已驗證安裝、離線冷開、快速終止與提醒停用修復。見 [分版本證據](evidence/android-22c3b0a/README.md) 及 [分層表](RC1.csv)。#39 尚缺 iOS 與同提交雙端核對。RC1 未凍結。以下舊紀錄保留供追溯。

> 2026-12-22 已整合 #55～59 至 [26c747ebaec04ef9031ea6bd2e25bd416797aea9](https://github.com/pcedison/noteonce-app/commit/26c747ebaec04ef9031ea6bd2e25bd416797aea9)。見 [最新桌面證據](evidence/calendar-d097bd8/README.md) 與 [分層表](RC1.csv)。37 列部分通過、78 列受阻、155 列未測。#39、原生建置容量、同版雙端安裝與升級驗證仍阻擋 RC1。下一步先複核建置資源，再按 Android、iOS 順序驗證。舊版紀錄不併計。

> 2026-12-22 以 [RC1 決議](RC1.md) 及 [分層紀錄](RC1.csv) 為準。未達標進階模型與系統入口、外部授權及 G45、同步與交易已准延後。安全回歸保留。#39 仍阻擋。尚未凍結。

2026-12-22 · [工程 bd5d290](https://github.com/pcedison/noteonce-app/tree/bd5d290599695a35c289953543f71b1f6d8793dc) · [計畫](RELEASE-PLAN.md) · [驗收清單](RELEASE-CHECKLIST.md) · [阻擋項](RELEASE-BLOCKERS.md) · [雙機操作](DEVICE-ACCEPTANCE.md)

## 判定

**禁止建立 RC1 或安排雙機。** 分母為原始 40 個 Q。按完整同版、雙端或指定環境判準，P0 尚有 27 項、P1 尚有 13 項待補證。這裡沒有把尚待實機的部分列成電腦測試失敗。先完成所有可以在電腦驗證的 P0，再將僅真機可做的步驟移交同版 RC1。

| 優先級 | 既有明確缺口 | 本次結果與退出條件 |
|---|---|---|
| P0 | Q03／[#39](https://github.com/pcedison/noteonce-app/issues/39) 新庫快速關閉 | [#40](https://github.com/pcedison/noteonce-app/pull/40) 的[舊版原生證據](evidence/mac-20261221/durability-native-3c.md)及本版 11 組 Chromium 通過。需本版兩平台新庫，成功後立刻關閉、重開逐位元或逐欄比對，另驗真實 I/O 失敗。保留歷史失敗。 |
| P0 | Q02 輸入 | [舊版注音紀錄](evidence/mac-20261221/ime-and-entrypoints-3c.md)與合成 composition 不足。兩平台中文實際組字、連按、草稿與游標。 |
| P0 | Q16、17 | [本機通知修正](https://github.com/pcedison/noteonce-app/pull/34) 後仍須新版本 OS 排程、撤權、私密、鎖屏、點擊回原日及取消後不送達。 |
| P0 | Q21、22、36、37 | 缺同版雙端離線、實際覆蓋及來源矩陣。先驗模擬器、測試識別與簽署可用性，保留舊庫和回退副本。 |
| P0 | Q31、32 | 撤權、換帳、失效引用與交易恢復限隔離。缺正式服務證據，不得啟用真服務來補測。若產品決定不交付，記錄不適用的子項，仍要驗拒絕與資料隔離。 |
| P1 | Q29、38 | Apple 原始模型未過、Android 模型不可用、iOS Widget 冷點失敗。見下方。 |
| P1 | Q34、35、40 | 規格已齊，待原生連續巡覽、無障礙與跨日真人回訪。 |

其餘 Q 按清單逐項重測。[#53](https://github.com/pcedison/noteonce-app/pull/53) 的兩尺寸瀏覽器原句及來源已通過，Q25 還要確認完整手機時間線。G17 預覽筆數、G18 週起點、G19 年月統計等差異照 #52 保留。不得因首發排序刪除原稿要求。

## 最新工程證據

[CI](https://github.com/pcedison/noteonce-app/actions/runs/50858920122) 與 [回歸](https://github.com/pcedison/noteonce-app/actions/runs/50858920300) 成功，原生工作跳過。從整合提交獨立取出 R1-05 執行 [本機紀錄](evidence/release-bd5d290.json)。Node 42 項、Chromium audit 19、extended 8、more 4、safety 1，以及 durability 11 項。這些檢查有交集，不能合計為 Q 通過數。durability 只關閉專屬的一次性瀏覽器程序。

## 環境與實機限制

內建可用約 9 GiB，過往原生建置受磁碟及記憶體壓力中斷。外接 4 GiB APFS 試驗只驗檔案系統、Git 和本機依賴，未驗整套 Xcode 或 Android 建置。禁止用外接標稱容量當內建可用量。尚未核准移動或刪除其他資料。安全工作量、監控及停止規則見雙機文件。

## 進階功能原始判準與歷史提案

- 保留 [#30](https://github.com/pcedison/noteonce-app/pull/30)、[#31](https://github.com/pcedison/noteonce-app/pull/31)、[#36](https://github.com/pcedison/noteonce-app/pull/36)、[#38](https://github.com/pcedison/noteonce-app/issues/38)、[#41](https://github.com/pcedison/noteonce-app/pull/41)、[#43](https://github.com/pcedison/noteonce-app/pull/43)。Apple 歷史 8/12 仍不合格。原三題每輪冷開，兩輪各三題的原始 intent 與完整 topic 必須全符，本機答案與來源另核。追蹤 NSError、notReady 及能力差異。A 原始解析、B 確認後、C 規則降級、D 觸發率及誤漏、E 證據一致性分開。確認只在可驗歧義下使用，不靠自報信心。
- Android [舊 SDK 狀態](evidence/mac-20261221/sdk-observation-1222.json) 為 UNAVAILABLE。無模型時明示、可用基本查詢、保留原文、無外部請求。[#44](https://github.com/pcedison/noteonce-app/pull/44) 的診斷與模型成功分開。
- [iOS Widget](evidence/mac-20261221/ios-widget-3c.md) 的首次冷點未喚起 App。URL 輔助成功不能替代。Android [舊版實際捷徑](evidence/mac-20261221/android-shortcut-80922.md) 已修，仍須同版回歸。
- 方案一保留功能並等通過。方案二待 Marcus 明確批准後，首發不提供未通過的進階入口，保留本機搜尋及可驗的規則查詢。須另開 PR 驗證不出現誤導、無殘留權限要求、升級資料不變及舊入口安全失效。歷史失敗仍列未過，兩方案都不降低原門檻。
