# 7f iPhoneOS未簽署編譯與產物檢查

精確來源 `7f84a47cb7c1813a5fea239dca42ba85a17b1ea1`，完整App tree `abf5de2d6c2d2997335bb34372865f2371e27e41`。以獨立副本、固定依賴、Xcode27.2編譯真正iphoneos／generic iOS／arm64／Release，jobs2、簽署關閉。App與Widget為lab測試識別、1.1.0/build3，沒有註冊識別、登入、簽署、安裝或發布。[去敏產物回條](ios-generic-device-7f84.json)

App編譯exit0，85秒／42個每2秒資源樣本，最低可用約2.51GiB、最大pressure1，未觸正常停止門檻。App／Widget、8個framework及2個Widget附帶dylib皆為device IOS／arm64，Mach-O minos不高於16.4；App／Widget Info minimum亦為16.4。FoundationModels實際為`LC_LOAD_WEAK_DYLIB`。這些是靜態相容性檢查，不代替iOS16.4或任何手機runtime。

所有元件未簽署、沒有embedded profile、本機Hermes bundle存在，Release診斷marker排除。App／Widget entry及Widget payload各自與dSYM DWARF的UUID配對。Widget既有生成設定是Release／`-Onone`／ENABLE_DEBUG_DYLIB=YES，條件只有COCOAPODS／EXPO_CONFIGURATION_RELEASE、沒有DEBUG；因此保留並檢查實際`.debug.dylib`與`__preview.dylib`，沒有因檔名略過、刪除或重編。特定NSUserActivityTypeBrowsingWeb匯入也核為Foundation，不是CoreServices。

App executable SHA256 `712b7d6304bd1682211f16ac69f5b1d847029ba4a8fbc99d02de7c21294ce821`，main.jsbundle `c918678cb096ac19d57ca074e6fd5951b806232b2789c6aab5fe99f0460f5014`，146個App檔案的manifest摘要 `ee47ca2cd7cc587a63e00d43537aaad8cde3e30862b1b7f370029f9b0ef25897`。root另獨立核對全部App與14個dSYM檔案，清純compile cache前後逐檔相同。這個device bundle與3c Simulator bundle各記實際hash，不宣稱跨產物byte相同。

先前兩次失敗完整保留：第一次外加的寫入保護wrapper與SwiftPM manifest sandbox衝突，exit65；第二次獨立JSI stage已真正編成device slice，但App的Swift macro/plugin同樣遇wrapper巢狀衝突，exit65。最後把278個共享dependency連結全部APFS COW實體化，23,386檔逐byte核對、6,865個內部連結無escape，才移除我們額外加入的外層wrapper；SwiftPM／compiler原有sandbox保留，沒有改OS安全設定、來源API或Mach-O平台標記。39項source manifest、535項native輸入、7份archives及原共享來源前後不變。

成功編譯後的首次postcheck因未知framework分類與多DWARF集合比較暫停；原false回條保留，另以SDK／Apple一級來源確認availability並修正驗證器逐binary配對，只重讀同一產物，沒有重build或改binary。ActivityKit自iOS16.1可用；CoreServices官方DocC metadata列iOS12.0，其餘已查SDK annotation。[ActivityKit官方說明](https://developer.apple.com/news/?id=ttuz9vwq) · [CoreServices官方metadata](https://developer.apple.com/tutorials/data/documentation/coreservices.json)

最後artifact_verified=true、runtime_verified=false；原失敗provenance、人工availability核對、最終驗證及cache清理回條以hash相接。正式Bundle ID／App Group後台、簽署權限、Widget／AppGroup runtime與同SHA雙機仍待完成，不能把未簽署編譯當作手機包已可驗收。
