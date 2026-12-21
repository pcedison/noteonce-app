# G01～G60 原始情境與整合版差異

[來源與判準](README.md) · [可填寫的逐項清單](screens.csv) · [驗收條件](acceptance.csv)

以下為 58fc9e2 的程式走查與有限本機測試。行號連往固定版本的實作位置，展示或缺項則連到最接近的現有入口。原始預填日期、筆數與編號只用於虛構資料。

## 01　下載與初次使用

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G01 商店介紹 `store`（展示） | 目錄「商店介紹」／快速體驗「從下載、安裝開始」／手機底列「安裝」 | 取得 → 安裝完成。無實際商店下載，分享只提示。 | Q01 | 原始展示或概念功能 | 商店介紹及分享提示屬展示外框。候選應從系統安裝，查核初次開啟，不新增假商店。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L414) |
| G02 安裝完成 `install`（展示） | 商店按取得 | 點圖示或打開 → 首次空白頁，不需帳號。 | Q01 | 原始展示或概念功能 | 系統負責安裝圖示與打開。用乾淨安裝驗證空白庫，原型安裝頁不納入產品。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L414) |
| G03 第一次開啟 `first`（互動） | 安裝後打開 | 下方直接輸入，另可試看範例。正式版範例與本人資料隔離。 | Q01 | 部分完成 | 空日輸入與免登入存在。未見原稿首次頁的隔離試看入口，需驗全新安裝不自動載入示範。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L1686) |
| G04 寫第一筆 `typing`（展示） | 目錄預填或捷徑「試寫」 | 鍵盤為佈景。實際首次輸入走原頁輸入框。送出後轉日頁。 | Q02 | 已實作但尚未驗證 | 以系統鍵盤、組字保護與提交取代佈景。實機驗注音選字、空白、重按與失敗重試。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2834) |

## 02　每天打開

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G05 今天的記事 `home`（互動） | 開檔或回今天 | 今天 1/4，三張未完成、一筆收合、兩筆待整理。點圈與點文字分流。 | Q03 | 部分完成 | 日期、計數與圈選分流存在。收合跟隨今天全勾狀態，未對齊尚有未完成時單獨收合已完成區。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L1650) |
| G06 空白的一天 `empty`（互動） | 12/21 或任一無資料日 | 無章，輸入應落在所選日，回今天可再找回。 | Q04 | 已實作但尚未驗證 | 空日有輸入與返回今天，按日期保留草稿。待測切日、午夜、游標和重開落點。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L1686) |
| G07 完成與收尾 `finished`（互動） | 完成日頁最後一筆 | 蓋章，可展開取消勾選。情境預設已收合，實際全勾會展開。 | Q09 | 已實作但尚未驗證 | 今天非空全勾才顯章，可展開撤勾。待核對 1/4 至 4/4 再 3/4，未來日按 D04 分列。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L1653) |
| G08 昨天的頁面 `yesterday`（互動） | 點 12/16 | 三筆含一筆保留。可補記或回今天，昨天不顯示今天的跨日橫幅。 | Q05 | 已實作但尚未驗證 | 星期列換日換週，非今天隱藏整理提示。待查昨天補記、保留項與返回今天資料。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2885) |

## 03　編輯一筆

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G09 編輯記事 `edit`（互動） | 點日頁文字 | 預設示範 #2。改字、隱私、日期、提醒、重複後儲存。取消不提交。 | Q10 | 已實作但尚未驗證 | 編輯整合日期、私人與提醒，另有重複選項。驗取消和儲存重開後所有欄位。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2865) |
| G10 移動日期 `move`（互動） | 編輯所在日期或批次移動 | 今天、明天、後天、一週後、其他日期。單筆確認回編輯，批次確認直接移動。 | Q10 | 部分完成 | 單筆有日期欄與明天，批次固定明天。缺批次任意日期與原快捷集合。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2867) |
| G11 重複記事 `repeat`（混合） | 編輯 → 重複 | 不重複／每天／多個星期，套用後再儲存。原型沒有產生未來實例。 | Q15 | 已實作但尚未驗證 | 可選每日或多星期，已有規則和實例邏輯。待驗略過、復原、去重與停止後保留歷史。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L1963) |
| G12 指定時間提醒 `reminder`（混合） | 編輯 → 提醒我 | 選未來日期時間，必要時詢問權限，儲存記事後套用。可移除。 | Q16 | 部分完成 | 編輯記時間，系統排程另須設定開啟。私人與已完成不排，待驗取消、撤權和實際移除。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3279) |

