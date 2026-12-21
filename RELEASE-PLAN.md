# NoteOnce 首發計畫

> 2026-12-22 以 [RC1 決議](RC1.md) 及 [分層紀錄](RC1.csv) 為準。未達標進階模型與系統入口、外部授權及 G45、同步與交易已准延後。安全回歸保留。#39 仍阻擋。尚未凍結。

2026-12-22 · [工程 bd5d290](https://github.com/pcedison/noteonce-app/tree/bd5d290599695a35c289953543f71b1f6d8793dc) · [計畫](RELEASE-PLAN.md) · [驗收清單](RELEASE-CHECKLIST.md) · [阻擋項](RELEASE-BLOCKERS.md) · [雙機操作](DEVICE-ACCEPTANCE.md)

## 目前決定

**尚未建立 RC1。** [#52](https://github.com/pcedison/noteonce-app/pull/52) 已合入 engineering/status 的 `03acfc5`，[#53](https://github.com/pcedison/noteonce-app/pull/53) 已合入 integration/next 的 `bd5d290599695a35c289953543f71b1f6d8793dc`。兩次合併的第二父提交分別為 b482144、58b0743，合併樹與各自已審查的 PR 樹一致。#52 的原題失敗保留在 58fc9e2 歷史表。這次修補只在日期限制檢查區別句尾「哪一天」。沒有改動模型或調低原生門檻。

下表保留決策前提案。**未經產品決策，原 G／Q、既有 P0、P1 及原生通過標準全部保留**。工程先後與問題嚴重度分開。建議後移的功能仍列待驗。G 表描述功能，Q 表保留安全和負面案例，例如即使不提供商店，仍需測未扣款與未授權不能解鎖。舊畫面中的展示流程無須在產品重做。

| 分類 | 建議內容 | 驗收限制 |
|---|---|---|
| 首發必須完成 | 免登入輸入、每日記事、編輯整理、資料安全、日期、搜尋、規則查詢、提醒與權限、可達性、雙端安裝及更新 | 不得以確認、重試或回到舊版掩蓋資料錯誤 |
| 首發建議完成 | 附近日期、那年今天、批次操作細節、全畫面巡覽與長期效能 | 已有功能保留，漏項仍逐項登錄 |
| 首發後更新 | 建議延後未過的原生 AI、條件確認、Widget／進階捷徑及長期回訪研究 | 須先批准。現有入口的安全性、資料正確性與無模型降級仍須驗證 |
| NoteOnce 2.0 | 多模型與個人訂閱、同步、健康習慣、自然分享、會員 | #50、#51 維持草稿及隔離，禁止連線、扣費或傳送記事 |
| 已取代或純展示 | 假商店、假鍵盤、外部片段同步、預填交易與解鎖 | 保留原始定義，改核對真實系統或安全拒絕，不把展示當成功 |

## 工作線

| 線 | 先做什麼 | 主要追蹤 |
|---|---|---|
| R1 資料 | 新庫成功後立即重開、寫入失敗重試、回復、遷移與離線更新 | [#39](https://github.com/pcedison/noteonce-app/issues/39)、[#40](https://github.com/pcedison/noteonce-app/pull/40)、[#4](https://github.com/pcedison/noteonce-app/issues/4)、[#5](https://github.com/pcedison/noteonce-app/issues/5) |
| R2 UI | 組字、草稿、實機鍵盤、巡覽、深色、大字與讀屏 | [#1](https://github.com/pcedison/noteonce-app/issues/1)、[#9](https://github.com/pcedison/noteonce-app/issues/9)、[#10](https://github.com/pcedison/noteonce-app/issues/10)、[#52](https://github.com/pcedison/noteonce-app/pull/52) |
| R3 查詢 | 可核對原文的規則查詢優先，再測裝置解析 | [#6](https://github.com/pcedison/noteonce-app/issues/6)、[#38](https://github.com/pcedison/noteonce-app/issues/38)、[#53](https://github.com/pcedison/noteonce-app/pull/53)、[#36](https://github.com/pcedison/noteonce-app/pull/36)、[#41](https://github.com/pcedison/noteonce-app/pull/41)、[#43](https://github.com/pcedison/noteonce-app/pull/43)、[#44](https://github.com/pcedison/noteonce-app/pull/44) |
| R4 系統 | 排程、撤權、鎖屏、捷徑與 Widget | [#2](https://github.com/pcedison/noteonce-app/issues/2)、[#3](https://github.com/pcedison/noteonce-app/issues/3)、[#7](https://github.com/pcedison/noteonce-app/issues/7)、[#13](https://github.com/pcedison/noteonce-app/issues/13)、[#33](https://github.com/pcedison/noteonce-app/issues/33)、[#34](https://github.com/pcedison/noteonce-app/pull/34)、[#42](https://github.com/pcedison/noteonce-app/pull/42) |
| R5 交付 | 候選、簽署、本機測試包、回訪，交易只驗隔離 | [#8](https://github.com/pcedison/noteonce-app/issues/8)、[#11](https://github.com/pcedison/noteonce-app/issues/11)、[#12](https://github.com/pcedison/noteonce-app/issues/12)、[#14](https://github.com/pcedison/noteonce-app/issues/14)、[#32](https://github.com/pcedison/noteonce-app/issues/32) |
| R6 模型選擇與撤銷 | G61／Q41，僅虛構資料 | [#45](https://github.com/pcedison/noteonce-app/issues/45)、[#50](https://github.com/pcedison/noteonce-app/pull/50)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| R7 同步衝突與復原 | G62／Q42，僅虛構資料 | [#46](https://github.com/pcedison/noteonce-app/issues/46)、[#50](https://github.com/pcedison/noteonce-app/pull/50)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| R8 週期回顧與關閉 | G63／Q43，僅虛構資料 | [#47](https://github.com/pcedison/noteonce-app/issues/47)、[#50](https://github.com/pcedison/noteonce-app/pull/50)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| R9 分享預覽與取消 | G64／Q44，僅虛構資料 | [#48](https://github.com/pcedison/noteonce-app/issues/48)、[#50](https://github.com/pcedison/noteonce-app/pull/50)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |
| R10 權益到期與離線保留 | G65／Q45，僅虛構資料 | [#49](https://github.com/pcedison/noteonce-app/issues/49)、[#50](https://github.com/pcedison/noteonce-app/pull/50)、[#51](https://github.com/pcedison/noteonce-app/pull/51) |

## 執行順序與退出條件

1. 先在全新未匯入庫與移轉庫分別測輸入、注音、儲存確認、立刻終止、拒寫、重試、跨日與壞庫救援。每次檢查原始資料及筆數，不只看畫面。
2. 編輯、刪除、排序、復原與重複實例後驗持久化。先留舊候選副本，再驗匯出、還原、中斷、跨版、離線安裝和同識別覆蓋。
3. 驗日期與搜尋、待辦確認、設定、提醒介面、深淺色及輔助功能。先跑同版電腦測試，再驗 OS 實際行為。
4. 記錄 OS 請求、撤銷、系統送達、鎖屏隱私與點擊，含冷啟及跨午夜。
5. 分開記錄原始 AI、條件確認、無模型及 Widget 的結果。保留已知失敗。若批准延後，另開變更審查，證明入口不誤導、無權限副作用、核心可離線後才可調整範圍。

## 版本與更新規則

每次改動先重查遠端基底。追蹤文件更新同時記錄完整 SHA、環境、步驟、失敗與重測、證據及未涵蓋範圍。只有相同程式樹的同層結果才可引用，產物標籤仍是其實際來源。不可把多版結果相加。保持 main、candidate/r1-05、rollback/pre-r1-05、v1.1.0-dev.1 不動。回退採另一目錄、另一隔離庫與可讀的既有備份，不降版覆蓋。禁止部署、發布、正式交易與付費服務。

## Issue 與 PR 對照

下表為建檔時 #1～#53 全部項目。開啟中不代表尚未做過，已合併也不代表原生驗收通過。舊堆疊 PR 先比對實際內容再決定，不直接重複併入。文件 PR 本身由 GitHub 的本檔歷史追蹤。

| 編號 | 主題 | 階段或目標 | 追蹤判斷 |
|---|---|---|---|
| [#1](https://github.com/pcedison/noteonce-app/issues/1) | [Q02][P0][R1/R2] 中文輸入、選字及草稿 | Issue · open | Q02 |
| [#2](https://github.com/pcedison/noteonce-app/issues/2) | [Q16][P0][R4] 單筆通知排程及送達 | Issue · open | Q16 |
| [#3](https://github.com/pcedison/noteonce-app/issues/3) | [Q17][P0][R4] 晚間提醒與鎖屏隱私 | Issue · open | Q17 |
| [#4](https://github.com/pcedison/noteonce-app/issues/4) | [Q21][P0][R1] 舊版資料遷移與回退 | Issue · open | Q21 |
| [#5](https://github.com/pcedison/noteonce-app/issues/5) | [Q22][P0][R1] 離線跨日與覆蓋安裝 | Issue · open | Q22 |
| [#6](https://github.com/pcedison/noteonce-app/issues/6) | [Q29][P1][R3] 語意理解、證據與無模型降級 | Issue · open | Q29 |
| [#7](https://github.com/pcedison/noteonce-app/issues/7) | [Q31][P0][R4] 外部授權撤銷與帳號隔離 | Issue · open | Q31 |
| [#8](https://github.com/pcedison/noteonce-app/issues/8) | [Q32][P0][R5] 交易與重裝恢復 | Issue · open | Q32 |
| [#9](https://github.com/pcedison/noteonce-app/issues/9) | [Q34][P1][R2] 60 項情境完整巡覽 | Issue · open | Q34 |
| [#10](https://github.com/pcedison/noteonce-app/issues/10) | [Q35][P1][R2] 外觀、讀屏與鍵盤可達性 | Issue · open | Q35 |
| [#11](https://github.com/pcedison/noteonce-app/issues/11) | [Q36][P0][R5] iOS 獨立安裝候選 | Issue · open | Q36 |
| [#12](https://github.com/pcedison/noteonce-app/issues/12) | [Q37][P0][R5] Android 獨立安裝候選 | Issue · open | Q37 |
| [#13](https://github.com/pcedison/noteonce-app/issues/13) | [Q38][P1][R4/R5] 小工具、捷徑及系統入口 | Issue · open | Q38 |
| [#14](https://github.com/pcedison/noteonce-app/issues/14) | [Q40][P1][R5] 兩日回訪與使用價值 | Issue · open | Q40 |
| [#15](https://github.com/pcedison/noteonce-app/pull/15) | [CI] v1.0.5 候選回歸與雙平台匯出 | 草稿 → candidate/r1-05 · d206bda | 核對舊堆疊及範圍 |
| [#16](https://github.com/pcedison/noteonce-app/pull/16) | [待確認] 產品整合、主線切換與回退演練 | 草稿 → engineering/status · 6b34ddf | 核對舊堆疊及範圍 |
| [#17](https://github.com/pcedison/noteonce-app/pull/17) | [v1.1.0-dev.1] 裝置端問句解析、原文核算與輸入防護 | 已合併 → integration/next · d31108f | 保留歷史 |
| [#18](https://github.com/pcedison/noteonce-app/pull/18) | [回歸] 重新接入 31 組跨日、備份與問答測試 | 草稿 → feature/device-query-01 · 4d94c3c | 核對舊堆疊及範圍 |
| [#19](https://github.com/pcedison/noteonce-app/pull/19) | [待辦] 今天未完成記事的確認、取消與復原 | 草稿 → ci/regression-01 · 9dcfc78 | 核對舊堆疊及範圍 |
| [#20](https://github.com/pcedison/noteonce-app/pull/20) | [整合驗收] 待辦預覽與提醒取消保護 | 已合併 → integration/next · aa5bb8c | 保留歷史 |
| [#21](https://github.com/pcedison/noteonce-app/pull/21) | [回歸] 五尺寸流程、權限模擬、大量資料及 Mac 環境預檢 | 草稿 → feature/device-integration · f7f8d97 | 核對舊堆疊及範圍 |
| [#22](https://github.com/pcedison/noteonce-app/pull/22) | [原生相容性] Widget 版本判斷與 Android 測試工程 API 26 | 已合併 → integration/next · 65de982 | 保留歷史 |
| [#23](https://github.com/pcedison/noteonce-app/pull/23) | [v1.1.0-dev.1] 隔離雙平台識別、資料庫與通知命名 | 已合併 → integration/next · 3b9d2ea | 保留歷史 |
| [#24](https://github.com/pcedison/noteonce-app/pull/24) | [驗收] 加入 26 次可達性檢查及離線中斷復原 | 草稿 → feature/device-lab110 · bdbeb94 | 核對舊堆疊及範圍 |
| [#25](https://github.com/pcedison/noteonce-app/pull/25) | [v1.1.0-dev.1] 檢查本機模型狀態與離線可靠性 | 已合併 → integration/next · 288d666 | 保留歷史 |
| [#26](https://github.com/pcedison/noteonce-app/pull/26) | [v1.1.0-dev.1] 雙平台冷啟動驗證 | 已合併 → integration/next · aa5892c | 保留歷史 |
| [#27](https://github.com/pcedison/noteonce-app/pull/27) | [v1.1.0-dev.1] 問一句保留品項限定詞及時間範圍 | 已合併 → integration/next · 88d1888 | 保留歷史 |
| [#28](https://github.com/pcedison/noteonce-app/pull/28) | [v1.1.0-dev.1] 裝置 AI 預設關閉，獨立授權與撤銷 | 已合併 → integration/next · b57a2f0 | 保留歷史 |
| [#29](https://github.com/pcedison/noteonce-app/pull/29) | [v1.1.0-dev.1] 雙平台容器模型傳遞測試及操作說明 | 已合併 → integration/next · db80a21 | 保留歷史 |
| [#30](https://github.com/pcedison/noteonce-app/pull/30) | [v1.1.0-dev.1] Apple 裝置模型繁中推論實測 | 草稿 → integration/next · 1aa3e78 | 獨立診斷或修補 |
| [#31](https://github.com/pcedison/noteonce-app/pull/31) | [v1.1.0-dev.1] Apple 結構化意圖與失敗分類 | 草稿 → integration/next · 98d724b | 獨立診斷或修補 |
| [#32](https://github.com/pcedison/noteonce-app/issues/32) | Mac 接手：原生 AI 診斷、Android 模擬器與五線電腦端驗證 | Issue · open | 跨線驗證 |
| [#33](https://github.com/pcedison/noteonce-app/issues/33) | 本機通知應避免匯入伺服器 token 註冊副作用 | Issue · open | Q16／Q17 禁止伺服器註冊 |
| [#34](https://github.com/pcedison/noteonce-app/pull/34) | 修正本機通知匯入及獨立 App 重開指引 | 已合併 → integration/next · 023ee1a | 保留歷史 |
| [#35](https://github.com/pcedison/noteonce-app/pull/35) | 安全驗證 Mac 離線重開，補齊修補分支回歸 | 已合併 → integration/next · 2361fb4 | 保留歷史 |
| [#36](https://github.com/pcedison/noteonce-app/pull/36) | 保留 Apple 原生推論完整安全錯誤鏈並重跑原 CI 環境 | 草稿 → integration/next · d3a0d90 | 獨立診斷或修補 |
| [#37](https://github.com/pcedison/noteonce-app/pull/37) | 避免「下一次預約」與「的記事」框架造成漏答 | 已合併 → integration/next · 6735613 | 保留歷史 |
| [#38](https://github.com/pcedison/noteonce-app/issues/38) | 決策：裝置 AI 的主題歧義與原始輸出驗收門檻 | Issue · open | Q29 判斷與品質 |
| [#39](https://github.com/pcedison/noteonce-app/issues/39) | [P0][R1] 最新候選未匯入庫在成功新增／勾選後快速關閉會回空庫 | Issue · open | Q03 快速終止，仍阻擋 |
| [#40](https://github.com/pcedison/noteonce-app/pull/40) | fix: await durable full snapshots before mutation success | 已合併 → integration/next · d37faae | 保留歷史 |
| [#41](https://github.com/pcedison/noteonce-app/pull/41) | [原型] 有條件式主題確認與完整字面查詢 | 草稿 → integration/next · 4abaa75 | 獨立診斷或修補 |
| [#42](https://github.com/pcedison/noteonce-app/pull/42) | fix(android): preserve the main activity for the today shortcut | 已合併 → integration/next · 80922df | 保留歷史 |
| [#43](https://github.com/pcedison/noteonce-app/pull/43) | 保留 Apple 欄位順序對照實驗及離線檢查工具 | 草稿 → engineering/status · 43b8cef | 獨立診斷或修補 |
| [#44](https://github.com/pcedison/noteonce-app/pull/44) | 以獨立測試套件查明 Android 模擬器的 SDK 可用狀態 | 草稿 → integration/next · 9ab2aee | 獨立診斷或修補 |
| [#45](https://github.com/pcedison/noteonce-app/issues/45) | [R6][Q41] 模型選擇與撤銷 | Issue · open | R6／Q41 |
| [#46](https://github.com/pcedison/noteonce-app/issues/46) | [R7][Q42] 本機優先與同步衝突 | Issue · open | R7／Q42 |
| [#47](https://github.com/pcedison/noteonce-app/issues/47) | [R8][Q43] 可關閉的習慣回顧 | Issue · open | R8／Q43 |
| [#48](https://github.com/pcedison/noteonce-app/issues/48) | [R9][Q44] 分享預覽與隱私 | Issue · open | R9／Q44 |
| [#49](https://github.com/pcedison/noteonce-app/issues/49) | [R10][Q45] 會員權益與離線保留 | Issue · open | R10／Q45 |
| [#50](https://github.com/pcedison/noteonce-app/pull/50) | NoteOnce 2.0 四入口、十條工作線與分期驗收 | 草稿 → engineering/status · c6ce2d0 | 隔離規劃 |
| [#51](https://github.com/pcedison/noteonce-app/pull/51) | 隔離模擬多模型、同步衝突、回顧、分享與到期權益 | 草稿 → integration/next · 0604ea7 | 隔離規劃 |
| [#52](https://github.com/pcedison/noteonce-app/pull/52) | 還原原始 G01～G60 與 Q01～Q40，逐項核對 58fc9e2 | 已合併 → engineering/status · b482144 | 保留歷史 |
| [#53](https://github.com/pcedison/noteonce-app/pull/53) | 修正 G27／Q25 提醒原句「哪一天」被日期檢查攔下 | 已合併 → integration/next · 58b0743 | 保留歷史 |
