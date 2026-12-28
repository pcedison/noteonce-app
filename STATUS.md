# NoteOnce 工程進度

> 2026-12-28 #124 已整合至 6bb1cf3ef32e6c6d4a901b2a7ae3fa813c969d52，`R1-05` 樹 0f3232d2：寫到一半的草稿，剛打完就強制終止也不會少字。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 31 項、iPhone 適用的 28 項都通過，Android 一項單獨重跑。合併後主線的一輪，Android 31 項同一輪全過，iPhone 只有「提醒」沒過，單獨重跑通過，原因未確認。實機未測，RC1 未凍結。

> 2026-12-28 #117～#121 已整合至 80538d60450c467346d65ab7109e50f355c7aa26，`R1-05` 樹 c371fd4a：補修外部健檢第二輪找到的問題；晚間整理改成一般通知；拿掉搜尋小卡、固定問答與中文版的「事件資料」欄位。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 30 項、iPhone 適用的 27 項都通過過，各一項單獨重跑。實機未測，RC1 未凍結。

> 2026-12-27 #114、#115 已整合至 d980818fedade6d384ad947a3874a43f3fd168f3，`R1-05` 樹 bad752ec：Android 離開再打開後讀屏讀得到全部記事；測試工具支援 iOS 27、iPad 新視窗與摺疊機。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：iPhone 適用的 28 項同一輪通過，Android 31 項通過（一項單獨重跑）。實機未測，RC1 未凍結。

> 2026-12-27 #112 已整合至 a8a90e5346d1236c2c34c28a28adc4f114610bb8，`R1-05` 樹 b3cf38ef：修正外部健檢查出並重現的問題（存檔中的點擊、讀屏位置、兩支手機合併備份、摺疊機與 iPad 版面）。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 31 項、iPhone 適用的 28 項都通過過，各一項單獨重跑。實機未測，RC1 未凍結。

> 2026-12-27 #109 已整合至 f911ffaaee61658826bcbecd1722183de1d32dab，`R1-05` 樹 80951dd1：存檔中按「復原」不再救錯則，存檔中打的字不再不見。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 31 項、iPhone 適用的 28 項都通過過，其中 Android 1 項、iPhone 2 項單獨重跑。實機未測，RC1 未凍結。

> 2026-12-27 #107 已整合至 5f57f134508322aec166a68ffa377f1aa36456d7，`R1-05` 樹 9ffc0b02：存檔時與剛打開月曆時，按鈕不再沒反應。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 31 項、iPhone 適用的 28 項，一輪全過。後續小修正在 #109。實機未測，RC1 未凍結。

> 2026-12-26 #105 已整合至 d4c3427ccade3c73e781ab4e41e9295a45b8738f，`R1-05` 樹 e42d0032：保留綠色配色「森綠」。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 31 項全部通過，iPhone 適用的 28 項都通過過，兩項單獨重跑。過程中查到按鈕會被忽略的缺陷，修正在 #107。實機未測，RC1 未凍結。

> 2026-12-26 #103、#104 已整合至 c8a7dc849188e125507b3b3d8b5b85cd90384ec8，`R1-05` 樹 e10ae40f：新標誌「透光・夜藍」，預設外觀改成夜藍。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 31 項全部通過，iPhone 適用的 28 項都通過過，其中「冷啟動」單獨重跑。實機未測，RC1 未凍結。

> 2026-12-25 #99、#101 已整合至 3650cb5fbdcda5326acaebe49f91bb1acdba9305，`R1-05` 樹 cb4aa91d：英文、繁體、簡體三種介面，開場與歡迎頁，提醒狀態即時更新。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：Android 31 項、iPhone 適用的 28 項全部通過，iPad 相容模式 13 項都通過過，其中幾項因測試工具問題修正後單獨重跑。兩端各 20 次確認後終止，零遺失、零重複。更正：舊紀錄的 iPhone「當機 0」因檔名寫錯不算數，這一版改正後為 0。#33、#39 已結案。實機全部未測，RC1 未凍結。

> 2026-12-25 合併提交 316cb4dd60f1212d8d48fe212e658d3c5965ce6c 本身的整輪完成。[證據](evidence/native-rc-20261224/README.md)：Android 29 項同一輪全部通過，iPhone 26 項中 25 項同一輪通過，「文字安全」單獨重跑通過。兩端在同一提交各 20 次確認後終止，零遺失、零重複，#39 條件達成，待負責人結案。#67 補上暖啟動與首次可操作時間，尚缺啟動途中的逐格畫面。新發現繁體中文 Android 的時間欄位看不出上午與晚上，修正在 #99，未合併。實機全部未測，RC1 未凍結。

> 2026-12-25 #96 正式識別與準時提醒已整合至 316cb4dd60f1212d8d48fe212e658d3c5965ce6c，`R1-05` 樹 3353bcea。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)：iPhone 適用的 26 項全部通過，Android 29 項都通過過，其中「準時提醒」因量法問題改正後單獨重跑。兩端各 20 次確認後終止，零遺失、零重複。App 識別 `com.vibebrick.noteonce`、儲存位置與通知前綴首次公開後不可再改。隱私權政策與支援網頁已在 vibebrick.com/noteonce 上線。實機全部未測，RC1 未凍結。

> 2026-12-25 #89、#79、#90、#91、#92、#93、#95 已依序整合至 66dba5bc2c01f7f87931b958244bebaaaf3f7740，CI 與回歸成功，該提交的原生整輪測試已取消，改測 #96 的內容。[雙平台模擬器證據](evidence/native-rc-20261224/README.md)來自 `R1-05` 樹相同（ca356cc7）的測試分支：Android 28 項同一輪全數通過，iPhone 適用的 26 項分三次都通過過，iPhone App 在 iPad 相容模式 9 項通過 7 項。「網頁程序被收回」後讀屏漏讀的原因已查明，由 #93 修正，只驗過 WebView 133。Android 提醒晚到 173～445 秒，準時提醒與正式識別見上一則 #96。[分層表](RC1.csv)未測 207 → 169、部分通過 61 → 99、受阻 2 不變。實機全部未測，RC1 未凍結。