## 04　跨日與整理

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G13 整理昨天 `roll`（互動） | 今天提示或更多 → 整理未完成 | 一般入口零預選，目錄示範預選 #5。可全選、逐筆或略過。 | Q11 | 已實作但尚未驗證 | 整理從零選開始，支援全選、選取後移動和明確留原日。待驗從提示與更多進入的候選相同。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2935) |
| G14 順延完成 `rolled`（互動） | 選 #5 帶到今天 | 移動一筆、留一筆，立刻復原應還原兩者。正式採 D01。 | Q11 | 已實作但尚未驗證 | 選取才移動，未選留原日，另有不再提示選項。核對復原、第二步失敗與候選次序，勿照搬原型隱式停留。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2973) |
| G15 批次整理 `batch`（互動） | 更多 → 選取與整理 | 窮舉零選、單選、全選、取消。箭頭排序，選後才出現動作。目錄預選兩筆。 | Q12 | 部分完成 | 已有全選、移序、完成、移明天與刪除。零選仍呈現動作，待驗取消、切換及原完成時間。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2939) |
| G16 刪除與復原 `delete`（互動） | 編輯或批次 → 刪除 | 確認筆數，取消回來源。示範批次刪兩筆後 19，復原 21。 | Q13 | 部分完成 | 批次顯示數量及復原，取消關閉面板。另驗返回原選取、單筆與重複實例的差別。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2959) |

## 05　翻閱與回顧

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G17 日期輪播 `carousel`（互動） | 更多或月曆 → 翻閱 | 前後一天、預覽最多四筆。點卡或打開進該日，也可看整月。 | Q07 | 部分完成 | 可翻閱與進日頁，卡片可列六筆，與原上限四筆不同。核對開整月後的返回日。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2362) |
| G18 月曆 `month`（互動） | 日期、月曆或更多 | 週一起，選日開啟。月箭頭、按月份看年、今天快捷。12 月為 16 筆。 | Q06 | 部分完成 | 有月總數和日期點，月首位移直接採週日起算。原版週一起且按日顯筆數，待比對閏日與當月總數。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2477) |
| G19 年份與月份 `year`（互動） | 月曆按年月 | 前後一年，十二個月份帶筆數。點月份回月曆，再選日。 | Q06 | 部分完成 | 有跨年選單，以今年前八年至後四年跳年。未見同屏十二個月份及各月筆數。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L1877) |
| G20 那年今天 `memory`（混合） | 更多或今天全勾 → 那年今天 | 範例只指向 #15。可去 2025/12/17 或關閉回顧。 | Q08 | 已實作但尚未驗證 | 依歷年同月日列非私人原文，偏好可隱藏更多入口。待測無資料、跨年與回程。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2923) |

## 06　搜尋記事

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G21 搜尋入口 `search`（互動） | 首頁搜尋 | 快速搜尋、近期原文、全部／30／90 天與問一句，保留查詢脈絡。 | Q23 | 部分完成 | 有全部、近三十及九十天與問一句。缺原稿快捷查詢與近期列表，重開面板重置條件。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3063) |
| G22 關鍵字結果 `results`（互動） | 搜奶粉 | 全部 6 筆，包含計畫。點任一結果開原文，返回檢查條件。 | Q23 | 部分完成 | 本機字面搜尋含意圖，顯示總數及前一百筆。一般結果直接到日頁，未保留原稿詳情及返回篩選。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3099) |
| G23 查看原文 `origin`（互動） | 點結果或問答來源 | #8 示範。開當日或編輯原文。已刪除應提示重新查詢。 | Q24 | 部分完成 | 問答結果有原文及開當日。一般結果直達日頁，失效來源直接返回，缺刪除後提示與直接編輯。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3115) |
| G24 沒有證據 `none`（互動） | 搜托嬰收據 | 找不到，清除搜尋條件後回全部日期。 | Q23 | 部分完成 | 有筆數與可改條件，清空關鍵字未同步還原全部日期。待補無結果引導。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3103) |

