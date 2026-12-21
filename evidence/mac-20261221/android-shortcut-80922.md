# Android 靜態捷徑修補：真 Launcher 暖／程序冷開

[PR42](https://github.com/pcedison/noteonce-app/pull/42)，精確來源 `80922df055407cc6ad4f7185b61319ff9687feed`、base `7f84a47cb7c1813a5fea239dca42ba85a17b1ea1`。此增量只涵蓋 Android 系統入口修補；原3c暖開丟草稿的[P1證據](ime-and-entrypoints-3c.md)不改判，歷史26／13／1、38／18／4及AI原raw8/12不變。[去敏回條與原回條hash](android-shortcut-80922.json)。

## 產物與修補

靜態捷徑改指向 empty-taskAffinity／NoDisplay 的中繼 Activity，再用固定 explicit today route 與 NEW_TASK／CLEAR_TOP／SINGLE_TOP 重用 MainActivity。它不讀取或轉送入站 data／extras；Widget provider未改。這符合[Android官方靜態捷徑的task規則與中繼建議](https://developer.android.com/develop/ui/compose/system/shortcuts/managing-shortcuts#start-one-activity-from-another)。

實際離線 arm64 Debug lab APK為69,385,077 bytes、SHA256 `3afb7cdec20a99fa39a9da86b0da1751a9fb879e3fcba6d2b7764c17de989251`；lab ID `invalid.noteonce.lab.r110`、versionCode1，min26／target36／compile37，內嵌Hermes SHA256 `833bbb81dc4cf3ccafa2bdde32a2c02d18483900029c6b1cb2135727968416fd`與舊3c相同。來源43 inputs、locks與公開debug signer前後一致。實際manifest仍有29 uses-permission、43 components、5 FCM components、INTERNET／overlay／cleartext／debuggable，不能由離線JS推論原生零網路能力或當作Release包。

完整 `:app:assembleDebug --stacktrace` 增量收尾exit0，2,218個APK項目逐項hash保存；三個host regression先紅後綠、API35 javac、本機ci/verify及[遠端CI](https://github.com/pcedison/noteonce-app/actions/runs/50720336576)／[回歸](https://github.com/pcedison/noteonce-app/actions/runs/50720336622)成功。原建置pressure2的自有程序群SIGINT／exit130、兩次package exit1（後次stacktrace確認Java heap OOM）、未採用的partial APK與postcheck工具錯誤均保留。改用單worker、固定pool與1536MiB package heap後完成，沒有跳過失敗依賴；資源保護門檻不當產品驗收標準。

## 真正系統入口結果

專用API35 arm64 AVD／Pixel Launcher，無Metro、source hook或直接寫資料庫。草稿及日期的fixture準備使用產品DOM事件；CDP只讀觀察狀態，入口動作則是真的Launcher圖示長按選單／Home Widget，沒有用adb URL取代。

| 案例 | 觀察 | 結果 |
| --- | --- | --- |
| 真All Apps靜態捷徑暖開 | 昨天→今天，PID3159、Host K58XME、target／loader／timeOrigin不變；今天與昨天草稿及selection保留；4筆完整raw `947c8624…a8d6`逐字相同 | 此案例通過 |
| Home Widget暖開對照 | 同PID／文件，兩日草稿及selection保留；5筆完整raw `ca696edd…78ca`逐字相同 | 此案例通過 |
| Home Widget程序冷開 | 確認PID3159消失、stopped=false且沒有自動重啟，才實點Widget；新PID4526及新文件，今天12/21，5筆raw／baseline／snapshot逐字相同 | 此程序冷開通過 |
| 真All Apps靜態捷徑程序冷開 | 確認PID4526消失後才實點長按選單；新PID4924及新文件，今天12/21，5筆資料逐字相同 | 此程序冷開通過 |

冷開使用 `run-as` 固定App UID對唯一Main PID送一次SIGTERM。已核對唯一UID package、cmdline／starttime、capabilities為0，訊號前再次核對身分，沒有root、force-stop、群體kill、guest sync或VM重啟。原 `HOME + am kill` 因UID停在LAST_ACTIVITY15、未進cached，40次觀察仍未終止，維持 **BLOCKED**；不把SIGTERM結果冒稱該方法通過，也不代替Q09快速force-stop、OS fresh cold或實體手機。

![實際暖開使用的All Apps長按捷徑選單](android-shortcut-80922-actual-popup.png)

![實際靜態捷徑程序冷開後的今天畫面](android-shortcut-80922-cold-after.png)

## 保留的測試副作用與界線

案例間的清草稿helper曾誤按下一週，訪問12/27，合法產生既有daily rule的一筆id6；唯一差異是uid6→7及該筆generated=true、done=false記事。原4筆、rule、skip逐欄不變，原4筆完整備份保留；新5筆raw SHA256為 `ca696edd82d5f97ac88b3f487cb49e1dc0e3d0f611225ff687eee71fa90678ca`。已修正helper，以明確新baseline繼續測試，沒有直接改localStorage、刪除該筆或暗中回滾，不能聲稱整輪零寫入。

安裝前第一次完整quiescent AppData備份有效。後續冗餘backup guard因amkill未終止而拒絕；原命令批次缺set-e仍繼續已授權的install-r，保留為harness失誤，未當成冷開成功。之後guard與mutation分開執行；新包初始4筆raw與舊包完全相同。

獨立複核已實算APK、2,218項、來源及暖／冷JSON／XML／PNG／備份tar一致，受影響修補未見P0／P1。外層native XML只含殼層，不冒稱其含記事；記事內容與日期來自獨立JSON及畫面。此快照尚未列入fresh Widget加入、螢幕喚醒、跨午夜或正常關機收尾結果；即使後續完成，仍不代表全部R4、AppGroup／正式簽署、G01–G60、AI品質或實機驗收通過。AI與提醒均關閉，僅用虛構資料，未部署或發布。
