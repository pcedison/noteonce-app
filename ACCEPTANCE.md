# v1.0.5 驗收追蹤

> 2026-12-22 [iOS 匯入後快速終止與啟動畫面複查](evidence/postimport71/README.md)　舊包 7e45412 重新勾選及改名合併每日重複兩次冷開一致。PR #71 修正載入前範例日期。#39、#67 原生驗收尚未完成，RC1 未凍結。

> 2026-12-22 [啟動畫面修正及量測程序](evidence/startup69/README.md)　PR #69 已整合至 35aed98c072d627608a4d0ce7ca9be34bd210049。#67 原生效果、冷暖開及首次操作仍待驗。#39 尚未補齊，RC1 未凍結。舊包不計入新提交。

> 2026-12-22 [原生追驗](evidence/native67/README.md)　Android 搜尋冷開及重查通過。iOS 匯入與勾選變更保留，啟動白畫面另追蹤 #67。#39 未關閉，RC1 尚未凍結。

> 2026-12-22 [既有包補驗](evidence/rc1-7e45412/README.md)　7e45412 桌面補驗拒寫、雙頁衝突、匯入中斷、20,001 筆往返及回歸。Android 074501e 十次快速停止冷開相符。iOS 7e45412 回復後勾選冷開相符。分版記錄，#39 與 RC1 仍待驗。

> 2026-12-22 [原生補驗](evidence/rt62/README.md)　iOS Simulator 7e45412 完成 #39 空庫快速終止冷開 20／20、同版覆蓋與本機備份往返。Android 備份往返使用同樹的 074501e，仍需同 SHA 重驗。#39 保留，RC1 尚未凍結。

