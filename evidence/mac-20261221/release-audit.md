# R5 識別、權限及簽署盤點

來源為整合 `927e5e06761ab047cfdad87e2a78529a41a2f5df`。此為唯讀工程盤點，沒有註冊識別、簽署、部署、發布或啟用付費服務。

- iOS／Android 使用 `invalid.noteonce.lab.r110`；widget 為其 `.widget`，App Group 為 `group.invalid.noteonce.lab.r110`。全部是隔離測試值，不能當成商店登記證據。
- 已凍結的 iOS app／widget entitlements 只有共用測試 App Group，沒有 `aps-environment`；prepare 移除 Live Activities 宣告。這只說明本機生成輸入，不代表已獲開發者後台授權。
- 本機 privacy manifest 有 UserDefaults、FileTimestamp、SystemBootTime 的理由代碼，CollectedDataTypes 為空、Tracking=false；尚未以正式簽署產物完成相依套件彙整、實際流量及商店隱私表單核對。
- Android `allowBackup=false`，來源明列移除外部儲存、相機、錄音、定位及 overlay。但舊基線 Debug 的最終 merged manifest 仍有 `SYSTEM_ALERT_WINDOW`（Debug manifest 帶入）、`INTERNET`、cleartext，以及相依套件帶入的 Firebase／FCM 元件和 C2DM RECEIVE。不能用來源設定推稱最終包沒有這些權限，也不能用 JS adapter 未載入遠端 token graph 推稱 SDK 完全未初始化或完全沒有網路行為。新候選 APK 完成後須另記最終 merged 清單。
- Android 實驗版最低 API 26、target 36、compile 37；PR #22／目前工程文件沒有決定正式支援下限。API35 模擬器結果不能當作 API26 執行相容性證據。
- 本輪不使用 Release 發行簽署。iOS 是 unsigned Simulator Release；Android 是原 Debug key 簽的隔離測試包。存在本機 signing identity 也不足以證明正式 App ID／App Group 或 distribution profile 可用。

必要的本人唯讀核對尚未完成：Apple Developer → Certificates, Identifiers & Profiles → Identifiers，核對正式 App ID、widget extension ID、App Groups 及關聯；App Store Connect／Google Play Console 核對既有 app、正式識別及簽署設定。只讀現有登記，不新增、不開通、不付費；若頁面需本人登入，應在其他電腦端工作完成後交由本人操作，不能要求密碼或金鑰。

`configuration.json` 保存來源與測試設定：保留舊 db80 Debug 清單，另加入真正 927 APK 的 packaged manifest 摘要與全部 29 項 uses-permission／42 項 components。新包仍是 Debug、testOnly=false、cleartext=true，仍有 INTERNET／SYSTEM_ALERT_WINDOW 與 Firebase／FCM 元件；專用 dev port18089 不碰使用者8081。兩個 Q21 升級包另外以生成設定 testOnly=true，不能混用此旗標。靜態包核對與實際 AVD 離線結果分列，不能先判 runtime 通過。所有正式後台、正式簽署、完整流量／商店隱私與 API26 runtime 項目均未判通過。