> 2026-12-23 #73～#78、#80 已依序整合至 4d679f5f00b26096d726f8f6a4b6fa17504a6d3a，CI 與回歸成功，native 跳過。App 內副本 #82 與介面一致性 #83 待審，#79 仍為草稿。[60 張設計逐一比對](evidence/opus-20261223/design-review.md)完成，桌面 44 張、延後 11 張、須在手機上看 2 張、非 App 畫面 2 張、沒有對應畫面 1 張。RC1 未凍結。

> 2026-12-23 [接手健檢與資料可靠性修補](evidence/opus-20261223/README.md)　新發現新增中斷後整庫永久唯讀的 P0，修補與恢復路徑見 #73～#80，均待審。全部為桌面證據，#39、#67、#33 保持開啟，RC1 未凍結。

> 2026-12-22 [iOS 匯入後快速終止與啟動畫面複查](evidence/postimport71/README.md)　舊包 7e45412 重新勾選及改名合併每日重複兩次冷開一致。PR #71 修正載入前範例日期。#39、#67 原生驗收尚未完成，RC1 未凍結。

> 2026-12-22 [啟動畫面修正及量測程序](evidence/startup69/README.md)　PR #69 已整合至 35aed98c072d627608a4d0ce7ca9be34bd210049。#67 原生效果、冷暖開及首次操作仍待驗。#39 尚未補齊，RC1 未凍結。舊包不計入新提交。

> 2026-12-22 [原生追驗](evidence/native67/README.md)　Android 搜尋冷開及重查通過。iOS 匯入與勾選變更保留，啟動白畫面另追蹤 #67。#39 未關閉，RC1 尚未凍結。

> 2026-12-22 [既有包補驗](evidence/rc1-7e45412/README.md)　7e45412 桌面補驗拒寫、雙頁衝突、匯入中斷、20,001 筆往返及回歸。Android 074501e 十次快速停止冷開相符。iOS 7e45412 回復後勾選冷開相符。分版記錄，#39 與 RC1 仍待驗。

> 2026-12-22 [原生補驗](evidence/rt62/README.md)　iOS Simulator 7e45412 完成 #39 空庫快速終止冷開 20／20、同版覆蓋與本機備份往返。Android 備份往返使用同樹的 074501e，仍需同 SHA 重驗。#39 保留，RC1 尚未凍結。