> 2026-12-22 更新　[PR #62](https://github.com/pcedison/noteonce-app/pull/62) 已合併至 7e4541234dd3f568185f4cbc4f7cc60915517125。Android 本機測試包已驗證安裝、離線冷開、快速終止與提醒停用修復。見 [分版本證據](evidence/android-22c3b0a/README.md) 及 [分層表](RC1.csv)。#39 尚缺 iOS 與同提交雙端核對。RC1 未凍結。以下舊紀錄保留供追溯。

> 2026-12-22 已整合 #55～59 至 [26c747ebaec04ef9031ea6bd2e25bd416797aea9](https://github.com/pcedison/noteonce-app/commit/26c747ebaec04ef9031ea6bd2e25bd416797aea9)。見 [最新桌面證據](evidence/calendar-d097bd8/README.md) 與 [分層表](RC1.csv)。37 列部分通過、78 列受阻、155 列未測。#39、原生建置容量、同版雙端安裝與升級驗證仍阻擋 RC1。下一步先複核建置資源，再按 Android、iOS 順序驗證。舊版紀錄不併計。

> 2026-12-22 以 [RC1 決議](RC1.md) 及 [分層紀錄](RC1.csv) 為準。未達標進階模型與系統入口、外部授權及 G45、同步與交易已准延後。安全回歸保留。#39 仍阻擋。尚未凍結。

[回工程進度](STATUS.md) · [固定候選](https://github.com/pcedison/noteonce-app/commit/a1853f9712fe54a22139ca1e130cb3f066219260)

2026-12-19 驗收紀錄，2026-12-20 核對統計，未重新執行。電腦端 26 組通過、13 組受阻（9 組 P0）、1 組未測。通過含固定虛構資料與模擬測試，不代表原生或實機通過。Q30 僅為本機權限模擬。受阻表示缺少完整證據。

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

## 原927 P0失敗與已整合修補（獨立增量）

[#39](https://github.com/pcedison/noteonce-app/issues/39) · 候選 `927e5e06761ab047cfdad87e2a78529a41a2f5df` · Q03／Q09／Q15／Q21／Q22。完整嵌入 Hermes Android Debug APK、專用 API35 arm64 AVD，無 source hook／Metro；從未匯入的 default new r110 origin、`previousAvailable=false`、無 restore COMMIT／PENDING。真 UI 新增一筆並勾選一次，ready 等狀態與各同步讀值一致後約 547.6ms force-stop，再冷啟為 0 筆，新增與勾選未保留；未做 VM 停機／guest sync。

post-import restorepoint 的 183ms 快速終止及 HOME30s 保留僅為對照，不證明 default 通過。此 P0 已進入下節的獨立修補與原生重測，尚未完成整合驗證，不用同步回讀或等待30秒取代持久性；修後須同一新 SHA 重驗 default／post-import／undo、資料變更與雙平台離線／升級。**新增 fail 阻擋集中雙機驗收，以下舊候選 26／13／1、40列與38／18／4仍原樣保留，不回寫成原生通過。**

**工程整合更新：**PR40已合併至 `integration/next`／`7f84a47cb7c1813a5fea239dca42ba85a17b1ea1`，整棵tree與審查head d37相同，App tree與native3c相同。[等值紀錄](evidence/mac-20261221/durability-integration-equivalence-7f84.json)。整合後[CI 50718104746](https://github.com/pcedison/noteonce-app/actions/runs/50718104746)／[回歸 50718104771](https://github.com/pcedison/noteonce-app/actions/runs/50718104771)均completed success、head皆7f84a47；native job為skipped。下方整合前快照保留，CI綠燈不補判原生或手機通過。這不等於正式手機或全專案驗收通過。

## PR #40／#41 修補增量，保留舊統計

| 工作 | 已觀察結果 | 尚未通過範圍 |
| --- | --- | --- |
| #40，產品1d15b73／QA後續3c59758 | strict全庫checkpoint、journal head／CAS、故障與重試14受控組、Chromium11項；Android兩次獨立fresh App（cloned OS）default Add→done ACK後189.9／140.5ms force-stop，cold fullraw exact、1done，沒有guest sync／VM停機 | 最新3c同SHA兩平台離線／升級、遠端更新CI及實機。初版兩組CI browser紅燈保留；QA改等strict ACK，本機audit19／more4／三尺寸各21過，不能代替原生 |
| #41獨立draft原型 | 33項初版合成UI；獨立24題初版route20/24/topic21/24與額外6題1/6失敗保留。保守predicate family與逗號／前綴修補後23/24、6/6，仍一題日期語法保守拒答 | 有限語法非一般語意證明，尚未原生／雙機驗。A原模型未量測，B確認／C規則／D觸發與拒答／E證據分開，原8/12與兩cold六題gate不變 |
| iOS舊候選升級前置 | a185 old1真UI兩日期4筆／1daily／1skip，原生folder備份1090bytes逐位元核對，cold資料碼712560e842475926，唯讀SQLite與備份全等，完整容器保留 | 尚未覆蓋新修補；AppGroup查詢exit117，未證widget/group保留 |

PR40最新 d37 的CI／回歸全綠；native artifact仍如實標3c來源，與d37完整App tree相同。iOS同一build3包已另完成fresh App勾選、edit＋daily儲存／cold；5E old1→build3、native picker取消／preview中斷／確認、跨cold undo回0及restore4，最後old/new origin fullraw相同712560…a1822。physical container UUID移動不代表資料遺失，該過強assert失敗仍留存。iOS commit中點／真I/O故障、AppGroup／Widget及真機不補判；詳[原生證據](evidence/mac-20261221/durability-native-3c.md)與[App tree等值](evidence/mac-20261221/durability-source-equivalence-d37.json)。以上為2026-12-21 PR40合併前快照；目前PR40已整合至7f84a47，原Issue39失敗不改寫成歷史通過。

[PR40](https://github.com/pcedison/noteonce-app/pull/40)資料修補已整合至7f84a47；[PR41](https://github.com/pcedison/noteonce-app/pull/41)仍為未整合獨立draft。先前head `c00020f599c25bdf36c07c8dba2dec46746d853b` 的[CI 50716865562](https://github.com/pcedison/noteonce-app/actions/runs/50716865562)／[回歸 50716865542](https://github.com/pcedison/noteonce-app/actions/runs/50716865542)均completed success，native job為skipped；原生／OS／雙機未驗，A原模型8/12仍未通過。兩者增量不能相加到26／13／1或38／18／4。#39維持阻擋集中雙機驗收。正確G原始ZIP仍未取得；未新建另一套60情境取代它。

PR41新增本機獨立26題條件挑戰先封存labels後執行，rules／synthetic-raw routes各13/26；13筆退款等附條件被吞入topic為當輪新P1，原始失敗不改寫；最新4abaa修後只列同題固定回歸，詳下方新紀錄。c000 CI成功不是安全門檻完成，A原模型未量測，8/12仍未通過。

## 驗收案例

| 案例 | 等級 | 項目 | 既有結果 |
|---|---|---|---|
| Q01 | P1 | 乾淨首次 | 通過 |
| [Q02 · #1](https://github.com/pcedison/noteonce-app/issues/1) | P0 | 中文輸入 | 受阻 |
| Q03 | P0 | 落地與重試 | 通過 |
| Q04 | P0 | 跨日草稿 | 通過 |
| Q05 | P1 | 週與日 | 通過 |
| Q06 | P1 | 月與年 | 通過 |
| Q07 | P1 | 附近日期 | 通過 |
| Q08 | P1 | 設定與回顧 | 通過 |
| Q09 | P1 | 勾選與印章 | 通過 |
| Q10 | P0 | 文字與日期 | 通過 |
| Q11 | P0 | 跨日整理 | 通過 |
| Q12 | P0 | 批次動作 | 通過 |
| Q13 | P0 | 刪除與復原 | 通過 |
| Q14 | P0 | 重新載入失敗 | 通過 |
| Q15 | P0 | 重複實例 | 通過 |
| [Q16 · #2](https://github.com/pcedison/noteonce-app/issues/2) | P0 | 單筆通知 | 受阻 |
| [Q17 · #3](https://github.com/pcedison/noteonce-app/issues/3) | P0 | 晚間與鎖屏 | 受阻 |
| Q18 | P0 | 備份往返 | 通過 |
| Q19 | P0 | 合併與衝突 | 通過 |
| Q20 | P0 | 失敗原子性 | 通過 |
| [Q21 · #4](https://github.com/pcedison/noteonce-app/issues/4) | P0 | 跨版遷移 | 受阻 |
| [Q22 · #5](https://github.com/pcedison/noteonce-app/issues/5) | P0 | 離線與更新 | 受阻 |
| Q23 | P1 | 本機關鍵字 | 通過 |
| Q24 | P0 | 購買證據 | 通過 |
| Q25 | P0 | 取件時間線 | 通過 |
| Q26 | P0 | 預約 | 通過 |
| Q27 | P0 | 金額 | 通過 |
| Q28 | P0 | 缺證與否定 | 通過 |
| [Q29 · #6](https://github.com/pcedison/noteonce-app/issues/6) | P1 | 語意與降級 | 受阻 |
| Q30 | P0 | 權限邊界 | 通過 |
| [Q31 · #7](https://github.com/pcedison/noteonce-app/issues/7) | P0 | 撤銷與隔離 | 受阻 |
| [Q32 · #8](https://github.com/pcedison/noteonce-app/issues/8) | P0 | 交易 | 受阻 |
| Q33 | P0 | 文字安全與失敗 | 通過 |
| [Q34 · #9](https://github.com/pcedison/noteonce-app/issues/9) | P1 | 60 情境巡覽 | 受阻 |
| [Q35 · #10](https://github.com/pcedison/noteonce-app/issues/10) | P1 | 外觀與可達性 | 受阻 |
| [Q36 · #11](https://github.com/pcedison/noteonce-app/issues/11) | P0 | iOS 候選 | 受阻 |
| [Q37 · #12](https://github.com/pcedison/noteonce-app/issues/12) | P0 | Android 候選 | 受阻 |
| [Q38 · #13](https://github.com/pcedison/noteonce-app/issues/13) | P1 | 系統入口 | 受阻 |
| Q39 | P1 | 大量跨期 | 通過 |
| [Q40 · #14](https://github.com/pcedison/noteonce-app/issues/14) | P1 | 回訪與價值 | 未測 |

## 畫面對照

- 已有對應操作（38） G03、G04、G05、G06、G07、G08、G09、G10、G11、G13、G14、G15、G16、G17、G18、G19、G20、G21、G22、G23、G24、G26、G27、G28、G29、G30、G31、G33、G37、G38、G47、G50、G53、G54、G55、G56、G57、G58
- 部分完成（18） G12、G25、G34、G35、G36、G39、G40、G42、G43、G44、G45、G46、G48、G49、G51、G52、G59、G60
- 無完整流程（4） G01、G02、G32、G41

## 後續更新

每次重測附上案例編號、產品提交、環境、測試結果、證據連結與待辦。變更範圍時保留歷史結果，另記不適用原因。未授權的外部連線與交易維持關閉。


## 新編譯與原型回歸：不回填歷史表

exact integration7f已完成真正iphoneos arm64／Release未簽署App編譯、JSI實體slice與App／Widget／8framework／2dylib產物檢查；minos≤16.4、FoundationModels弱載入、逐DWARF對應、unsigned及完整檔案hash通過。前兩次工具失敗與首次postcheck暫停另保留；runtime=false，正式識別／簽署／AppGroup後台及雙機仍未驗。[去敏產物](evidence/mac-20261221/ios-generic-device-7f84.md)

PR41 head4abaa759的72 work／45合成UI／ci/verify與[CI](https://github.com/pcedison/noteonce-app/actions/runs/50722274752)／[regression](https://github.com/pcedison/noteonce-app/actions/runs/50722274767)成功；原26題13/26、後續6題1/6／24題13/24失敗均保留，修後同題26/26＋30/30只能稱回歸。B4次、C直接7次／拒答11次、E11次分列，A未量測、原8/12未達標不變；原型原生／OS未驗、保持draft未整合，不當正式功能完成。文法族有有限保證及可能FP／FN，詳[固定來源設計證據](https://github.com/pcedison/noteonce-app/blob/4abaa75955c382fbaa17594d6af862da07dbd54c/docs/conditional-topic-confirmation-design.md)。CI hostdeviceNotEligible未滿Apple官方Simulator前提，仍不改原App六次生成失敗或推斷1026含義，見[界線](evidence/mac-20261221/apple-simulator-host-prerequisite.md)。

## 原生入口／實際注音追加：不回填歷史表

精確3c原生包與integration7f完整App tree等值。iOS真正繁體注音軟鍵盤ㄋㄧˇ已觀察第一次Return只完成組字，第二次才新增恰一筆，cold及唯讀副本核對相符；只限軟鍵盤／此次組字，硬體鍵盤／實體雙機Q02仍未驗。iOS真Widget加入／點擊受阻、AppGroup未驗。

以下為原3c當輪快照；後續809修後真暖／程序冷開見[獨立增量](evidence/mac-20261221/android-shortcut-80922.md)，原3c FAIL不改判。Android API35真Launcher已完成Widget Add與暖tap，兩日期草稿保留；static shortcut暖tap同PID但document重建，未儲存草稿全部消失，已存fullraw不變，**R4新P1未通過**。[draft PR42](https://github.com/pcedison/noteonce-app/pull/42)／80922df的host3項、API35 Java編譯及本機ci/verify通過不代替新APK與真Launcher暖／冷回歸。程序冷開、screen-off/wake與controlled midnight未測，不以URL替身補判。[增量與去敏回條](evidence/mac-20261221/ime-and-entrypoints-3c.md)。原26／13／1、G38／18／4及Q歷史列不變。

## v1.1.0-dev.1 · db80a21 增量證據

[產品 db80a21](https://github.com/pcedison/noteonce-app/commit/db80a21748196bd6a20e012151cd3633b50cd90c) · [Node、容器與匯出](https://github.com/pcedison/noteonce-app/actions/runs/50619488873) · [虛構資料回歸](https://github.com/pcedison/noteonce-app/actions/runs/50619488833)

| 領域與案例 | 本次證據 | 缺口 |
|---|---|---|
| R1 · Q02、03、09、15、18–22 | 重試、延遲與連點、備份、衝突及中斷回歸通過，瀏覽器儲存與還原後強制結束再開 | 注音實際鍵盤、原生檔案、跨版安裝與離線更新 |
| R2 · Q34、35 | 5 種尺寸含 320×640，26 次自動可達性檢查與鍵盤焦點 | 60 情境未逐張重驗、讀屏及大字 |
| R3 · Q23–30、39 | 19 個查詢測試、虛構模型、原文與私人排除，固定題萬筆 244 筆、五萬筆 1220 筆，漏答與誤答均零 | 真機模型、模糊題與跨裝置差異 |
| R4 · Q16、17、31、32、38 | 通知排程、快速取消、裝置 AI 開關及撤銷重開，G41 已有本機入口 | 實際通知、捷徑、小工具、雲端撤銷及交易未驗。未開通外部服務 |
| R5 · Q36、37、40 | 雙平台 Hermes 匯出成功。先前 [aa5892c](https://github.com/pcedison/noteonce-app/actions/runs/50618900992) 兩端編譯、iOS 模擬器兩次啟動成功，Android ADB 逾時，[環境檢查](https://github.com/pcedison/noteonce-app/actions/runs/50620317558) 無 KVM 權限 | Android 模擬器、正式識別、簽署、雙機升級、真人回訪 |

原始 26／13／1 屬舊候選，以上測試範圍重疊，不加總、不以此改判整組。

## Mac 接手 · 2026-12-21 增量

[追蹤 #32](https://github.com/pcedison/noteonce-app/issues/32) · [環境與證據範圍](evidence/mac-20261221/README.md)。固定起點db80a21，最新隔離整合為 [`58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87`](https://github.com/pcedison/noteonce-app/commit/58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87)（#35、#37、#34、#40、#42）；以下各Q列保留當輪證據快照，不改判歷史26／13／1，不代表雙機驗收通過。[#34](https://github.com/pcedison/noteonce-app/pull/34) 最終 head 023ee1a 的 [CI](https://github.com/pcedison/noteonce-app/actions/runs/50702899769)及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50702899806)成功後已合併。

| 案例 | 本輪可核對結果 | 仍未完成 |
|---|---|---|
| Q03、Q09、Q14–15、Q18–22 | 14 組桌面腳本全執行；原 13 組通過，Mac `/proc` 故障修復後實際隔離 Chromium 強制結束／重開及 12 項復原檢查通過。#35 最新 CI／回歸成功 | [#39 新增原生 P0](https://github.com/pcedison/noteonce-app/issues/39)：default 成功新增／勾選後快速終止丟失，修復與同 SHA 重驗未完成；另有原生選檔、同識別升級與離線獨立包缺口 |
| Q23–30、Q39 | iOS 原生兩輪共 12 次生成成功、意圖 12/12、主題 8/12；原生 WebView 的虛構金額、私人排除、原文回查、AI 預設關閉／允許／撤銷與冷開保留通過。Android 兩次冷開與模組存在通過，Nano notReady 時規則保留，撤銷冷開保留 | #30/#31 舊 CI NSError 根因、原生主題誤判、實機模型；Android 模型推論未驗 |
| Q16、Q17、Q31、Q38 | #34 本機 API graph 與伺服器註冊分離。Android OS 拒絕／允許／取消、實際背景送達與點擊回日期已有分層證據；iOS OS 拒絕／設定允許、切 Settings 背景實際送達及取消跨期不送達 | 完整 UI 提醒端到端、精準時間、鎖屏實機、冷啟點擊及小工具 |
| Q02、Q34、Q35 | 5 尺寸流程、app 141 檢查、26 次自動可達性檢查通過 | 原 ZIP 來源識別已提供，但正確實檔仍不可讀，G01–G60 逐項定義尚未核對；P01–P60 未採用且撤回替代用途；真實注音、OS 大字、VoiceOver／TalkBack 未驗 |
| Q36、Q37、Q40 | 同一 927 完整來源兩平台嵌入 bundle 編譯／產物核對成功；iOS unsigned Simulator Release 無 hook／自有 Metro 兩次冷開保留 3 筆／0 規則及相同資料碼。Android arm64 Debug APK minSdk26、target36、compile37，DEX 含 NoteQuery；完整舊來源 a1853f9 的另一測試識別 Android 升級包亦已編譯 | 同 927 Android 離線 runtime、雙平台完整升級尚在進行；正式識別及 App Group 核對、簽署與真人回訪 |

Android 通知驗證採 db80a21 原生 APK 加 0d5a751 JS，診斷 bridge 投遞／點擊與 UI 權限／排程分列，不當作完整同 SHA 候選。#34 的 JS 匯入圖證據不代表原生套件不含遠端元件或全面零網路。所有測試只用專用空模擬器及虛構資料；私人內容未進 OS 通知 payload。雙機驗收繼續暫緩，待所有可電腦完成項目及候選一致性核對完成。

[#36 最新 d3a0d90 CI](https://github.com/pcedison/noteonce-app/actions/runs/50715998548/job/156497191760)：App兩cold available、SDK/runtime26.5相符，仍六次完整1026鏈生成失敗、0plan無語意score；host plain／typed均deviceNotEligible，guard skip、0次生成，無host NSError鏈或語意分數，不能稱0/4失敗。hostOS26.7.3／macosx SDK26.5、locale支持皆true，只能觀察availability差異，不證1026因果。非阻擋host step不抵原App smoke failure；PR36 draft未整合，A raw topic8/12未通過與原六題raw／本機答案gate不變，詳[單次host安全比較](evidence/mac-20261221/apple-ci-50715998548.md)。

[#36 前次 b14b36b CI](https://github.com/pcedison/noteonce-app/actions/runs/50713071507/job/156487782019)已觀察host26.7.3及可用iOS26.2／26.4.1／26.5，選與SDK相符26.5；兩cold均available／繁中支援true，仍各三次生成失敗，六筆未截斷鏈皆為 `GenerationError -1 → 同domain -1 → ModelManagerError 1026`。0plan沒有語意分數，原Mac raw topic8/12獨立未達標；baseline／browser／UbuntuAPK／Expo及regression成功不抵native smoke失敗。SDK／runtime相符仍重現，不證實1026含義或宿主因果；該輪CI host單次plain／typed比較尚未執行，PR36維持draft未整合，詳[新安全摘要](evidence/mac-20261221/apple-ci-50713071507.md)。

[#36 前次 a869d61 CI](https://github.com/pcedison/noteonce-app/actions/runs/50709356012/job/156476178105)的編譯／安全診斷測試通過，兩次 cold×三題均原生生成失敗、無可用plan，smoke維持失敗。兩筆availability為available／繁中支援true，app runtime26.4.1／SDK26.5.0；六筆未截斷鏈皆為 `FoundationModels.LanguageModelSession.GenerationError -1 → 同domain -1 → ModelManagerServices.ModelManagerError 1026`。沒有語意輸出可評分，不能當作六次主題答錯；先前Mac raw topic8/12仍獨立未達標。可用runtime完整清單unknown，1026含義及版本原因未定；PR36維持draft未整合，詳見[安全摘要](evidence/mac-20261221/apple-ci-50709356012.md)。

前次 [#36 macos-26 工作](https://github.com/pcedison/noteonce-app/actions/runs/50699456818/job/156444724328)的編譯與安全診斷測試通過，但兩次冷開均 `ready-notReady`，題目未執行，沒有取得新 NSError 鏈；與最新 available＋生成錯誤分開記錄，舊錯誤因果仍未證實。原嚴格門檻仍為兩次啟動、每次三題原始 intent/topic 全符並核對本機答案／原文；規則答案不能抵銷模型 mismatch，notReady 或未執行不算推論通過，8/12 不改判通過。

[#38 最新授權](https://github.com/pcedison/noteonce-app/issues/38#issuecomment-7898578149)已允許有條件式主題確認在獨立 feature 分支／PR 開發驗證：可靠完整時直接查詢，僅歧義／限定詞可能遺失／不完整／不可靠時輕量可取消確認，不僅信任模型自報信心。A 原始解析、B 確認後查詢、C 規則降級、D 確認觸發／誤觸發／漏觸發、E 最終答案與證據分列；原型已推送獨立draft PR41／c00020f，CI／回歸成功但native job為skipped，原生／OS／雙機未驗；未整合／未發布，不算本表通過，也不停止原生修繕。

[原 G 來源取得 #9](https://github.com/pcedison/noteonce-app/issues/9#issuecomment-7898625993)：指定 ZIP 預期 2,024,393 bytes、SHA256 `628bbd90452f78f70b6689e8eba674f7ceaf63efc489ebae257e2766308285f7`；本輪窄範圍 metadata 複查仍無可讀正確檔，尚未解壓或完整閱讀六份原規格。恢復及逐 G 差異矩陣保持受阻／未產出；不能以 P01–P60、demo 或替身補成已還原。後續依原 ID／名稱／入口／限制／預期／Q 追溯比對取得來源時最新 integration/next（目前58fc9e2）與最新決策，D／M／H 證據分列，七類狀態見 [STATUS](STATUS.md)。去敏檢查後的衍生文件才另提獨立 PR，歷史 38／18／4 與 26／13／1 不變。

同一 `927e5e06761ab047cfdad87e2a78529a41a2f5df` 的雙平台離線包與獨立升級測試正在進行，尚無完成宣告；其[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50703402185)及[整合回歸](https://github.com/pcedison/noteonce-app/actions/runs/50703402207)均成功。


## v1.1.0-dev.1 · db80a21 增量證據

Q29、Q36、Q37 追加原生證據。**下一步移到 Mac 做原生診斷，暫緩手機驗收。** [v1.1.0-dev.1](https://github.com/pcedison/noteonce-app/tree/v1.1.0-dev.1) 為固定開發版。[整合 CI](https://github.com/pcedison/noteonce-app/actions/runs/50620456195) 和[整合回歸](https://github.com/pcedison/noteonce-app/actions/runs/50620456261) 通過。

[#30](https://github.com/pcedison/noteonce-app/actions/runs/50620411172) 原生結果 0/6。[#31](https://github.com/pcedison/noteonce-app/actions/runs/50622343358) 採結構化輸出，iOS 模擬器兩次冷啟動均成功，模型回報可用，但三題共六次在原生呼叫處發生 NSError，沒有可採用結果。此分支的瀏覽器、Expo、[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50622343382) 及 Android APK 編譯通過。Android 模擬器未通過。#30、#31 均保留在整合版之外。未簽署通知的 Keychain 錯誤另查。以下進度依時間保留。
