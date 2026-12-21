# 首發驗收清單

> 2026-12-22 已整合 #55～59 至 [26c747ebaec04ef9031ea6bd2e25bd416797aea9](https://github.com/pcedison/noteonce-app/commit/26c747ebaec04ef9031ea6bd2e25bd416797aea9)。見 [最新桌面證據](evidence/calendar-d097bd8/README.md) 與 [分層表](RC1.csv)。37 列部分通過、78 列受阻、155 列未測。#39、原生建置容量、同版雙端安裝與升級驗證仍阻擋 RC1。下一步先複核建置資源，再按 Android、iOS 順序驗證。舊版紀錄不併計。

> 2026-12-22 以 [RC1 決議](RC1.md) 及 [分層紀錄](RC1.csv) 為準。未達標進階模型與系統入口、外部授權及 G45、同步與交易已准延後。安全回歸保留。#39 仍阻擋。尚未凍結。

2026-12-22 · [工程 bd5d290](https://github.com/pcedison/noteonce-app/tree/bd5d290599695a35c289953543f71b1f6d8793dc) · [計畫](RELEASE-PLAN.md) · [驗收清單](RELEASE-CHECKLIST.md) · [阻擋項](RELEASE-BLOCKERS.md) · [雙機操作](DEVICE-ACCEPTANCE.md)

## 採計方法

舊表 P0 共 27 項，18 通過、9 受阻。P1 共 13 項，8 通過、4 受阻、1 未測。此為 26／13／1 歷史統計。38／18／4 為舊 G 操作覆蓋。兩者都不移植到新候選。此表的待驗是缺完整同版證據，並非全部測試失敗。新增 #39 併入 Q03，不另外加一。#33 併入 Q16／Q17。

[原 G 規格與 58fc9e2 差異](plans/green-v1/screens.md) · [原 Q 操作及判準](plans/green-v1/acceptance.csv) · [本版電腦證據](evidence/release-bd5d290.json) · [歷史驗收](ACCEPTANCE.md)

## Q01～Q45

順序 1 至 5 對應計畫。後移建議未獲核准前不減少門檻。Q29 的無模型降級與 Q38 既有入口安全仍為首發必驗。後移部分分見阻擋清單。Q41～45 為延伸，獨立於原 40 項。

| 案例 | 原級別 | 工作線／順序 | 功能 | 建議分類 | 原結果 | 本版尚缺 | 追蹤 |
|---|---|---|---|---|---|---|---|
| Q01 | P1 | R2／3 | 乾淨首次 | 首發必須完成 | 通過 | 乾淨安裝無預設資料、強制登入或權限 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q02 | P0 | R2／1 | 中文輸入 | 首發必須完成 | 受阻 | 注音選字、軟鍵盤送出及背景草稿實機 | [#1](https://github.com/pcedison/noteonce-app/issues/1) |
| Q03 | P0 | R1／1 | 落地與重試 | 首發必須完成 | 通過 | 未匯入庫立即終止重開、故障重試及完整庫 | [#39](https://github.com/pcedison/noteonce-app/issues/39)、[#40](https://github.com/pcedison/noteonce-app/pull/40) |
| Q04 | P0 | R1／1 | 跨日草稿 | 首發必須完成 | 通過 | 跨午夜游標及原目標日 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q05 | P1 | R2／3 | 週與日 | 首發必須完成 | 通過 | 切週、滑動與按鈕等價 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q06 | P1 | R2／3 | 月與年 | 首發必須完成 | 通過 | 閏年、跨年與月總數 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q07 | P1 | R2／3 | 附近日期 | 首發建議完成 | 通過 | 翻閱返回，不變更記事 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q08 | P1 | R2／3 | 設定與回顧 | 首發建議完成 | 通過 | 設定回原日與回顧關閉 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q09 | P1 | R2／3 | 勾選與印章 | 首發必須完成 | 通過 | 非空全勾才蓋章，取消即撤 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q10 | P0 | R1／2 | 文字與日期 | 首發必須完成 | 通過 | 取消編輯、移日與提醒原值 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q11 | P0 | R1／2 | 跨日整理 | 首發必須完成 | 通過 | 順延候選、故障及原序復原 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q12 | P0 | R1／2 | 批次動作 | 首發必須完成 | 通過 | 排序後重開及既有完成時間 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q13 | P0 | R1／2 | 刪除與復原 | 首發必須完成 | 通過 | 單筆與批次取消、刪除及復原 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q14 | P0 | R1／1 | 重新載入失敗 | 首發必須完成 | 通過 | 拒讀、慢載入、壞庫救援 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q15 | P0 | R1／2 | 重複實例 | 首發必須完成 | 通過 | 規則例外、去重與停止後歷史 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q16 | P0 | R4／4 | 單筆通知 | 首發必須完成 | 受阻 | OS 排程、拒絕、取消與撤權 | [#2](https://github.com/pcedison/noteonce-app/issues/2)、[#33](https://github.com/pcedison/noteonce-app/issues/33)、[#34](https://github.com/pcedison/noteonce-app/pull/34) |
| Q17 | P0 | R4／4 | 晚間與鎖屏 | 首發必須完成 | 受阻 | 晚間條件、鎖屏及私人遮蔽 | [#3](https://github.com/pcedison/noteonce-app/issues/3)、[#33](https://github.com/pcedison/noteonce-app/issues/33) |
| Q18 | P0 | R1／2 | 備份往返 | 首發必須完成 | 通過 | 手機選檔與資料邊界完整往返 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q19 | P0 | R1／2 | 合併與衝突 | 首發必須完成 | 通過 | 異源同號、衝突預覽與重送 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q20 | P0 | R1／2 | 失敗原子性 | 首發必須完成 | 通過 | 失敗途中退出、全庫不變 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q21 | P0 | R1／2 | 跨版遷移 | 首發必須完成 | 受阻 | I1／W1／F1 逐欄遷移及回退 | [#4](https://github.com/pcedison/noteonce-app/issues/4) |
| Q22 | P0 | R1／2 | 離線與更新 | 首發必須完成 | 受阻 | 離線冷開與同識別覆蓋，其他應用快取不變 | [#5](https://github.com/pcedison/noteonce-app/issues/5) |
| Q23 | P1 | R3／3 | 本機關鍵字 | 首發必須完成 | 通過 | 原始 6／4／5 與清除篩選 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q24 | P0 | R3／3 | 購買證據 | 首發必須完成 | 通過 | 五筆已購、更新失效來源 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q25 | P0 | R3／3 | 取件時間線 | 首發必須完成 | 通過 | #53 原句已修，待手機點回 #11，送達未知 | [#53](https://github.com/pcedison/noteonce-app/pull/53) |
| Q26 | P0 | R3／3 | 預約 | 首發必須完成 | 通過 | 預約過期與來源 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q27 | P0 | R3／3 | 金額 | 首發必須完成 | 通過 | 交易日、缺額及同鍵重送 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q28 | P0 | R3／3 | 缺證與否定 | 首發必須完成 | 通過 | 否定、主體、取消及指令文字 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q29 | P1 | R3／5 | 語意與降級 | 基本必驗，進階延後 | 受阻 | 無模型可用性先驗，未達標進階解析已准延後 | [#6](https://github.com/pcedison/noteonce-app/issues/6)、[#36](https://github.com/pcedison/noteonce-app/pull/36)、[#38](https://github.com/pcedison/noteonce-app/issues/38)、[#41](https://github.com/pcedison/noteonce-app/pull/41)、[#44](https://github.com/pcedison/noteonce-app/pull/44) |
| Q30 | P0 | R4／5 | 權限邊界 | 首發必須完成 | 通過 | 不連外、金額與私人限制反例 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q31 | P0 | R4／5 | 撤銷與隔離 | 首發必須完成 | 受阻 | 撤銷、換帳與晚到引用失效，僅隔離 | [#7](https://github.com/pcedison/noteonce-app/issues/7) |
| Q32 | P0 | R5／5 | 交易 | 首發必須完成 | 受阻 | 不扣款、不誤解鎖，正式交易未授權 | [#8](https://github.com/pcedison/noteonce-app/issues/8) |
| Q33 | P0 | R1／1 | 文字安全與失敗 | 首發必須完成 | 通過 | 輸入、日誌、搜尋與還原安全 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q34 | P1 | R2／3 | 60 情境巡覽 | 首發建議完成 | 受阻 | 全部 60 情境連走，逐項留證 | [#9](https://github.com/pcedison/noteonce-app/issues/9)、[#52](https://github.com/pcedison/noteonce-app/pull/52) |
| Q35 | P1 | R2／3 | 外觀與可達性 | 首發必須完成 | 受阻 | 鍵盤、讀屏、字級及深淺色 | [#10](https://github.com/pcedison/noteonce-app/issues/10) |
| Q36 | P0 | R5／2 | iOS 候選 | 首發必須完成 | 受阻 | iOS 同版安裝、覆蓋與簽署範圍 | [#11](https://github.com/pcedison/noteonce-app/issues/11) |
| Q37 | P0 | R5／2 | Android 候選 | 首發必須完成 | 受阻 | Android 同版安裝、覆蓋與簽署範圍 | [#12](https://github.com/pcedison/noteonce-app/issues/12) |
| Q38 | P1 | R4／5 | 系統入口 | 安全必驗，未過入口延後 | 受阻 | 既有入口先驗，iOS Widget 冷點仍失敗 | [#13](https://github.com/pcedison/noteonce-app/issues/13)、[#42](https://github.com/pcedison/noteonce-app/pull/42) |
| Q39 | P1 | R3／3 | 大量跨期 | 首發建議完成 | 通過 | 一萬、五萬筆裝置效能與漏答 | [#32](https://github.com/pcedison/noteonce-app/issues/32) |
| Q40 | P1 | R5／5 | 回訪與價值 | 時程待決 | 未測 | 兩日真人回訪，未安排 | [#14](https://github.com/pcedison/noteonce-app/issues/14) |
| Q41 | 延伸 | R6／隔離 | 模型選擇與撤銷 | NoteOnce 2.0 | 不適用 | 部分模擬，未驗產品 | [#45](https://github.com/pcedison/noteonce-app/issues/45)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| Q42 | 延伸 | R7／隔離 | 同步衝突與復原 | NoteOnce 2.0 | 不適用 | 部分模擬，未驗產品 | [#46](https://github.com/pcedison/noteonce-app/issues/46)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| Q43 | 延伸 | R8／隔離 | 週期回顧與關閉 | NoteOnce 2.0 | 不適用 | 部分模擬，未驗產品 | [#47](https://github.com/pcedison/noteonce-app/issues/47)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| Q44 | 延伸 | R9／隔離 | 分享預覽與取消 | NoteOnce 2.0 | 不適用 | 部分模擬，未驗產品 | [#48](https://github.com/pcedison/noteonce-app/issues/48)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| Q45 | 延伸 | R10／隔離 | 權益到期與離線保留 | NoteOnce 2.0 | 不適用 | 部分模擬，未驗產品 | [#49](https://github.com/pcedison/noteonce-app/issues/49)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |

## G01～G65

原展示對應的系統行為仍由 Q 驗收。例如 G01 不新增仿商店，但 Q01 仍須驗乾淨安裝。G 原分類沿用 #52 走查，沒有把 #53 的瀏覽器修補升格為原生通過。每個實機結果另填 [G 記錄表](plans/green-v1/screens.csv)。

| 情境 | 名稱 | 主案例 | 建議分類 | 58fc9e2 走查或延伸狀態 |
|---|---|---|---|---|
| G01 | 商店介紹 | Q01 | 已取代或純展示 | 原始展示或概念功能 |
| G02 | 安裝完成 | Q01 | 已取代或純展示 | 原始展示或概念功能 |
| G03 | 第一次開啟 | Q01 | 首發必須完成 | 部分完成 |
| G04 | 寫第一筆 | Q02 | 首發必須完成 | 已實作但尚未驗證 |
| G05 | 今天的記事 | Q03 | 首發必須完成 | 部分完成 |
| G06 | 空白的一天 | Q04 | 首發必須完成 | 已實作但尚未驗證 |
| G07 | 完成與收尾 | Q09 | 首發必須完成 | 已實作但尚未驗證 |
| G08 | 昨天的頁面 | Q05 | 首發必須完成 | 已實作但尚未驗證 |
| G09 | 編輯記事 | Q10 | 首發必須完成 | 已實作但尚未驗證 |
| G10 | 移動日期 | Q10 | 首發必須完成 | 部分完成 |
| G11 | 重複記事 | Q15 | 首發必須完成 | 已實作但尚未驗證 |
| G12 | 指定時間提醒 | Q16 | 首發必須完成 | 部分完成 |
| G13 | 整理昨天 | Q11 | 首發必須完成 | 已實作但尚未驗證 |
| G14 | 順延完成 | Q11 | 首發必須完成 | 已實作但尚未驗證 |
| G15 | 批次整理 | Q12 | 首發必須完成 | 部分完成 |
| G16 | 刪除與復原 | Q13 | 首發必須完成 | 部分完成 |
| G17 | 日期輪播 | Q07 | 首發建議完成 | 部分完成 |
| G18 | 月曆 | Q06 | 首發必須完成 | 部分完成 |
| G19 | 年份與月份 | Q06 | 首發必須完成 | 部分完成 |
| G20 | 那年今天 | Q08 | 首發建議完成 | 已實作但尚未驗證 |
| G21 | 搜尋入口 | Q23 | 首發必須完成 | 部分完成 |
| G22 | 關鍵字結果 | Q23 | 首發必須完成 | 部分完成 |
| G23 | 查看原文 | Q24 | 首發必須完成 | 部分完成 |
| G24 | 沒有證據 | Q23 | 首發必須完成 | 部分完成 |
| G25 | 用對話找記事 | Q29 | 首發必須完成 | 部分完成 |
| G26 | 查奶粉購買日 | Q24 | 首發必須完成 | 已實作但尚未驗證 |
| G27 | 查取件提醒 | Q25 | 首發必須完成 | 受阻，#53 局部修補 |
| G28 | 查牙醫預約 | Q26 | 首發必須完成 | 已實作但尚未驗證 |
| G29 | 核對這個月支出 | Q27 | 首發必須完成 | 已實作但尚未驗證 |
| G30 | 提醒的時間線 | Q25 | 首發必須完成 | 部分完成 |
| G31 | 無法確認的問題 | Q28 | 首發必須完成 | 已實作但尚未驗證 |
| G32 | 從外部 AI 詢問 | Q30 | 已取代或純展示 | 已有新版規格取代 |
| G33 | 設定總覽 | Q08 | 首發必須完成 | 部分完成 |
| G34 | 晚間收尾提醒 | Q17 | 首發必須完成 | 部分完成 |
| G35 | 第一次允許通知 | Q16 | 首發必須完成 | 部分完成 |
| G36 | 拒絕通知之後 | Q16 | 首發必須完成 | 已實作但尚未驗證 |
| G37 | 四種外觀 | Q35 | 首發必須完成 | 已實作但尚未驗證 |
| G38 | 夜間閱讀 | Q35 | 首發必須完成 | 已實作但尚未驗證 |
| G39 | 閱讀字級 | Q35 | 首發必須完成 | 部分完成 |
| G40 | 手機鎖定畫面 | Q17 | 首發必須完成 | 受阻 |
| G41 | 連接方式 | Q30 | 首發必須完成 | 部分完成 |
| G42 | Siri 與捷徑 | Q38 | 首發後更新 | 部分完成 |
| G43 | 唯讀授權 | Q30 | 已取代或純展示 | 已有新版規格取代 |
| G44 | 管理已連接服務 | Q30 | 已取代或純展示 | 原始展示或概念功能 |
| G45 | 查詢紀錄 | Q31 | 隨正式外部授權延後 | 尚未實作 |
| G46 | 中斷連接 | Q31 | 首發必須完成 | 部分完成 |
| G47 | 資料與備份 | Q18 | 首發必須完成 | 已實作但尚未驗證 |
| G48 | 匯出預覽 | Q18 | 首發必須完成 | 部分完成 |
| G49 | 匯入前確認 | Q19 | 首發必須完成 | 已實作但尚未驗證 |
| G50 | 匯入失敗 | Q20 | 首發必須完成 | 已實作但尚未驗證 |
| G51 | 一次買斷提案 | Q32 | 已取代或純展示 | 原始展示或概念功能 |
| G52 | 購買確認 | Q32 | 已取代或純展示 | 原始展示或概念功能 |
| G53 | 紙質手帳 | Q35 | 首發建議完成 | 已實作但尚未驗證 |
| G54 | 報紙編輯 | Q35 | 首發建議完成 | 已實作但尚未驗證 |
| G55 | 日系極簡白 | Q35 | 首發建議完成 | 已實作但尚未驗證 |
| G56 | 關於與版本 | Q34 | 首發建議完成 | 部分完成 |
| G57 | 更多操作 | Q08 | 首發必須完成 | 部分完成 |
| G58 | 略過整理後 | Q11 | 首發必須完成 | 已實作但尚未驗證 |
| G59 | 授權範圍不足 | Q30 | 已取代或純展示 | 已有新版規格取代 |
| G60 | 解鎖完成 | Q32 | 已取代或純展示 | 原始展示或概念功能 |
| G61 | 模型選擇與撤銷 | Q41 | NoteOnce 2.0 | 僅限隔離 |
| G62 | 同步衝突與復原 | Q42 | NoteOnce 2.0 | 僅限隔離 |
| G63 | 週期回顧與關閉 | Q43 | NoteOnce 2.0 | 僅限隔離 |
| G64 | 分享預覽與取消 | Q44 | NoteOnce 2.0 | 僅限隔離 |
| G65 | 權益到期與離線保留 | Q45 | NoteOnce 2.0 | 僅限隔離 |
