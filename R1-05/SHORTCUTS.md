# Android 靜態捷徑的主畫面保留

API35 Pixel Launcher 的真實「今天的記事」暖開會向 static shortcut 的第一個活動送出 `0x1000c000`。原本第一個活動就是 `MainActivity`；即使它是 `singleTask`，`CLEAR_TASK` 仍先銷毀既有活動。實測同一 PID 的 native Host／WebView document 重建，今天及昨天的記憶體草稿消失；已存記事完整 raw 未變。相同候選的 Home widget 使用不含 `CLEAR_TASK` 的 PendingIntent，暖開同 document 且兩份草稿保留。

[Android 官方說明](https://developer.android.com/develop/ui/compose/system/shortcuts/managing-shortcuts#start-one-activity-from-another) 指出 static shortcut 的第一個 intent 無法自訂 flags，並建議使用 empty task affinity 的無畫面中繼活動。因此不是在 XML 加旗標或只改 `launchMode`。

`native/shortcuts.xml` 改指向 `OpenTodayShortcutActivity`。原生 overlay 給它空 `taskAffinity`、`Theme.NoDisplay`、`noHistory`、`excludeFromRecents`，讓系統強制清除的是中繼活動的獨立 task。活動不讀取傳入 intent／data／extras，只建立 explicit `MainActivity` 的固定 `VIEW noteonce-r110://today`，帶 `NEW_TASK|CLEAR_TOP|SINGLE_TOP` 並立即 `finish()`。其 exported 僅供 Launcher 的 explicit 啟動；沒有新的隱式 intent filter、任意轉送、記事讀取或儲存操作。

`MainActivity`、Expo/RN `onNewIntent` 轉送與 App 的 URL handler 保持原狀；暖開由既有 handler 選今天，冷開由原 `getInitialURL` 路徑處理。widget、通知路由、草稿儲存方式及既有日期 gate 不變。

驗證命令（Node24、JDK17+）：

```sh
cd R1-05/NoteOnce-Expo-R105
python3 qa/shortcut.test.py
npm test
```

host regression 在全新暫存模板執行實際 `native/prepare.cjs android`，以 javac 編譯／執行真正的 Java 活動；小型 task/API double 套用官方 static shortcut flags，檢查暖開文件／兩份草稿、冷開固定今天、禁止讀取入站 intent／轉送 CLEAR_TASK、活動結束及 generated manifest。修補前暖開測試紅、修補後綠。這是 bounded host regression，**不能證明 Android Framework、Launcher 或完整 RN 執行結果**；後續仍須重新編包並以真 Launcher 暖／冷 tap 檢查 PID、Host碼、timeOrigin／loader、兩日期草稿與完整已存資料，保留原候選 FAIL，不用 adb openURL 代替。新原生候選尚未 build／安裝／通過。
