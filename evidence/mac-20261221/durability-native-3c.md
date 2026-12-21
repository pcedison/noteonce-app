# PR #40 資料持久化修補：電腦原生驗證

原 `927e5e0` default 空庫新增／勾選後遺失的 FAIL 保留。修補以 strict 完整 checkpoint 取代同步 LS 回讀後刪除 Add 回條；成功回覆在 strict transaction completion 後才前進，匯入 undo 目標與其他頁面的 CAS 保留。

原生建置／測試來源為 `3c59758d9fb5c973c5cfcf196079403566a5ad5d`，Android 第一輪操作來源 `1d15b73` 與最終3c普通APK逐位元相同。最新 QA head `d37faae4405e556d05ed130029f9989dbc49b453` 只改 root 測試helper；完整 App subtree 均為 `abf5de2d6c2d2997335bb34372865f2371e27e41`，不是重新編譯的宣告。[等值紀錄](durability-source-equivalence-d37.json)／[安全原生摘要](durability-native-3c.json)。

## Android

API35 arm64、內嵌 Hermes Debug lab APK，兩次 fresh App on cloned OS，沒有 source hook／Metro／reverse；不是 fresh OS 或 Release。UI Add→done ACK 後開始 force-stop 分別189.9／140.5ms，冷開皆1筆done=true、完整raw及新進程讀回的committed checkpoint相符，未加guest sync、停VM或等待flush。

A 的真 current-state LevelDB 磁碟值亦相符；B 的 LS current key 在兩份快照都 absent，**由strict checkpoint恢復後的native cold保留**，不能寫成兩輪LS均落盤。讀取只在獨立副本上進行，原tar hash未變，不採用歷史／已刪除紀錄。

八項實際 UI／cold 回歸涵蓋編輯／移日、排序、daily、skip、後續實例、新增、真SAF備份／picker取消／確認與persistent undo。同ID code2→3（最終3c、testOnly、同debug signer）保留4筆、兩日期、1/3/2順序、1rule／1skip及原undo目標；再單次勾選ACK後13.2ms開始force-stop，cold新raw與checkpoint相符。原始AVD／備份不動，全部測量後才做guest標準收尾。

## iOS

Xcode27.2／iOS27.2、unsigned arm64 Simulator Release，local bundle，使用**同一build3包**驗全新安裝及old1覆蓋升級。不是另行建置r110普通ID，也不是iphoneos或實機包；tracked App source乾淨，generated lab ID／group／版本與build-generated provider差異有獨立稽核。

全新upgradeID在CC582初始0筆，既有ordinary927未啟動且App／資料原字串保留。Add後勾選→terminate／cold仍1筆done=true；觸控CLI返回到發出terminate437.79ms，觸控起點到指令1589.13ms，Add到done中間另有19.8秒觀測間隔，不冒稱tight Add+done時序或讀到JS提交旗標。再真UI編輯Abcd＋daily儲存，478.7ms後發出terminate，cold1筆done／1rule；唯讀SQLite副本fullraw SHA `7a566ab3911818cb123f9fa294c4470327f395283c0a47c45e879aecf3baa7d5` 與native核對碼相符。

5E old `a1853f9` 的1.0.5/build1，不卸載直接安裝相同ID新build3。OS實際換了AppData physical UUID，過強的「UUID必不變」post-check失敗原樣保留；唯讀副本證實舊r105原字串仍完整保留，不能據此當作資料遺失。新r110起始空庫符合隔離設計；真picker preview取消與preview中斷後cold皆維持0。確認後cold4筆／1rule，跨cold undo回0、再持久restore回4；兩日期順序及skip的原id／position保留。最後舊r105與新r110 fullraw皆精確等於舊原生export的 `712560e842475926a724fd2d71ab6e80e9faf9cbf11bc19a9e7ed833542a1822`，uid/store/routines及共用設定逐欄全等。

沒有直接解碼iOS IndexedDB structured clone，也沒觀察到iOS commit中點中斷／真I/O寫入故障；不將preview中斷當commit原子性通過。AppGroup／Widget實際能力、正式識別／簽署、原始模型品質與手機驗收另列，未由這份資料讀寫證據代替。邊界是程序重啟，沒有任意硬體斷電保證。

## 整合前驗證紀錄

[PR40](https://github.com/pcedison/noteonce-app/pull/40) d37 的[CI](https://github.com/pcedison/noteonce-app/actions/runs/50716694359)及[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50716694369)皆成功；本機41項work／22項App QA、14受控持久化組、單Chromium11項及相關UI suites分層保留。helper改等真正strict事件（5秒測試上限），並明確暫停第2個full-checkpoint transaction，沒有降低提交斷言或加入產品sleep。修補可進工程整合；本文件提交時尚未整合，雙機／正式發布未通過。舊26／13／1、38／18／4與原raw topic8/12不改判。

後續：[PR40已整合7f84a47](https://github.com/pcedison/noteonce-app/commit/7f84a47cb7c1813a5fea239dca42ba85a17b1ea1)，[整合tree等值](durability-integration-equivalence-7f84.json)；以上原生artifact標籤與整合前狀態保留，不改寫其來源。