## 07　問一句

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G25 用對話找記事 `ask`（混合） | 搜尋或設定內「問一句」 | 四個預設問題與自由輸入，可重新詢問。只有規則，沒有模型。 | Q29 | 部分完成 | 自由輸入與本機規則存在，裝置解析預設關閉。無原稿四題捷徑，模型冷啟門檻未通過。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3087) |
| G26 查奶粉購買日 `milk`（混合） | 問我什麼時候買過奶粉 | 本機 5 筆已購，最近 12/12。排除 #7，附原文。 | Q24 | 已實作但尚未驗證 | 原問句本機取五筆，最近 12/12，排除計畫。仍待驗編輯、刪除後返回原文更新。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L716) |
| G27 查取件提醒 `parcel`（混合） | 問上次提醒我去拿包裹是哪一天 | 排定 12/10 18:00，完成 19:12，送達未知。點來源進時間線。 | Q25 | 受阻 | 原句「哪一天」被日期規則提前攔下，未回傳提醒。改問包裹提醒能命中，不能替代原題。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L702) |
| G28 查牙醫預約 `appointment`（混合） | 問下次牙醫預約是幾號 | 12/03 寫下，12/23 15:00 預約。無診所確認。 | Q26 | 已實作但尚未驗證 | 本機以預約日判定，原題命中 12/23 15:00，12/24 再查無未來預約。待驗來源與畫面。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L725) |

## 08　跨時間查詢

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G29 核對這個月支出 `expense`（混合） | 問這個月買奶粉花了多少錢 | 12 月只加 #8 及 #14，NT$2,520。可逐筆查回。 | Q27 | 已實作但尚未驗證 | 以確認事件日及識別計算，兩筆共 2,520，新增並重送後 2,620。待驗缺額與移動記事後 UI。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L724) |
| G30 提醒的時間線 `proof`（互動） | 從包裹結果點 #11 | 看寫下、原日、所在日、排定、送達未知、完成，回到 12/09。 | Q25 | 部分完成 | 原文時間線有記事日、寫下、提醒、完成與送達未知，未單列原日。原句路徑另受 G27 阻擋。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3119) |
| G31 無法確認的問題 `missing`（混合） | 問上次買尿布是什麼時候 | 只有 #13 意圖。不得斷言買過或從未買過。 | Q28 | 已實作但尚未驗證 | 原題未將意圖當已購，另列未採用。待測否定、不同主體與取消情形。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L730) |
| G32 從外部 AI 詢問 `outside`（展示） | 管理連接 → 試用外部對話 | 目錄預設 90 天含金額。奶粉已購 4 筆，排除 8 月。無真實同步。 | Q30 | 已有新版規格取代 | 授權僅限本機提問解析，外部模型只許隔離模擬。不得實作共享九十天記事給外部對話。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3046) |

## 09　提醒與系統入口

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G33 設定總覽 `settings`（互動） | 首頁設定或更多 | 外觀、日常、資料與連接、Pro、關於。完成回目前日期。 | Q08 | 部分完成 | 有外觀、回顧、資料、提醒、AI 與關於。外部連接及購買限隔離測試，待核對回原日。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2913) |
| G34 晚間收尾提醒 `evening`（混合） | 設定 → 晚間收尾提醒 | 實際初始關閉，目錄示範開啟。可改 21:00 與鎖屏隱藏選項。 | Q17 | 部分完成 | 預設關，支援時間與當日待辦判斷。只發一般提示，無顯示原文選項，隔日需重新開啟。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3279) |
| G35 第一次允許通知 `permission`（展示） | 首次開晚間提醒或設單筆提醒 | 模擬允許回原流程，拒絕進通知已關閉。 | Q16 | 部分完成 | 請求由設定中允許並套用觸發。單筆提醒欄不直接要求權限，須查兩平台首次請求與返回。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3290) |
| G36 拒絕通知之後 `denied`（展示） | 權限按不允許 | 暫時不用可返回，或模擬系統重開權限。記事仍能儲存。 | Q16 | 已實作但尚未驗證 | 有拒絕提示與系統設定指引，記事仍可保存。實機核對拒絕、重新開啟、不重複要求。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3294) |