> 2026-12-22 更新　[PR #62](https://github.com/pcedison/noteonce-app/pull/62) 已合併至 7e4541234dd3f568185f4cbc4f7cc60915517125。Android 本機測試包已驗證安裝、離線冷開、快速終止與提醒停用修復。見 [分版本證據](evidence/android-22c3b0a/README.md) 及 [分層表](RC1.csv)。#39 尚缺 iOS 與同提交雙端核對。RC1 未凍結。以下舊紀錄保留供追溯。

> 2026-12-22 已整合 #55～59 至 [26c747ebaec04ef9031ea6bd2e25bd416797aea9](https://github.com/pcedison/noteonce-app/commit/26c747ebaec04ef9031ea6bd2e25bd416797aea9)。見 [最新桌面證據](evidence/calendar-d097bd8/README.md) 與 [分層表](RC1.csv)。37 列部分通過、78 列受阻、155 列未測。#39、原生建置容量、同版雙端安裝與升級驗證仍阻擋 RC1。下一步先複核建置資源，再按 Android、iOS 順序驗證。舊版紀錄不併計。

> 2026-12-22 以 [RC1 決議](RC1.md) 及 [分層紀錄](RC1.csv) 為準。未達標進階模型與系統入口、外部授權及 G45、同步與交易已准延後。安全回歸保留。#39 仍阻擋。尚未凍結。

本專案以 GitHub 為唯一正式工程進度來源。[固定入口](https://github.com/pcedison/noteonce-app/blob/engineering/status/STATUS.md) · [驗收清單](ACCEPTANCE.md) · [進度異動紀錄](https://github.com/pcedison/noteonce-app/commits/engineering/status/STATUS.md)

## 2026-12-22 首發收斂

先讀 [首發計畫](RELEASE-PLAN.md)、[驗收清單](RELEASE-CHECKLIST.md)、[阻擋項](RELEASE-BLOCKERS.md) 與 [雙機流程](DEVICE-ACCEPTANCE.md)。#52 已整合原始規格，#53 已合入 `integration/next` 的 `bd5d290599695a35c289953543f71b1f6d8793dc`。先前 ZIP 缺失及 58fc9e2 原句失敗保留為歷史。合併後 CI 和回歸成功，native 跳過。最新[電腦檢查](evidence/release-bd5d290.json)不替代原生驗收。

未凍結 RC1，先保護新庫與快速終止資料，再驗遷移及離線升級。外接工作區只完成小型試驗。保留主線、候選與回滾點，未授權部署、收費、正式同步或對外送出記事。

## 2026-12-22 原始交接包核對完成

[原始 60 情境、40 案例與逐項差異](plans/green-v1/README.md) 已按指定雜湊與整合版 58fc9e2 核對。下方原包缺失屬先前紀錄，來源阻擋解除。#9 連續巡覽仍未完成。G27／Q25 本機原句失敗，G40 尚待鎖屏與冷開實測。保留 38／18／4 和 26／13／1 歷史統計，不計入新候選。

已依授權清理三項開發快取，保留使用中的環境與測試資料，空間仍不足。暫緩大型建置與雙機排程，先處理容量，再依序驗 Widget 冷點、Apple 原解析、原生條件確認、Android 降級、雙平台離線安裝與升級、全套 G／Q 及同一候選回歸。#50、#51 保持獨立。

## 2026-12-22 中斷後續驗

整合仍為 `58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87`。以下為增量紀錄，舊表與歷史統計不變。

- [Android 探針 #44](https://github.com/pcedison/noteonce-app/pull/44) 在 API 35 arm64 離線模擬器首次實際呼叫 SDK。背景 checkStatus 一次，119 ms 回覆 **UNAVAILABLE（0）**，無例外、逾時或生成。先前中斷在套件識別、開機及連接埠預檢，均未呼叫 SDK。這次驗證了 Android 15 的 appId、唯一 UID 和關機說明雙串流解析。測試套件已卸載，權限、設定及停止狀態相符，模擬器與 ADB 均 exit 0。原 60 檔內容與 LocalStorage、IndexedDB 封存雜湊相同，另新增兩個 DataTransport 資料庫相關檔案。未推定寫入者、內容、網路行為或歷史 notReady 的唯一原因。[去敏結果](evidence/mac-20261221/sdk-observation-1222.json)
- [條件確認 #41](https://github.com/pcedison/noteonce-app/pull/41) 在 4abaa759 使用預標的 12 題與合成解析結果。[路徑結果](evidence/mac-20261221/conditional-challenge-1222.json) 全符。A 未呼叫模型，歷史 8/12 未通過。B 以虛構資料驗 3 題的 5 個候選選項，均按所選字詞查詢。C 純規則為直接 3、確認 2、阻擋 7，漏品牌題由問題原文保留完整品牌。D 合成解析觸發確認 3/12，誤觸 0、漏觸 0，直接 2、阻擋 7。E 逐項核對 2 個直接與 5 個確認選項，預約取 ID 2、文字取 1 和 2，今日購買排除 12 月 8 日舊資料，未採私人 ID 3。兩個歧義題無唯一正解，未計入原始主題準確率。此為測試資料驗證，真人確認與原生驗收仍待測。
- [Apple 實驗工具 #43](https://github.com/pcedison/noteonce-app/pull/43) 保留原始輸入，106 項離線測試通過。欄位順序不採用，未再生成。#36 最新本機 App 兩冷各三題與逐題答案仍待驗。
- iOS Widget 再測先後因磁碟不足和記憶體壓力正常關機，均未完成點擊。第二輪前後 177 檔及 3 筆本機儲存一致。原首次冷點未啟動仍未通過。原 G01～G60 正確 ZIP 仍缺，保留 38/18/4 與 26/13/1，尚未安排雙機。

## 以下保留先前階段紀錄

## iOS Widget及Apple新實驗：未通過範圍不補判

同一既有3c／iOS27.2 Release build3已由真SpringBoard搜尋／預覽／加入Widget，僅顯示泛化標籤；首次cold真tap一次卻仍Home、Main PID未啟。OS確收到widgetURL action，App scheme與compiled Widget URL一致；一次普通simctl launch正控制成功，**不抵銷Widget tap未通過**，暖開／草稿未執行。根因未知，不先歸咎簽署；新Widget已真UI移除，正常shutdown0，前後r110／oldr105 raw712560…a1822、4筆／rule／skip及全部LS rows exact。[原生去敏證據](evidence/mac-20261221/ios-widget-3c.md)。 後續同包獨立I真App icon及U固定URL各一次：I成功，U須iOS系統「打開」確認後才啟App；兩者只列aux，不重測／抵銷原Widget FAIL，不證cold default today的route覆蓋。4筆／rule／skip／oldorigin與3LSrows仍exact、正常shutdown；CC582因兩個同scheme／同名包保留而不能作乾淨對照。

Apple topic-first的單次host ABBA已完成恰24次生成：baseline topic6/12、topic-first7/12，原三題各3/6，兩者intent各12/12；兩compiler／四model process皆exit0、NSError0，CLI1是語意未達標。**不採用欄位順序變更、不重試或追加此假說模型次數**；24額度已耗盡，原8/12仍failed。這不是App兩冷gate或未見題驗證，也不證CI MMS1026已修。停後自有PID／groups／後代0、全域guard clear，來源與產物保留；原V2／V3／V4失敗及反例仍留。[完整歷史與新ABBA證據](evidence/mac-20261221/apple-topic-order-first-attempt-stopped.md)。

Android notReady另採不改產品的SDK-only testAPK方案；pinnedbeta4四status／timeout／error分開，禁止generate/download/warmup。純Python protocol12項與獨立審查完成；JDK17真正javac/java Core控制測試均exit0（含blocking cancel/close），後續testAPK編譯／簽署工具皆exit0，原checker因aapt格式及R8 metadata例外而fail完整保留；獨立直接signedAXML／DEX核對後另列a74a3df3…／24,979B的artifact_verified=true、runtime=false。後續首次runtime啟既有VM卻在SDK前metadata guard受阻（安裝／SDK皆0），原正常收尾因help在stderr而停，另以fresh身份正常guest／server救援並獨立確認資源clear；原failed回條不改。這不當readiness或模型通過。獨立QA分支本輪仍待提交；[去敏準備與Java證據](evidence/mac-20261221/android-sdk-probe-preparation.md)。

## Android PR42修後增量，原3c失敗保留

[PR42](https://github.com/pcedison/noteonce-app/pull/42)來源80922df、離線Debug APK `3afb7cde…89251` 已完成完整assembleDebug exit0、真正All Apps靜態捷徑與Home Widget暖／程序冷開、兩日草稿與已存資料核對。獨立複核未見受影響案例的P0／P1，遠端CI／回歸全綠；已正常合併至 `58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87`，整棵tree與已審查809完全相同，native產物仍如實標809。[整合等值與保護refs](evidence/mac-20261221/shortcut-integration-equivalence-58fc.json)；合併後[CI50728878531](https://github.com/pcedison/noteonce-app/actions/runs/50728878531)與[regression50728878530](https://github.com/pcedison/noteonce-app/actions/runs/50728878530)均completed success；native job skipped，不代替原生或雙機驗收。冷開是固定App UID的一次SIGTERM，原amkill未進cached保持BLOCKED，不是Q09 force-stop或實機驗收。案例間helper訪問下一週產生一筆既有daily記事，已明列4→5筆baseline與失誤，原4筆／rule／skip不變，不聲稱整輪零寫入。後續fresh Widget id6實際Add、無credential的Asleep→Awake及guest真OS受控跨午夜均已有窄證據；時鐘／原權限復原、正常guest shutdown／wrapper exit0完成。憑證鎖屏、自然午夜、iOS入口及全R4仍未通過；[去敏證據、真入口PNG與原回條hash](evidence/mac-20261221/android-shortcut-80922.md)。

## 原生 P0：修補已整合，分層電腦回歸通過

[#39](https://github.com/pcedison/noteonce-app/issues/39)已在原整合 `927e5e06761ab047cfdad87e2a78529a41a2f5df` 的完整嵌入 Hermes Android Debug APK、專用 API35 arm64 AVD 真實重現：new r110 origin 從未匯入的空庫，`previousAvailable=false` 且無 restore COMMIT／PENDING。由真 UI 新增一筆並勾選一次，等 ready、submitting=false、pendingAdd=null，UI／localStorage getter／baseline／snapshot 一致後約 547.6ms，僅 force-stop 自己的 App，再冷啟成 0 筆，新增與勾選均未保留。這輪沒有 VM 停機或 guest sync；不能先歸因為 VM 快取。

已匯入、`previousAvailable=true` 的 restorepoint 對照在 183ms 快速終止及 HOME30s 後保留，**不能外推 default 路徑通過**。同步 setItem/getItem 或 UI ready 不能當落盤證據。修補已經獨立 PR #40 進入上述7f84a47工程整合，受控測試確認同步主庫回讀後過早刪除 Add 回條的持久化缺口；修補改用 strict 完整 checkpoint，已完成下方分層原生回歸，原失敗留作歷史；不能靠等待30秒視為修好。修後須以同一新 SHA 重驗 default／post-import／undo 等路徑及兩平台離線／升級。這是新增量 fail，歷史 26／13／1 與 38／18／4 不變；其餘原生／AI 修繕持續，手機驗收維持受阻。

## PR40整合7f84a47快照，最新為上方58fc9e2

[PR40](https://github.com/pcedison/noteonce-app/pull/40)已正常合併到 `integration/next`，最新提交 **`7f84a47cb7c1813a5fea239dca42ba85a17b1ea1`**。它與已審查 d37 的完整 Git tree 相同，App subtree亦與native來源3c相同；[整合等值紀錄](evidence/mac-20261221/durability-integration-equivalence-7f84.json)。沒有重設遠端；main／candidate-r1-05／rollback及原標籤已再次核對未動。整合 [CI 50718104746](https://github.com/pcedison/noteonce-app/actions/runs/50718104746) 與[回歸 50718104771](https://github.com/pcedison/noteonce-app/actions/runs/50718104771)均已completed success，head皆為7f84a47；此CI的native job為skipped，不補判新原生或手機驗收。

PR36與PR41仍draft／未整合；原AI 8/12未達標、G01–G60正確ZIP未取得、正式識別／簽署與雙機仍未完成。不將資料修補的通過加到舊26／13／1或38／18／4。iOS exact7f的generic-device未簽署Release已真正完成iphoneos arm64編譯／產物檢查，JSI device slice是實際編譯而非上游stub；App／Widget／8framework／2dylib的minos≤16.4、FoundationModels弱載入、unsigned與dSYM核對通過。前兩次工具sandbox失敗及首次postcheck保留，runtime=false；[去敏產物證據](evidence/mac-20261221/ios-generic-device-7f84.md)。未登入／註冊／簽署或安裝實機，不稱正式手機驗收ready。

## 最新原生入口與注音增量：R4 新 P1，Q02 仍待實機

以下保留原3c測試快照；修後809增量見[新證據](evidence/mac-20261221/android-shortcut-80922.md)。3c包／7f完整App tree等值的真Pixel Launcher測試：Home widget實際Add與暖tap，同document保留兩日期草稿；靜態捷徑暖tap則同PID、stopped=false卻重建Activity／WebView，兩份未儲存草稿清空，已存完整raw不變。R4維持未通過，[獨立draft PR42](https://github.com/pcedison/noteonce-app/pull/42)的固定today中繼Activity僅有host3項／Java編譯／本機ci/verify通過，新APK及真Launcher重驗仍待完成。原3c FAIL保留，程序冷開／鎖屏喚醒／跨日未補判。[去敏原生證據](evidence/mac-20261221/ime-and-entrypoints-3c.md)

同一iOS build3完成實際繁體注音軟鍵盤ㄋㄧˇ：第一次軟Return只組字、第二次恰新增一筆「你」，cold與唯讀副本完整raw同60806662ef4224c5，原筆／rule／ordinary927資料不變。硬體HID未可靠操作，實體雙機、其他組字及全Q02仍未驗；iOS真Widget加入／點擊與AppGroup仍受阻。不以這些有限增量重算歷史Q／G統計。

## PR #40／#41 分層驗證紀錄（含整合前快照）

- [資料修補 #40](https://github.com/pcedison/noteonce-app/pull/40) head `3c59758d9fb5c973c5cfcf196079403566a5ad5d`：產品修補 `1d15b73` 的 14 組受控持久化／CAS 測試與單 Chromium 11 項通過。Android 同一 `1d15b73` ordinary embedded APK 在專用 cloned OS 上做兩次獨立 fresh App 初始化，未匯入／無 COMMIT、PENDING／previousAvailable=false；UI Add→done 成功後分別約 189.9ms／140.5ms 開始 force-stop，冷開皆 fullraw exact、1筆 done=true。沒有 guest sync、VM停機或等待flush。這不是 fresh OS，也尚未完成修後雙平台升級與手機驗收。
- 初版 #40 遠端兩組 browser QA 因 async strict ACK 前立即讀舊 store 而失敗，原 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50712222361)／[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50712222206)保留。`3c59758` 只修測試觀察邊界，產品／HTML／native 與 `1d15b73` 相同；本機三尺寸 qa/device 各21、audit19、more4、ci/verify 通過，更新遠端 CI 仍待核對。
- [主題確認原型 #41](https://github.com/pcedison/noteonce-app/pull/41)獨立 draft：早期33項合成 UI 通過；獨立先標註24題再測，初版 route20/24、topic21/24，另6題初版1/6，失敗原樣保留。未支援費用／用途／選擇／排除／複合條件曾被吞成題名，已加入保守語法族 gate、自然逗號及禮貌前綴修補；複驗24題為23/24，額外6題6/6，剩一題日期位置保守拒答。有限語法不能當普遍可靠；A原模型未在此量測，8/12仍未通過。原型依賴#40，未正式採用或發布。
- PR #36 最新 `d3a0d90c8a0fd1fa825fec06351b53953660383b` 的[CI](https://github.com/pcedison/noteonce-app/actions/runs/50715998548/job/156497191760)已完成：App選SDK/runtime26.5相符，兩cold available仍六次完整1026鏈生成失敗、0plan；host plain／typed均deviceNotEligible，guard skip、0次生成，無host NSError或語意分數，不能稱0/4失敗。其餘CI jobs與[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50715998566)成功不抵App smoke failure；詳[單次host安全摘要](evidence/mac-20261221/apple-ci-50715998548.md)。A raw topic8/12仍未通過，PR36 draft未整合。

最新 [PR40](https://github.com/pcedison/noteonce-app/pull/40) head `d37faae4405e556d05ed130029f9989dbc49b453` 的 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50716694359)與[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50716694369)全成功。它相對3c僅改root測試helper，完整App tree `abf5de2d6c2d2997335bb34372865f2371e27e41` 相同；真正strict completion事件取代300次event-loop輪轉上限，並強化第2個full checkpoint未commit前仍不能回覆成功。不是產品等待或驗收放寬。

3c 的Android兩輪default及八步功能cold、同ID升級已完成；同一iOS unsigned Release build3在fresh App完成done／edit＋daily冷開，亦完成old1同ID覆蓋、真picker取消／preview中斷／確認、persistent undo到0再restore4及cold，舊r105與新r110完整raw同712560…a1822。iOS實際AppData UUID變更的過強assert失敗保留，logical資料全等；iOS commit中點／真I/O故障、AppGroup／Widget與實機未據此通過。詳[去敏原生證據與限制](evidence/mac-20261221/durability-native-3c.md)。以上為2026-12-21 PR40合併前快照；目前已整合至7f84a47，不宣稱全專案或手機驗收已通過。

PR41先前c000快照：本機68 work、39項合成UI及原extended／10k、50k perf／五尺寸flows通過，A未量測、B4次／C7次／E11次選定結果與來源分開；固定及獨立挑戰樣本的初版失敗保留，修後同題回歸24/24＋6/6，不再稱新保留驗證集。資料依賴PR40已整合至7f84a47；PR41 head `c00020f599c25bdf36c07c8dba2dec46746d853b` 的[CI 50716865562](https://github.com/pcedison/noteonce-app/actions/runs/50716865562)及[回歸 50716865542](https://github.com/pcedison/noteonce-app/actions/runs/50716865542)已completed success。此CI native job為skipped；原型仍獨立draft、未整合，未完成原生／OS／雙機驗證，合成結果不計A原模型成績。

PR41新增的獨立26題條件挑戰（先封存labels再執行，SHA256 `1b3b6cd2aea4df3da8288dbc7dae5eb0b750f91d1a122dd35d51d1093baab3ec`）在c000的rules／synthetic-raw route各13/26；退款／優惠／點數等13筆被吞成topic。中間補丁的review-informed同族6題僅1/6、另24題13/24，原始失敗、封存標籤與中間guard均保留，沒有改判模型成績。

最新PR41 head `4abaa75955c382fbaa17594d6af862da07dbd54c` 已在buy subject候選前加時間／動作狀態／明確狀態子句邊界，quote僅完整subject才literal，未表示條件不能由確認豁免；到底／究竟由anchored問句框架消耗。相同26題及24＋6題三種raw情境回歸通過；72 work、45個exact embedded Chromium checks、ci/verify及[CI50722274752](https://github.com/pcedison/noteonce-app/actions/runs/50722274752)／[regression50722274767](https://github.com/pcedison/noteonce-app/actions/runs/50722274767)均成功。B仍4次、C直接答案7次／拒答11次、E11次；額外1次synthetic-raw拒答不算A。兩個既有記事框架預標歧義不改標求綠。這些已用於開發，只稱固定回歸，不能證任意語意可靠；原型原生／OS未驗、維持draft，raw8/12仍未通過。[設計與完整失敗／回歸證據](https://github.com/pcedison/noteonce-app/blob/4abaa75955c382fbaa17594d6af862da07dbd54c/docs/conditional-topic-confirmation-design.md)

Apple一級文件另確認Simulator推論要求宿主Mac的Apple Intelligence啟用且ready；d3同次CI host卻deviceNotEligible，屬未滿環境前提，仍不證1026含義／唯一根因，原六次App生成失敗及host零次嘗試均不改判。[宿主前提與診斷界線](evidence/mac-20261221/apple-simulator-host-prerequisite.md)

同來源 `927e5e0` 的 ordinary Android 離線兩次 cold 已完成，3筆虛構記事保留、AI預設關閉；完整 source APK 不靠 Metro／下載快取。Q21 Android 同ID code1→2：舊4筆／2日期／順序／1rule／1skip、native備份、new origin空、old origin真LevelDB保留、picker取消／確認／preview中斷／受控commit中斷回滾／persistent undo與cold已有分項證據，仍非手機通過。iOS old1 同等fixture、真native備份與cold、唯讀SQLite比對已完成且完整容器保留，尚未覆蓋新修補。iOS `927e5e0` 的 default 快速終止這輪未重現Android失敗，時序不同，不能否定Android P0。最終仍須用最新候選 SHA 完成同平台修後驗證，再集中安排雙機。

## Mac 接手進度 · 2026-12-21

**電腦端工作持續進行，尚未安排雙機驗收。** [接手追蹤 #32](https://github.com/pcedison/noteonce-app/issues/32)。已全文核對三份交接文件、Issues、相關 PR 與 Actions，固定起點為 `db80a21748196bd6a20e012151cd3633b50cd90c`；只整合已通過項，現已經 #35、#37、#34、#40、#42 前進至 [`58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87`](https://github.com/pcedison/noteonce-app/commit/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87)，沒有倒推或覆蓋既有成果。主線、舊候選、標籤及回滾點保留。

- [#35](https://github.com/pcedison/noteonce-app/pull/35) 修復 Mac 無 `/proc` 造成的測試阻塞，並補齊 fix 分支與 integration PR 的回歸觸發。最新提交 `2361fb4d191d046de7e99c67ddf9edf722b2fbc6` 的 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50699590641) 與[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50699590612) 成功，已隔離整合（merge `61c7580719b44fe3ecc24afdf86247e69a81cfdf`）。行程所有權檢查在正常與兩種 Python 最佳化模式皆通過；只對專屬測試 profile 強制結束並驗重開。
- [#34](https://github.com/pcedison/noteonce-app/pull/34)／[#33](https://github.com/pcedison/noteonce-app/issues/33) 分開處理本機通知匯入與伺服器註冊的 Keychain 副作用。最終 head `023ee1a63b83d36dd94c2ca6531b71a68c0c3ef6` 的 22 項測試、[CI](https://github.com/pcedison/noteonce-app/actions/runs/50702899769)及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50702899806)成功，已隔離整合（merge `927e5e06761ab047cfdad87e2a78529a41a2f5df`）；另修正獨立 App 的 Expo Go 舊指引。Android 實際拒絕、允許、排程、取消、背景送達與點擊回日期已有增量證據；本輪以基線原生 APK 加該 JS 修補驗證，不是完整重新建置或離線候選。iOS 已實測拒絕後無排程、設定允許、切 Settings 背景真送達，以及取消後跨過原定時間未送達；三筆虛構資料與 AI 關閉狀態保留。這些仍是分層增量，不是完整離線候選。
- [#36 最新完成 CI](https://github.com/pcedison/noteonce-app/actions/runs/50715998548/job/156497191760)，head `d3a0d90c8a0fd1fa825fec06351b53953660383b`：App兩cold皆available、SDK/runtime26.5.0相符，仍六次 `GenerationError -1 → 同domain -1 → ModelManagerError 1026`，全部truncated=false，0plan、無語意score。CI hostOS26.7.3／macosx SDK26.5.0的plain與typed均deviceNotEligible，guard正確skip，兩process未timeout／stderr0B／0次生成，因此無host NSError鏈或語意分數，不能稱四次生成失敗或0/4。host非阻擋step不抵原App smoke failure；只觀察到availability差異，1026因果未證實，詳[安全比較紀錄](evidence/mac-20261221/apple-ci-50715998548.md)。
- [#36 前次完成 CI](https://github.com/pcedison/noteonce-app/actions/runs/50713071507/job/156487782019)，head `b14b36b77fc46c2d455ad3e27a529d6be417c071`：host26.7.3，可用iOS runtimes26.2.0／26.4.1／26.5.0，選26.5.0與SDK26.5.0相符；兩cold均available／繁中true，仍各三次SIMERRORNSError1，六筆同安全鏈 `GenerationError -1 → GenerationError -1 → ModelManagerError 1026`、truncated=false。0可用plan，無語意score；編譯、安全診斷及其餘CI／regression通過但native smoke失敗。不能僅以先前選中26.4.1解釋全部現象，1026及跨環境原因仍未證實；該輪尚未執行CI host單次plain／typed比較。詳[安全inventory與結果](evidence/mac-20261221/apple-ci-50713071507.md)。
- [#36 前次完成 CI](https://github.com/pcedison/noteonce-app/actions/runs/50709356012/job/156476178105)，head `a869d61e76c896aeb31c34af870f9f0b2342b4bd`：編譯與安全診斷測試通過，但兩次冷開均 `ready-apple-SIMERRORNSError1-SIMERRORNSError1-SIMERRORNSError1`。兩筆 availability 均 available、supportsZhHantTW=true，app runtime26.4.1／SDK26.5.0；六次原生生成呼叫失敗，皆有完整且未截斷的 `GenerationError -1 → GenerationError -1 → ModelManagerError 1026` 安全鏈。可用 plan 為0，沒有可評分的語意輸出，不能把生成錯誤當六次語意答錯；原生 smoke 仍失敗。完整可用runtime清單未印，記 unknown；1026含義及版本因果未證實。詳見[安全診斷摘要](evidence/mac-20261221/apple-ci-50709356012.md)。PR36維持draft、未整合。
- [#36 前次](https://github.com/pcedison/noteonce-app/pull/36) `d735842f3d608ba2842a2844448384819a38fea8` 的[原 macos-26 工作](https://github.com/pcedison/noteonce-app/actions/runs/50699456818/job/156444724328)編譯與安全診斷測試通過，但兩次 App 冷開均為 `ready-notReady`，沒有進入推論、沒有新 NSError 鏈。Mac 的 macOS 27.3／Xcode 27.2／iOS 27.2 原生編譯成功，兩次冷開、每輪六題均完成推論，意圖 12/12、主題 8/12，沒有在本機重現舊 CI 的 NSError。**Mac raw topic 8/12仍未達標，不能據此宣告 #30／#31 已修復或整合。** 最新CI雖多了安全錯誤鏈，舊#31沒有完整鏈，不能斷言同一原因或已修復。主機提示／Guide 變體仍有誤判，未採用產品變更。後續條件式互動授權與原始模型品質分開，見下項。
- [#38 最新授權](https://github.com/pcedison/noteonce-app/issues/38#issuecomment-7898578149)：使用者已明確授權有條件式主題確認，在獨立 feature 分支／PR 開發驗證。能可靠判斷完整意圖與主題時直接查詢；僅歧義、限定詞可能遺失、不完整或不能可靠判斷時，才做輕量可取消確認，不能只信模型自報信心。A 原始模型解析、B 使用者確認後查詢、C 本機規則降級、D 確認觸發／誤觸發／漏觸發、E 最終答案與記事證據分列，另加未見繁中／多品項／否定／日期／專有名詞反例。原型已推送獨立 [draft PR #41](https://github.com/pcedison/noteonce-app/pull/41)，仍在未見題與原生驗證，**未整合、未發布，不能算功能完成**；目前整合為58fc9e2；PR41最新4abaa759 CI／回歸成功仍不代替原生驗證。原六題 raw intent/topic 與本機答案／證據要求保留，8/12 仍未通過；預設 AI 關閉、只讀當次提問、不讀記事／不寫資料、無外部模型或付費。NSError 與 notReady 修繕及其餘五線工作持續。
- [#37](https://github.com/pcedison/noteonce-app/pull/37) 修正「下一次預約」「的記事」框架使正確主題仍漏答的本機問題。`f1266ea428e687102e10e181c02273a1906c119c` 的 27 項 work 測試、16 項 app 測試與獨立審查通過，與新整合基線核對後，head `6735613932927d75c082a22659fcc9bef27356e3` 的 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50700605409)／[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50700605376) 通過，已隔離整合；原生重驗接續進行。規則答案與模型主題分開計分。

`927e5e0` 的[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50703402185)及[整合回歸](https://github.com/pcedison/noteonce-app/actions/runs/50703402207)均成功。同一 `927e5e06761ab047cfdad87e2a78529a41a2f5df` 的雙平台嵌入 bundle 已編譯／核對：iOS unsigned Simulator Release 無 hook 或自有 Metro 的兩次冷開，保留 3 筆虛構資料與相同 UI 資料碼；Android arm64 Debug APK 含 NoteQuery，其離線 runtime 與另一測試識別的完整舊來源 a1853f9→927e5e0 升級已取得上節分項證據。整組離線與獨立升級尚未完成，不能視為同 SHA 候選驗收通過。

環境、測試範圍與缺口見 [Mac 增量證據](evidence/mac-20261221/README.md)及[驗收清單](ACCEPTANCE.md)。既有 debug 混合 JS 增量與本次完整來源建置分列；雙平台完整離線驗收、同識別升級、完整情境與正式識別／App Group 後台核對尚未完成。原 G01–G60 的 ZIP 來源識別已提供，但實際檔案仍不可讀，逐項定義尚未核對，見下節。[P01–P60 草案](proposals/mac-screen-scenarios-v0.md)未採用、替代用途已撤回，僅留歷史，不回填舊統計；[雙機驗收準備稿](plans/mac-dual-device-acceptance.md)尚未安排手機操作。#34 的 JS 匯入圖證據不代表原生套件不含遠端元件或全面零網路，詳見[權限盤點](evidence/mac-20261221/release-audit.md)。AI 原門檻仍是兩次啟動、每次三題原始 intent/topic 全符並核對本機答案／原文；規則答案不抵銷模型 mismatch。未部署、未發布、未啟用外部 AI、推播或付費服務。

## 原 G01–G60 恢復：來源取得受阻，尚未還原

使用者指定 `NoteOnce-Handoff-v1.0.zip`（或 `(1)`／`(2)` 複本），預期 **2,024,393 bytes**、SHA256 `628bbd90452f78f70b6689e8eba674f7ceaf63efc489ebae257e2766308285f7`。[來源指示 #9](https://github.com/pcedison/noteonce-app/issues/9#issuecomment-7898625993)已記錄；這是預期來源識別，不是已讀取或驗證成功的檔案。

本輪亦以同名及NoteOnce ZIP類型查詢已連接Drive，皆0筆，沒有取得其他來源取代原檔。獨立複查僅看 Downloads 至多兩層的 ZIP 名稱／大小 metadata：22 個 ZIP 中，同名或符合預期 bytes 的候選皆為 0；指定 basename 的 Spotlight 查詢也為 0，未讀原始內容。近似名稱檔案不冒用、不解壓；目前沒有核對到正確 hash，六份原規格均未讀，G01–G60 恢復與新差異矩陣保持**受阻／未產出**，不猜原 G 名稱、入口或 Q 對映。

取得正確檔案後才會核對 size／SHA、檢查 archive 路徑、symlink 與解壓容量，於獨立新目錄解壓，完整閱讀 `04-Screens.md`、`03-Design.md`、`qa/screens.json`、`qa/screen-review.csv`、`qa/acceptance.csv`、`reference/NoteOnce-Green.html`。原碼只供追規格，不覆蓋目前工程；逐項保留原 G01–G60 的 ID／名稱／入口／限制／預期／Q 追溯，對照取得來源時最新 integration/next（目前58fc9e2）與最新已確認產品決策，已廢棄功能不自動恢復，延伸只能 G61 以後。

矩陣準備欄位為來源檔／版本與 hash、原 G 定義、最新決策及衝突處理、取得來源時最新整合的差異（原927僅歷史）、Q 追溯、D 桌面／M 模擬器／H 實機證據與缺口。狀態依使用者要求分為：已實作且驗證通過／已實作未驗／部分完成／未實作／受阻／新版規格取代／原始展示或概念功能；demo、mock、瀏覽器替身不當原生實機。這只是取得來源後的工作準備，沒有填造 G 列。去敏與公開檢查通過的衍生規格、矩陣及來源版本紀錄，才會另開以 engineering/status 為 base 的獨立文件 PR；不上傳整包 ZIP 或未審附件。P 草案不取代原規格，38／18／4 與 26／13／1 歷史保留。

## 前次隔離開發進度 · 2026-12-20

**下一步移到 Mac 做原生診斷，暫緩手機驗收。** [v1.1.0-dev.1](https://github.com/pcedison/noteonce-app/tree/v1.1.0-dev.1) 為固定開發版。[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50620456195) 和[整合回歸](https://github.com/pcedison/noteonce-app/actions/runs/50620456261) 通過。

[#30](https://github.com/pcedison/noteonce-app/actions/runs/50620411172) 原生結果 0/6。[#31](https://github.com/pcedison/noteonce-app/actions/runs/50622343358) 採結構化輸出，iOS 模擬器兩次冷啟動均成功，模型回報可用，但三題共六次在原生呼叫處發生 NSError，沒有可採用結果。此分支的瀏覽器、Expo、[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50622343382) 及 Android APK 編譯通過。Android 模擬器未通過。#30、#31 均保留在整合版之外。未簽署通知的 Keychain 錯誤另查。以下進度依時間保留。

[Mac 工程接手指令](MAC-HANDOFF.md) · [固定程式碼](https://github.com/pcedison/noteonce-app/tree/db80a21748196bd6a20e012151cd3633b50cd90c/R1-05)

## 前次隔離整合紀錄

**v1.1.0-dev.1 · 隔離工程整合，不供上架。** [integration/next](https://github.com/pcedison/noteonce-app/tree/integration/next) 已快轉至 db80a21，包含 #17–29 的開發與驗證工作。主線與舊候選保留。回退整合前狀態取 f7f8d97 的新副本。資料庫不可直接降版。

- [#27](https://github.com/pcedison/noteonce-app/pull/27) 修正查詢範圍與品項限制。[#28](https://github.com/pcedison/noteonce-app/pull/28) 裝置 AI 預設關閉，設定允許後仍需手動啟動。[#29](https://github.com/pcedison/noteonce-app/pull/29) 增加容器資料邊界測試。CI 及回歸已通過，詳見[增量證據](ACCEPTANCE.md)。
- [#26](https://github.com/pcedison/noteonce-app/actions/runs/50618900992) 的 iOS 模擬器啟動兩次均回報 ready-apple。Android APK 驗證成功，但模擬器受阻。[#30](https://github.com/pcedison/noteonce-app/pull/30) 另測繁中原生推論，尚未納入本整合點。硬體、正式帳戶及發行皆未驗收。

[Mac 工程接手指令](MAC-HANDOFF.md) · [固定程式碼](https://github.com/pcedison/noteonce-app/tree/db80a21748196bd6a20e012151cd3633b50cd90c/R1-05)

## 以下保留原候選及歷次核對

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
| R3 搜尋與語意 | 本機規則、裝置能力檢查、解析介面與原文核算 | 真機推論、繁中命中率與不可用時的操作 |
| R4 系統整合 | 通知及授權模擬、小工具來源 | 實際送達、系統入口、授權隔離 |
| R5 發布驗收 | 雙平台工程與程式匯出 | 原生編譯、簽署、安裝升級、發布範圍及真人回訪 |

## 每次交接與變更

1. 先讀本頁，用固定提交核對產品與回滾基準。聊天、交接包與本機工作只供參考，未同步的變更標記為待登錄。
2. 以產品版本識別候選，以 R 編號分類工作，以 Q 編號對照驗收。每項工作連結 Issue、分支、提交及 PR，尚未建立者明列待辦。
3. 完成宣告要附測試環境、範圍、結果與證據。模擬、瀏覽器、原生及實機分列。未驗項目不得轉記為通過。
4. 整合或發布前更新本頁及驗收清單，列出版本、固定 SHA、回滾點與已知限制。文件提交不改變產品版本。公開紀錄不含密鑰、個人記事或原始測試資料。

## 追蹤與審查

- [v1.0.5-candidate.1](https://github.com/pcedison/noteonce-app/tree/v1.0.5-candidate.1) 已核對指向 a1853f9。這是工程候選標籤，尚未發布。早期快照沒有補造提交。
- 14 張 [Issues](https://github.com/pcedison/noteonce-app/issues) 已逐項對照 [驗收清單](ACCEPTANCE.md)。原有 26 組通過保留作回歸基準，未因 CI 成功改判任何受阻項。
- [草稿 PR #15](https://github.com/pcedison/noteonce-app/pull/15) 在 ci/v1.0.5-checks 新增唯讀檢查。[首次 Actions](https://github.com/pcedison/noteonce-app/actions/runs/50615367229) 的 baseline、expo 成功，涵蓋重建、啟動替身、Node／React 測試、iOS 與 Android Hermes 匯出。尚未併入候選或主線，未設為強制檢查。非原生安裝或實機驗證。
- [草稿 PR #16](https://github.com/pcedison/noteonce-app/pull/16) 提出產品、主線與回退方案，已核准隔離開發，未授權合併主線。回滾分支與主線未變動。
- ops/record-v1.0.5-candidate-1 僅用於一次性標記，不併入產品。版本標籤的寫入權限與日常唯讀 CI 分離。

## 隔離開發啟動 · v1.1.0-dev.1

- integration/next 自 d206bda 建立，產品基準延續 a1853f9，帶入 PR #15 的 CI，不更新歷史候選。
- [PR #17](https://github.com/pcedison/noteonce-app/pull/17) 實作裝置端問題解析及原文查詢。1ea4dc6 前測兩項失敗，修正後 11 項本地測試通過。模型僅解析問題，不接外部服務。原生模型實測仍待驗。
- [PR #18](https://github.com/pcedison/noteonce-app/pull/18) 恢復 31 項虛構資料回歸。d31108f 已通過基線和 Expo 匯出，瀏覽器選擇器待修，原生編譯進行中。未關閉任何驗收案例。

## 電腦端整合 · f7f8d97

- [隔離整合點](https://github.com/pcedison/noteonce-app/commit/f7f8d9771b6974ce29c2490a867ae54aac5e2987) 包含 PR #17–21 的變更。4d94c3c 修正瀏覽器使用已隱藏的搜尋按鈕。#19 增加待辦預覽、取消與確認復原。#20 修正快速重排可能漏掉取消或授權的兩項失敗。#21 增加四類回歸及環境預檢。
- [電腦 CI](https://github.com/pcedison/noteonce-app/actions/runs/50617737680) 與 [回歸工作](https://github.com/pcedison/noteonce-app/actions/runs/50617737722) 通過。32 項虛構操作、25 項模擬檢查、5 種寬度。固定題 10,000 筆命中 244 筆，50,000 筆命中 1,220 筆，兩組漏答及誤答皆零。未測任意問題準確率。這些測試互有重疊，不與 Q01–40 加總。
- 先前原生工作發現小工具使用 iOS 17 API 及 Nano 要求 API 26，#22 處理隔離建置相容性。#23 將實驗識別、通知、連接埠及新資料庫與舊候選分開。原生建置、硬體模型、安裝與升級仍需驗證。不得將測試結果解讀為可上架。

## 裝置 AI 與原生驗證進展

- [#24 離線恢復](https://github.com/pcedison/noteonce-app/actions/runs/50618291959) 的隔離瀏覽器強制關閉重開及自動無障礙檢查已通過。不能替代原生升級或讀屏操作。
- [#23 建置](https://github.com/pcedison/noteonce-app/actions/runs/50618081851) 的 iOS 模擬器編譯成功。Android assembleDebug 成功，但隨後檢查錯誤目錄，整項失敗。[#26](https://github.com/pcedison/noteonce-app/pull/26) 改讀 APK 內的 DEX 並加上兩次啟動檢查。Android 實驗版最低 API 26，首發支援範圍待定。
- [#25](https://github.com/pcedison/noteonce-app/pull/25) 新增無內容的模型狀態檢查。[#27](https://github.com/pcedison/noteonce-app/pull/27) 修正日期範圍與模型省略品項，修前 3 項失敗，修後 19 個本機查詢測試通過。[#28](https://github.com/pcedison/noteonce-app/pull/28) 加入裝置端選擇開關，預設關閉。尚需驗證原生模型、撤銷、實機及更新。以後續記錄為準。

## v1.1.0-dev.1 固定點與模型阻塞

- [開發標籤](https://github.com/pcedison/noteonce-app/tree/v1.1.0-dev.1) 指向 db80a21748196bd6a20e012151cd3633b50cd90c。[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50620456195) 及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50620456261) 通過，原生工作由獨立功能分支驗證。
- [#30 原生工作](https://github.com/pcedison/noteonce-app/actions/runs/50620411172) 兩端編譯成功，Android 僅驗 APK。iOS 模擬器兩次啟動可讀取裝置模型狀態，購買、預約、一般記事共 6 次均回到本機規則，採用 0/6，驗證失敗。另有未簽署環境的通知 Keychain 權限錯誤，和模型失敗的因果關係未確定。不得將狀態可用視為 AI 完成。
- [#31](https://github.com/pcedison/noteonce-app/pull/31) 在隔離分支試驗結構化產生與失敗分類，未修改固定版本。
