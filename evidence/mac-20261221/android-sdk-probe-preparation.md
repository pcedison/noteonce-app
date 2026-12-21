# Android notReady：SDK-only探針與已完成Java控制測試

最新整合58的產品Module仍使用 `genai-prompt:1.0.0-beta4`：所有非AVAILABLE的checkStatus及4500ms逾時均回notReady，JS層亦會將部分錯誤折為notReady，不能由舊字串反推唯一原因。既有下載AAR／javap實證beta4的FeatureStatus是int annotation：0 UNAVAILABLE、1 DOWNLOADABLE、2 DOWNLOADING、3 AVAILABLE；GenAiException numeric code屬另一命名空間，逾時也不是SDK狀態。[Google狀態檢查說明](https://developers.google.com/ml-kit/genai/prompt/android/select-model)

選擇另建lab-only、testOnly的Instrumentation APK，對既有普通3afb APK所帶的同版本SDK/default client做一次bounded checkStatus，不改產品Module／API／JS、AI偏好、SDK版本或普通APK。沒有generate／download／warmup、提問或記事輸入；模型生成0次。這只定位當下SDK觀察，不能回填歷史notReady、證明RN／JSI全鏈或模型品質。

本機獨立 `qa/android-sdk-status-probe-mac` 分支由完整58建立，此快照仍為未提交QA檔，待實際封裝／runtime與獨立PR；沒有整合或發布。testAPK、classloader／初始化／Android身份guard及SDK結果**尚未執行驗證**，不以manifest有MlKitInitProvider就判成功。無MainActivity的Instrumentation也不等同產品前景條件，若觀察到背景相關錯誤，不能外推其為產品原因或重試求綠。

已完成純Python protocol 12項回歸與獨立審查；先前主執行緒同步取消SDK Future可能阻塞deadline的工具P1已修為僅取消自有FutureTask，SDK cancel與close留daemon worker。4500ms操作／500ms收尾後若仍不確定，保留workerTerminated=false／UNCONFIRMED及INCOMPLETE，不虛構成功清理。

其後獨占Java-only時段，真正JDK17 `javac --release8` exit0（0.623秒、heap256MiB），`java ProbeCoreTest` exit0（0.623秒、heap128MiB）。四個status／unknown、typed／other／factory／close失敗、單次請求／一次close、逾時／外部取消、blocking cancel及blocking close均走真Core控制流程的可控Future測試。來源／普通APK身份前後相同，自有群組已無殘留、pressure1。[去敏Java回條與原hash](android-sdk-probe-java-controls.json)

這些是工具控制測試，沒有Java SDK API、ADB、VM、D8、testAPK安裝或模型呼叫，不能當Android readiness或AI通過。後續仍須審查實際封裝、持久one-shot、普通APK／testAPK／signer身份、原資料及權限／時鐘保全、正常停機與清理；UNAVAILABLE／錯誤／逾時都照實記錄，不升SDK、下載模型或改產品以求綠。原G/Q與8/12統計不變。


## 後續靜態test APK已核實，runtime仍未執行

相同Core／Instrumentation及凍結manifest、pinnedSDK，以既有工具完成aapt2／javac／D8／align／原lab debug簽署；9個native／Java命令均exit0，另2個純封裝步驟完成。產物SHA256 `a74a3df340cd6e5c190aab853a6e272de072e7d6f03dad17eb7733c966e23e6f`、24,979bytes，僅供固定ordinary lab target的testOnly Instrumentation。[去敏靜態回條與原hash](android-sdk-probe-static-artifact.json)

原最後Python checker錯用舊aapt格式，並拒絕D8新產生的metadata annotation，因此該build receipt保持 **complete=false**。原frozen／所有log／APK原封保留，沒有重編或重簽求綠。其後兩份獨立純Python直接解析signed AXML／DEX及既有apksigner驗證結果，才另列 **artifact_verified=true／runtime=false**：

- 實際min26／target36／compile35、debuggable與testOnly=true、唯一固定package／target／runner、0 app components／permissions；public cert與target相同fac617…33b9c。
- signedAPK唯一DEX15,616bytes，與被dump的DEX逐字相等；15個defs精確為14個own QA與唯一 `Lcom/android/tools/r8/annotations/LambdaMethod;`。後者完整結構為flags0x3601、0fields／directmethods、3個abstract String方法holder／method／proto、code_off皆0。只接受這個編譯器metadata的完整結構，不放寬整個namespace；沒有SDK／Guava／Kotlin／RN／Expo class defs。
- 全29個凍結輸入hash核對相同。簽章由原apksigner exit0驗證；獨立signing-block解析只核certificate，不冒稱新增密碼學驗證。未上傳APK、keystore或原始記事。

build QA hash A與未來runtime controller hash B分開；新B將綁同不可變APK、三個compiled input hashes及原SDK／普通target，不重標建置來源。SDK one-shot key固定target／test APK hashes與AVD／serial，不因B改動而旁路舊claim。仍須具體adapter／身份／備份及正常關機審查，尚無ADB、SDK狀態或模型結果；原AI8/12與G/Q歷史不變。


## 首次runtime在SDK前受阻，正常救援與原失敗分開

最終B=`379e5a78…`／binding `eae47488…` 經76項Python測試（含兩項自有Python最佳化模式拒絕檢查）及獨立74項零child mock、同一late-cancel反例重播後，才單次啟既有AVD與own foreground ADB。實際runtime exit1：在target package metadata後、固定UID-list前受阻；test安裝0、SDK0、canonical claim仍不存在，故**不是notReady或模型證據**。當時未保存精確guard reason，不能猜是UID或OS原因。[閉合失敗／救援回條](android-sdk-runtime-precall-stopped.json)

原正常關機guard也失敗：實際`svc power`說明的標準shutdown句在stderr911B，stdout0B，而helper只查stdout。原runtime回條如實complete=false／quiescent=false，server／guest曾遺留；未啟新VM或SDK求綠。之後重新fresh核同run的server／VM身份、唯一serial／AVD，僅一次sync與標準`svc power shutdown`，guest離線消失後以own host:kill協定停server，無host PID／group signal。兩程序已成orphan，退出碼列UNKNOWN_NOT_CHILD，不能補稱exit0。

原failed receipt及recovery末bind探測失敗皆原封保留；另一次獨立唯讀確認原兩PID不存在、5042無listener且連線拒絕、VM／foreign／bootediOS均0、pressure1，才交回heavy。source7／compiled3／A／APK／SDK／one-shot key未改，marker保留；完整備份、permissions與clock核對尚未到達，不冒稱原資料前後exact。下一步只依實際metadata修工具解析／閉合原因，不修改產品或下載模型；新runtime仍須獨立審查及明確handoff。