## 10　外觀與閱讀

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G37 四種外觀 `theme`（互動） | 設定 → 記事風格 | 選擇會立即改畫面，套用並查看今天。檢查四款與子頁。 | Q35 | 已實作但尚未驗證 | 四款共用資料，點選後直接保存。待對照三主屏和各子頁，驗變更不改記事。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2915) |
| G38 夜間閱讀 `night`（互動） | 設定 → 顯示模式 | 系統、淺色、深色。原型預覽可能影響記事，正式須隔離。 | Q35 | 已實作但尚未驗證 | 支援跟隨系統、深淺模式。驗系統切換、對比與記事不變，不沿用原稿可變更記事的預覽。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2916) |
| G39 閱讀字級 `font`（互動） | 設定 → 閱讀字級 | 標準／較大，有預覽，可回今天。長文可讀。 | Q35 | 部分完成 | 提供大字開關，未見獨立唯讀預覽。需測長文、系統大字和鍵盤遮擋。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2917) |
| G40 手機鎖定畫面 `lock`（展示） | 晚間收尾 → 預覽通知 | 預設不含原文，點通知模擬回今天，返回可改設定。 | Q17 | 受阻 | 一般通知不帶原文。鎖定畫面、冷開點擊、私人遮蔽與目標日期需同版實機驗證。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3279) |

## 11　外部 AI 與隱私

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G41 連接方式 `ai`（混合） | 設定 → AI 與捷徑 | 分裝置查詢及外部連接。Claude、ChatGPT 可開示範，Gemini 僅提示。 | Q30 | 部分完成 | 已分離裝置開關和外部服務說明。未連接雲端，R6 模擬不計供應商支援。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3046) |
| G42 Siri 與捷徑 `shortcut`（展示） | AI 與捷徑 → Siri 與捷徑 | 試寫或試問，未調用系統捷徑。分開核對真機新增與查詢。 | Q38 | 部分完成 | 有回今天入口與 Android 靜態捷徑。非 Siri 新增或查詢，iOS Widget 冷點未通過。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3296) |
| G43 唯讀授權 `consent`（展示） | 點服務或管理 → 資料範圍 | 30／90／365 天、金額、私人排除、預估筆數。取消回舊範圍。 | Q30 | 已有新版規格取代 | 期間、金額及私人排除僅有本機模擬。現行模型限提問，不得依舊授權傳送記事。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3361) |
| G44 管理已連接服務 `connected`（展示） | 模擬允許唯讀查詢 | 管理範圍、最近查詢、外部試問及中斷。同步時間固定。 | Q30 | 原始展示或概念功能 | 只有隔離權限與筆數，無連接帳戶、同步時間或正式管理頁。勿用預填狀態驗收。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3361) |

## 12　隱私與資料

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G45 查詢紀錄 `log`（展示） | 管理 → 最近查詢 | 摘要類別與筆數，預填紀錄不代表實際讀取。 | Q31 | 尚未實作 | 未見可供使用者查看的查詢稽核列表。記憶體摘要不等於可查介面，仍禁止寫入記事原文。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3361) |
| G46 中斷連接 `revoke`（展示） | 管理 → 中斷連接 | 取消保留連接，確認清除當前授權，回 AI 入口。遠端刪除未接。 | Q31 | 部分完成 | 模擬撤銷可清索引，範圍變更亦失效。無遠端撤銷、取消確認及真實服務驗證。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3365) |
| G47 資料與備份 `data`（互動） | 設定 → 資料與備份 | 總數、匯出、匯入、壞檔示範。試用重整會還原。 | Q18 | 已實作但尚未驗證 | 支援本機資料、明文備份、匯入預覽及復原。核對實機檔案往返與資料上限。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2191) |
| G48 匯出預覽 `export`（混合） | 資料與備份 → 匯出備份 | 可要求下載未加密的 noteonce-demo.json，含私人測試內容。 | Q18 | 部分完成 | 有明文匯出與風險說明。需驗預覽內容、私人提示、系統交付取消及重讀，不能用展示下載替代。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2061) |

