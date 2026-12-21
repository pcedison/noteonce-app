# Apple 欄位順序實驗：首次在編譯階段停止，模型0次

這是原raw品質修繕的獨立準備，不修改產品或原8/12失敗紀錄。唯一候選是將相同@Generable schema的topic欄位及Guide移到intent之前；Apple說明欄位按宣告順序生成，因此它是可檢驗的順序假說，並非已證改善。[Apple官方生成順序說明](https://developer.apple.com/videos/play/wwdc2025/301/?time=713)

預先凍結SHA256 `5d63df79cf161b71bb95a49195ed4afd2a3796aea912cc9aa6b8ccb2b6ee3f4c`，11份輸入、原始三題及固定追加三題不變；計畫ABBA四個六題process、最多24次、不重試／不挑最好，每process整體45秒。這是Mac host probe，不代替原iOS App兩次冷啟動共6題的gate。

首次run `20261221T044315099917Z` 的preflight為pressure1、0VM／Simulator／foreign heavy；baseline compile開始後，guard記錄foreignNativeHeavyCount=1並停止，CLI exit4，另回報internal-error及cleanup-failure。**沒有完成可驗證compile outcome；未檢查availability、未啟模型client、模型生成嘗試0次**。不是0/24語意失敗，亦無候選品質分數。[獨立停後核對與原events hash](apple-topic-order-first-attempt-stopped.json)

原工具只記foreign數量，沒有保留該程序身分；exception類別／errno也被遮蔽，不能事後聲稱是自家compiler誤判、EPERM或其他唯一原因。純mock已重現一項工具缺口：非ProcessLookupError的killpg OSError會跳過process摘要並被折成上述兩個通用錯誤；這不證明本次恰為該錯誤。

停後另做唯讀核對，原supervisor／自有PGID及Swift／clang compiler均已不存在，pressure1、0VM／foreign heavy；未手動送signal。這是獨立事後觀察，不能回填原cleanup protocol為成功。原one-shot marker、11輸入hash及失敗events完整保留，沒有重跑原native實驗。後續先修繕可驗證的安全診斷／收尾，再審查是否可用新freeze執行；不忽略外部compiler、不取消保護條件或重試求綠。AI預設關閉、無記事輸入、外部模型、模型下載或付費服務。


## 後續V2：只編譯一次，實際捕捉清理PermissionError1

另存閉合診斷副本freeze `4485a56df1e9d97a8495dcf5b550656f6b9710de60b90c94fa50189015b91940`，只改診斷與純測試，OwnedChild及guard分類逐字不變；27個純mock與獨立審查通過後，另授權strict compile-only，只有一個baseline compiler／120秒上限、零候選／availability／model。原5d輸入、失敗及marker不動。

run `20261221T045435393414Z` exit4，實際process與main-final清理均記下PermissionError／errno1；這輪runtime guard為clear、foreign0／pressure1，沒有重現原foreign1。compiler exitCode=null、cleanup-failure，因此仍不能當編譯通過；stdout／stderr皆0B不是成功證據。**模型client與生成嘗試仍0，沒有新品質分數**。[V2去敏回條及原hash](apple-topic-order-v2-compile-only-stopped.json)

這只證V2確有清理PermissionError1，不知道是TERM／signal0／KILL哪個或OS原因，不能回填原run因果。停後唯讀確認自有supervisor／group／直接後代皆不存在、guard clear，沒有manual signal；原cleanup成功與否仍不補判。後續先審查可驗證的reap-aware停止協定：實際reap後永久收回group訊號能力，不能對cached PGID再次送訊號；EPERM本身不能當退出。僅純提案／mock中，尚未用此新協定重跑native。
