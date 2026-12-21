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


## V3純提案的兩個新反例與V4修補審查

V3 freeze `5db5f68cf74f31ba9c42390f65d82266406d992829ceecf06e73ad23814fe9ae` 的63個純mock及verify-only雖過，獨立新反例仍重現兩個P1：[閉合結果](apple-v3-mock-review-blockers.json)。其一是killpg OSError記錄後、denied設置前遇Stop，下一次cleanup再送TERM（mock兩次）；其二是Popen返回至strong registry註冊前遇中斷，spawn1／registered0。均為mock，真child／signal／模型0，不證明原native失敗原因。原完整唯讀11輸入、63通過與兩紅反例都保留，沒有授權V3 live。

另存V4修補採TERM／INT handler只設取消旗標、安全點才處理，Popen前先註冊inert holder，signal syscall前單調attempted／uncertain鎖存，出錯或不確定後只poll不重送；reap後永不按cached PGID送signal。保留雙volume2.25GiB及既有memory／foreign守門，工作目錄無自動刪除。最終source freeze `793b89cf3c1f945776270870ad930b67acb9e1c72f46aca6a09db58ab981a8d2`、readonly snapshot SHA `21c5c0d95389985f85c6d0632cda44bacf64cd112cb15e445da820b7be35d40c` 的81純mock／verify-only及獨立舊反例重播完成，兩P1已在純測試關閉；這不等於Darwin實跑已過。下一步僅另授權兩個無子孫、無外部IO的自有Python生命週期控制，尚未因此授權Swift或模型。

V4交付曾發生source在交pin後又修改的流程錯誤：指定6a990而實際為07dcd，peer在prehash／verify-only拒絕、0native，未補判。兩個舊版後由已記錄patch明確重建出對應SHA，標RECONSTRUCTED、不是當時原檔；9個固定模型／fixture／envelope輸入不變。793最終snapshot唯讀且前後核對，原mismatch回條保留，不把後版冒充舊pin通過。


## V4實際Python通過，Swift單compiler仍在資源守門停止

final793來源另做兩個固定、無子孫／外部IO的真Python payload：A讀pipe EOF後stop，exit0／0signal／reaped；B收到READY後stop，唯一TERM、freshpoll得-15並reaped，兩案無fault、恰2child／0retry。沒有kernel-inspection或killpg替身。[實際生命週期回條](apple-v4-python-lifecycles.json)。這只驗兩個Python案例，不證Swift或原EPERM根因。

之後在byteexact新execution copy另授單baseline compile-only。run20261221T053849271097Z的ps row捕捉swift-frontend95478、PPID95464／UID501，後者正是強ref的own swift-driver；不同PGID被原單PGID資源規則列native-heavy，守門停exit3。V4只TERM自己的driver一次，freshpoll得-15／reaped，沒有cleanupException／signalErrors／fault，未對frontend或新PGID送訊號。[閉合資源停止與層級證據](apple-v4-compile-resource-stop.json)

driver SID95464有記錄，frontend SID=null且當時errno未捕捉，不能猜同SID／消失或權限原因；owner在guard瞬間未另取樣，只有control-flow推論及稍後cleanup的直接lease檢查。frontend只在停後確認PID不存在，沒有exit status，不能宣稱自然退出或回填原run根因。binary不存在，仍不算compiled。

自有supervisor／driver／frontend與直接後代停後皆無殘留、全域guard clear、pressure1，最小雙volume freeDisk2.926GiB。68個cache檔／40,479,487bytes保留並逐hash，沒有刪活檔。尚無candidate compile、availability或模型生成，原8/12不變。

下一V5只做純資源盤點提案：重新確認row活性，僅明確ESRCH算已消失；未讀到或EPERM仍阻擋。只有未退役的真strong lease、compiler角色、當下實讀同SID／UID與限定Swift family才可列owned resource，VM與未知工具不豁免；不給任何新PGID訊號權限，每新stage仍須無owner的全域clear。這些條件尚未實跑，不由舊SID=null啟用豁免，也不改模型輸入或門檻。


## V5 真實編譯與單次 ABBA：兩版本皆未達標，topic-first 不採用

V5 freeze `a51a04614f4f8328f68782897b6ada46ad6b86ef7e9fc4e2ce317e687f78fb32` 的106純mock、verify-only及獨立審查通過後，先做一次compile-only：compiler／CLI皆0、自然reap且0訊號。本輪實讀driver與frontend同SID、不同PGID，在有效compile lease下列owned resource；這是新直接觀察，不回填V4的null SID。

另在新副本執行預先凍結的唯一ABBA（baseline1→topic-first1→topic-first2→baseline2），只換topic／intent宣告及Guide完整區塊順序，其餘9個模型／fixture／envelope輸入不變。兩compiler與四model process皆exit0；四次availability與繁中支援皆true，恰24次attempt／24次generated、intent24/24、NSError0，無timeout、guard stop、signal、retry或best-of。CLI exit1是下列語意門檻未過，不能寫成原生呼叫失敗。[完整閉合回條](apple-topic-order-abba-v5.json)／[每題固定flags](apple-topic-order-abba-v5-fixtures.json)。

| host版本 | 原3題，兩輪 | 固定追加3題，兩輪 | topic合計 | intent合計 | 門檻 |
|---|---:|---:|---:|---:|---|
| baseline | 3/6 | 3/6 | 6/12 | 12/12 | 未通過 |
| topic-first | 3/6 | 4/6 | 7/12 | 12/12 | 未通過 |

一個樣本差異不構成改善或因果證據；原三題兩版本皆未達全符，故**不採用topic-first**、不因這輪再改Guide重試。24次額度全部用盡，之前四個canonical owner皆0次，不重計mock／複製snapshot。這是macOS host固定題假說，非iOS App兩冷gate或未見題驗證；歷史8/12保持failed，不改判、不被新分母取代。無NSError也不證CI的MMS1026已修。

停後9個已知PID／groups／直接後代皆無殘留，無owner全域guard clear、pressure1／VM0／iOS0／foreign0，最小雙volume freeDisk約2.775GiB；11輸入及24檔readonly snapshot前後相同。兩個binary及70檔／約40.93MB workingdir原地保留，沒有新cache副本或刪marker。原PR36仍draft，PR41確認原型獨立，AI預設關閉／只解析提問／不讀記事與不寫庫原則不變。
