# FoundationModels 主機診斷

這個工具只呼叫 Mac 上的 `SystemLanguageModel.default`，使用固定虛構題，直接重用產品的 `DevicePlan.swift`。不讀記事、帳號、Expo 儲存區或模擬器，不連外部 AI，不切換 Apple Intelligence 設定，不下載模型，也不設定 `GITHUB_ACTIONS`。

需要 Apple silicon Mac、macOS 26 或更新版、Xcode 26 或更新版（已選定 Command Line Tools）、Python 3，以及主機本來就已備妥的 Apple Intelligence 模型。工具避免使用 macOS 27 才新增的 API，以保留 Xcode 26 SDK 的編譯相容性；仍必須看實際生成結果，不能只看 availability。

在 repo 根目錄執行：

```bash
bash ci/apple-model-probe/run.sh plain
bash ci/apple-model-probe/run.sh raw
bash ci/apple-model-probe/run.sh envelope
bash ci/apple-model-probe/run.sh unseen
# 或一次跑全部：1 個最小文字題 + 各 2 次新 process 的 3 題 typed 測試
bash ci/apple-model-probe/run.sh all
```

`raw` 直接送三道 `ci/smoke.sh` 的虛構問題；`envelope` 送 `src/query.js` 的相同英文前綴與 JSON 字串包裝。runner 會先比對前綴，若產品提示已變更便停止，避免拿過期包裝作對照。`unseen` 使用另三題未見的合成題，涵蓋品項修飾詞、預約及一般記事。每個 typed 模式跑兩個獨立 process、每個 process 三題；這不是重新開機或卸載系統模型的冷啟動保證。

工具以 `mktemp` 編譯最小 Swift 執行檔，結束時刪除生成物。每個 process 最多 45 秒，逾時會被終止並明確記錄。stdout 為 JSON Lines：環境／可用性／locale、生成布林、意圖與主題 exact 比對、字數、主題是否等於預期加意圖詞／完整問句、耗時及每輪計數。永遠不印題目、模型回答、`localizedDescription` 或 `userInfo` 原文。stderr 只記位元組數，不保留或輸出內容。

失敗透過與原生 Debug 模擬器相同的 `QueryDiagnostics.payload` 記錄 NSError：完整安全網域、完整 signed code、階層路徑與深度，涵蓋 `NSUnderlyingErrorKey` 及 `NSMultipleUnderlyingErrorsKey`，全域至多八筆並防循環。安全網域僅允許 ASCII 字母、數字、點、底線和連字號，且長度至多 256 bytes，否則顯示 `redacted`。`truncated` 表示仍有資料因上限或循環而省略。

退出碼：`0` 表示所有指定題的生成與 exact 比對均通過；`1` 表示原生失敗、逾時或比對不符；`2` 表示模型 unavailable，題目未執行。`availability == available` 本身不算推論通過。這些固定題的結果不能推論任意問題準確率。

這是 **macOS 直接呼叫**，不涵蓋 Expo bridge、iOS 模擬器、`queryPort` 14 秒逾時、儲存庫核算或本機答案。iOS 仍需另驗兩次 app 冷開與題目／原文答案。Apple 的 [WWDC25 示範](https://developer.apple.com/videos/play/wwdc2025/259/?time=946) 說明模擬器使用備妥的開發 Mac 模型環境；主機推論成功不能替代模擬器證據。[模型可用性文件](https://developer.apple.com/documentation/foundationmodels/detecting-available-apple-foundation-models) 區分本機 `SystemLanguageModel` 與伺服器 `PrivateCloudComputeLanguageModel`；此工具只使用前者。

安全診斷的合成 NSError 測試（不需要模型）：

```bash
bash R1-05/NoteOnce-Expo-R105/modules/query/ios/tests/run.sh
```

原生 app 只在 `DEBUG && targetEnvironment(simulator)` 失敗時寫安全診斷，訊息前綴 `NoteQueryDiagnostic`，subsystem `invalid.noteonce.lab.r110`、category `FoundationModels`。可由指定測試模擬器的 `log stream` 收集；Release 沒有診斷 helper 或 log。原有 `SIMERROR` 回傳協定保留，不能用它還原原始 domain 或完整 code。

同一個 Debug 模擬器的 `status()` 現在另寫 `event=availability` 診斷，使用固定 enum 值 `available`、`deviceNotEligible`、`appleIntelligenceNotEnabled`、`modelNotReady` 或 `unknown`，以及 `supportsZhHantTW` 布林、`osVersion` 三個數字。`sdkVersion` 只接受 App 的 `DTSDKName` 中 `iphonesimulator` 後的 1–3 段 ASCII 數字；格式不符時為 `[0,0,0]` 且 `sdkKnown=false`，不印原 metadata。這能分辨原本一律回傳 `notReady` 的不同原因，對外 status、推論 prompt、兩次冷開與題目閘門均未改，也沒有加入 polling 或變更系統設定。

上述測試命令也驗證四種公開 availability enum、未知值的封閉輸出、locale 布林、SDK metadata 過濾；以選定的 iOS Simulator SDK、部署版本 iOS26 typecheck 真正 logger，並確認非 Debug 編譯完全排除診斷型別。不會建立 App、啟動 simulator 或存取模型。Apple 的 [availability](https://developer.apple.com/documentation/foundationmodels/systemlanguagemodel/availability-swift.property) 與 [UnavailableReason](https://developer.apple.com/documentation/foundationmodels/systemlanguagemodel/availability-swift.enum/unavailablereason) 公開 API 均自 iOS/macOS26 起提供；本機只有 SDK27.2 時，不能把 typecheck 說成已用 SDK26 編譯，SDK26 仍由原 CI runner 驗證。

## 單次 CI host 對照（僅診斷）

`ci-run.py` 只允許原 GitHub repository 的 macOS runner。它以 macosx SDK 編譯同份 `DevicePlan`、安全診斷 helper 與 Probe，然後各啟一個 process：`ci-plain` 固定英文 OK 一題，`ci-envelope` 以與 `src/query.js` 逐字比對的原 envelope 跑原三道繁中 typed 題。最多四次生成，每個 process 合計45秒，無 retry／polling／其他模型。availability 非 available 或對應 locale 不支援便 skip，不啟用 Apple Intelligence、不下載模型、不讀記事。

CI 模式的環境欄位只有公開 availability 固定 enum、OS三數字及兩個 locale 支援布林；Python 另外記 `hostSDKVersion`（**macosx**三數字）、`hostOSVersion`。輸出只保留驗證過的 event／stage 常數、sampleIndex、生成與 exact 比對布林、字數／耗時、安全 NSError domain／signed code／path／depth／truncated，以及 process exit／timeout／stdout與stderr bytes。任意 stdout、環境字串、錯誤原文與未知欄位不轉印；缺失或重複 availability、額外或重複 sample、未知欄位均標 invalid-output。stderr 只計 bytes。fixture tests 在 `ci/verify.sh` 執行，不載入模型或 Swift。

workflow 在原 smoke 之後執行這個非阻擋診斷，即使原 smoke 失敗仍可收集；**原 smoke failure 保留**，host 成功不能補 App gate，也不改先前 raw topic8/12。plain 英文與 typed 繁中還同時有語言、題材、instructions、schema 差異，只能縮小假說，不能單憑對照證明 schema 或1026根因。host process45秒也不是 App queryPort14秒或兩次 App 冷開的證據。所有編譯暫存只在本次擁有的臨時目錄，結束即刪；沒有主機／模擬器全域 cleanup。
