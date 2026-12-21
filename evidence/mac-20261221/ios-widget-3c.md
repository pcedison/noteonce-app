# iOS 真 SpringBoard Widget：加入通過，點擊未啟動App

精確來源 `3c59758d9fb5c973c5cfcf196079403566a5ad5d`、既有5E iOS27.2 arm64 Simulator Release1.1.0/build3，lab ID `invalid.noteonce.lab.r110.upgrade`。未build／install／sign／erase、改OS安全設定或呼叫模型。Simulator簽署關閉、實際為ARM64 linker ad-hoc，詳[簽署界線](ios-simulator-signature-scope.md)；AppGroup本輪仍未驗。[去敏結果與原回條hash](ios-widget-3c-result.json)。

Device Hub正確bundle在boot並選取5E後仍無可讀host canvas；此工具阻塞保留。指定5E的原生截圖已看見真正SpringBoard，取得等價可見畫面後，才用原生AXE逐步操作，沒有盲送Home。

| 實際案例 | 本輪結果 |
| --- | --- |
| 真Home長按→編輯→加入Widget→搜尋noteonce→預覽→加入／完成 | 此加入案例通過；picker列出「今天的記事」，Home顯示靜態「記一筆 noteonce」，沒有記事內容 |
| Main尚未啟動時真Widget點擊一次 | 未通過；點前Main PID不存在，點後兩次觀察仍是SpringBoard且Main PID不存在 |
| OS／註冊的窄診斷 | 真touch、WidgetRenderer的widgetURL action、CHUISWidgetLaunchRequest及正確effective container已觀察；App註冊scheme與compiled Widget URL同為noteonce-r110，App／appex均build3。未證實scheme不符、簽署拒絕或唯一原因 |
| 一次普通App啟動正控制，無URL | simctl launch exit0／PID87709，今天12/21、ready、4筆／1rule及資料碼正確；只通過此控制，不抵銷Widget失敗，也不代表真App圖示或URL控制已驗 |
| Widget暖開／暖草稿 | 未執行，不以一般啟動或openURL補判 |

![真正加入後的Home Widget，僅泛化標籤](ios-widget-3c-home-bound.png)

較早的accessoryRectangular archive曾有bundle版本不符警告，早於本次tap且family不同，只留調查線索，不能當systemSmall／tap的唯一根因。沒有照訊息重建或reset LaunchServices資料庫，也沒有重新簽署求綠。

收尾只由真UI移除此輪新增Widget；原圖示可能重排，不聲稱Home版面像素相同。own App正常terminate0、5E正常shutdown0，無booted Simulator。開機前及關機後的AppData APFS副本，以SQLite mode=ro／query_only核對：r110及保留r105原raw均為 `712560e842475926a724fd2d71ab6e80e9faf9cbf11bc19a9e7ed833542a1822`，4筆／1rule／2日期／1skip、原順序及全部3列LocalStorage完全相同；App／Widget／main.jsbundle hashes未變。AI與提醒維持關閉，沒有送出記事。

[#13](https://github.com/pcedison/noteonce-app/issues/13)保持未完成；以上不改歷史26／13／1、G38／18／4或AI8/12，不代表正式簽署、AppGroup、完整R4或實體雙機通過。
