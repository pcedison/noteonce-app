# 3c 原生注音與 Android 系統入口增量

產物精確來源為 `3c59758d9fb5c973c5cfcf196079403566a5ad5d`；其完整 App tree 與整合 `7f84a47cb7c1813a5fea239dca42ba85a17b1ea1` 相同，產物仍記 3c。只用專用模擬器與虛構資料，沒有 Metro、source hook、直接改草稿 Map 或資料庫。以下不加到歷史 26／13／1、38／18／4，不代替實體雙機。

## iOS 實際繁體注音軟鍵盤

同一 unsigned arm64 Simulator Release 1.1.0/build3，實按已安裝原生注音的 ㄋ、ㄧ、ˇ，候選顯示「你」。第一次軟鍵盤 Return 只完成組字，輸入欄保留「你」、沒有新增；第二次 Return 才清空欄位並恰新增一筆。不是 clipboard 或 JS composition 替身。HID type/key40 未可靠操作，保留為未驗，不計為硬體鍵盤通過。

terminate/cold 後仍為2筆／1rule，資料碼 `60806662ef4224c5`。正常 Shutdown 後只在 AppData 的 APFS 副本以 SQLite mode=ro/query_only 核對：完整 raw SHA256 `60806662ef4224c5a02feb9945a5e0b9d8e6c13d6ad8218e0da36b67bcea895a`；只新增 id2「你」、done=false，原記事與 daily rule 逐欄不變，原 ordinary927 的資料 byte-exact 保留。AI與提醒關閉；Release未提供 native pending 數字，不聲稱實讀0。[去敏回條](ios-bopomofo-3c.json) · [Issue #1](https://github.com/pcedison/noteonce-app/issues/1)

這只涵蓋此次實際軟鍵盤組字，不替代實體裝置、硬體鍵盤、其他組字或全 Q02 gate。此當輪iOS Widget未完成真SpringBoard加入／點擊；[後續同產物獨立增量](ios-widget-3c.md)已真加入、真tap未啟Main，原IME結果不改。AppGroup runtime仍未驗，沒有以openURL補判。

簽署用語補充：此處Simulator的unsigned指未使用開發者身分；ARM64 binary實際有linker ad-hoc、無signed AppGroup entitlements。原資料／IME結果不改判，詳[簽署精確界線](ios-simulator-signature-scope.md)。

## Android 真 Launcher：Widget 暖開通過，靜態捷徑 P1 未通過

API35 Pixel Launcher、離線 arm64 Debug APK SHA256 `958a2898dadcc8e532caa96bc2e88193f74c8b485a57aa30d64bd4a9ea3bf025`。實際 Launcher Widgets → Add 成功；Home widget 點擊由昨天回今天，PID、WebView target/loader/timeOrigin皆不變，兩日期草稿與 selection 保留，只有泛化「今天的記事」標籤。

從真正 app drawer 圖示長按的靜態捷徑 popup 點「今天的記事」，前後同 PID且 stopped=false，但 native Host碼 `Q1XCTO→YYMOHK`，WebView target/loader/timeOrigin重建，今天及昨天未儲存草稿全部消失。六份前後回條的完整已存 raw 始終為 `947c8624b626514eca2fdcb741a04f03769972515f3f592f136f094f17f0a8d6`，4筆／1rule／1skip未變，問題是記憶體草稿遺失。[去敏結果與原始回條hash](android-entrypoints-3c.json) · [Issue #13](https://github.com/pcedison/noteonce-app/issues/13)

當次 Activity log：widget `VIEW flags0x10000000/result2(reused)`；static shortcut `VIEW flags0x1000c000/result0(new Activity)`，即使 MainActivity 是 singleTask 仍重建。Android 官方說明靜態捷徑第一個 intent 固定帶 NEW_TASK及CLEAR_TASK，會清除既有 task，建議用空 taskAffinity 的無畫面中繼活動。[官方入口與生命週期說明](https://developer.android.com/develop/ui/compose/system/shortcuts/managing-shortcuts#start-one-activity-from-another)

獨立修補 [draft PR #42](https://github.com/pcedison/noteonce-app/pull/42)／`80922df055407cc6ad4f7185b61319ff9687feed` 已新增固定 today 路由的中繼 Activity，不讀取或轉送入站 data/extras；host 回歸先紅後綠3項、API35 Java編譯與本機ci/verify通過。host task double不能證明 Framework／Launcher 已修好；這是原3c紀錄當時未測狀態；後續809已有[獨立真Launcher暖／程序冷開證據](android-shortcut-80922.md)，原3c FAIL不改判。

遇P1即停判：widget／shortcut程序冷開、screen-off／wake／解鎖與controlled midnight未測，不以adb URL、舊Metro或force-stop後失效widget補判。所有測量完畢才還原原stopped=true並保存AppData／LS／IDB；標準guest shutdown命令因裝置離線回255，ADB確為offline，emulator於03:14:07 UTC正常exit0。時鐘／權限未改，自有ADB與forward已收。未聲稱鎖屏Widget、Siri、通知路由或正式手機通過。
