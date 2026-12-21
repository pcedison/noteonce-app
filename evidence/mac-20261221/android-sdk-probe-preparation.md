# Android notReady：SDK-only探針與已完成Java控制測試

最新整合58的產品Module仍使用 `genai-prompt:1.0.0-beta4`：所有非AVAILABLE的checkStatus及4500ms逾時均回notReady，JS層亦會將部分錯誤折為notReady，不能由舊字串反推唯一原因。既有下載AAR／javap實證beta4的FeatureStatus是int annotation：0 UNAVAILABLE、1 DOWNLOADABLE、2 DOWNLOADING、3 AVAILABLE；GenAiException numeric code屬另一命名空間，逾時也不是SDK狀態。[Google狀態檢查說明](https://developers.google.com/ml-kit/genai/prompt/android/select-model)

選擇另建lab-only、testOnly的Instrumentation APK，對既有普通3afb APK所帶的同版本SDK/default client做一次bounded checkStatus，不改產品Module／API／JS、AI偏好、SDK版本或普通APK。沒有generate／download／warmup、提問或記事輸入；模型生成0次。這只定位當下SDK觀察，不能回填歷史notReady、證明RN／JSI全鏈或模型品質。

本機獨立 `qa/android-sdk-status-probe-mac` 分支由完整58建立，此快照仍為未提交QA檔，待實際封裝／runtime與獨立PR；沒有整合或發布。testAPK、classloader／初始化／Android身份guard及SDK結果**尚未執行驗證**，不以manifest有MlKitInitProvider就判成功。無MainActivity的Instrumentation也不等同產品前景條件，若觀察到背景相關錯誤，不能外推其為產品原因或重試求綠。

已完成純Python protocol 12項回歸與獨立審查；先前主執行緒同步取消SDK Future可能阻塞deadline的工具P1已修為僅取消自有FutureTask，SDK cancel與close留daemon worker。4500ms操作／500ms收尾後若仍不確定，保留workerTerminated=false／UNCONFIRMED及INCOMPLETE，不虛構成功清理。

其後獨占Java-only時段，真正JDK17 `javac --release8` exit0（0.623秒、heap256MiB），`java ProbeCoreTest` exit0（0.623秒、heap128MiB）。四個status／unknown、typed／other／factory／close失敗、單次請求／一次close、逾時／外部取消、blocking cancel及blocking close均走真Core控制流程的可控Future測試。來源／普通APK身份前後相同，自有群組已無殘留、pressure1。[去敏Java回條與原hash](android-sdk-probe-java-controls.json)

這些是工具控制測試，沒有Java SDK API、ADB、VM、D8、testAPK安裝或模型呼叫，不能當Android readiness或AI通過。後續仍須審查實際封裝、持久one-shot、普通APK／testAPK／signer身份、原資料及權限／時鐘保全、正常停機與清理；UNAVAILABLE／錯誤／逾時都照實記錄，不升SDK、下載模型或改產品以求綠。原G/Q與8/12統計不變。