## 13　匯入與訂購

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G49 匯入前確認 `importing`（展示） | 資料與備份 → 匯入備份 | 內建 2 筆，標準情境 21 → 22。空白庫預估有誤，見第 05 章。 | Q19 | 已實作但尚未驗證 | 已有新增、相同及衝突計數與合併。以實際空庫及重送核對，不能固定套用 21 到 22。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3173) |
| G50 匯入失敗 `badfile`（展示） | 資料與備份 → 查看格式錯誤 | 模擬壞檔，提供有效範例與返回，未解析使用者檔案。 | Q20 | 已實作但尚未驗證 | 有解析及預覽一致性檢查。待驗壞檔、撤回、重選與中途退出後舊庫不變。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2123) |
| G51 一次買斷提案 `pro`（展示） | 設定 → noteonce Pro | 免費及買斷提案、恢復購買提示，無付費驗證。 | Q32 | 原始展示或概念功能 | 未正式定價或開通購買，原買斷仍屬提案。R10 僅評估權益與商業方案。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3370) |
| G52 購買確認 `buy`（展示） | Pro → 一次買斷 | 取消不變，模擬成功回 Pro。不得實扣。 | Q32 | 原始展示或概念功能 | 只有本機取消、失敗、恢復等模擬，沒有商店確認交易。禁止真扣款。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3371) |

## 14　其他外觀與資訊

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G53 紙質手帳 `paper`（互動） | 記事風格 → 紙質手帳 | 米色紙面，保留相同資料與導航。 | Q35 | 已實作但尚未驗證 | paper 對應暖紙。待驗米色、留白和跨頁切換後同筆資料。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2913) |
| G54 報紙編輯 `news`（互動） | 記事風格 → 報紙編輯 | 襯線、方框、細線。與其他工程的 newspaper 做映射。 | Q35 | 已實作但尚未驗證 | news 對應 newspaper。待核襯線、方框與細線，避免誤認缺少外觀。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2913) |
| G55 日系極簡白 `minimal`（互動） | 記事風格 → 日系極簡白 | 低彩度仍保留日曆及設定，不能取代原始綠預設參照。 | Q35 | 已實作但尚未驗證 | minimal 對應極簡。待核低彩度、月曆和設定保留，維持綠色預設。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2913) |
| G56 關於與版本 `about`（互動） | 設定 → 關於 noteonce | 備份與外部權限入口，稿件說明。上線須改真實版本與支援資訊。 | Q34 | 部分完成 | 關於有開發版本與儲存隱私說明，沒有原稿全部跳轉與正式支援資料。不得冒稱上線版本。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2920) |

## 15　操作補充

| 原編號、名稱及 ID | 原入口 | 原預期與限制 | 驗收 | 本版分類 | 整合版差異及待核對 |
|---|---|---|---|---|---|
| G57 更多操作 `more`（互動） | 日頁右側 ⋯ | 依有無記事、待整理和回顧設定顯示選項。關閉回原日。 | Q08 | 部分完成 | 有批次、整理、翻閱、整月及依偏好顯示回顧。設定另在首頁，空日仍顯示批次及整理入口。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L2929) |
| G58 略過整理後 `skipped`（互動） | 整理 → 今天先略過 | 本次收起。更多仍能進入，原資料不變。 | Q11 | 已實作但尚未驗證 | 今天略過記錄提示日，更多可再整理。核對隔日再提示和略過前後記事相同。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L1585) |
| G59 授權範圍不足 `restricted`（展示） | 外部未授金額時問消費 | 說明範圍不足，不顯示金額或受限片段。目錄使用 30 天。 | Q30 | 已有新版規格取代 | 目前不得對外提供片段。模擬會排除未授權金額，未實作外部對話說明，保留拒絕測試。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3362) |
| G60 解鎖完成 `unlocked`（展示） | 模擬購買成功後的 Pro | 標示已解鎖，可回今天。只在本次試用有效。 | Q32 | 原始展示或概念功能 | 隔離交易畫面顯示模擬狀態，沒有實際商店權益。不得以成功鍵或重裝模擬作正式解鎖證據。 [實作](https://github.com/pcedison/noteonce-app/blob/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87/R1-05/index.html#L3372) |
