# Android SDK-only 狀態探針

這是獨立的 lab test APK，不是產品功能。產品 Module、status/parse、JS、AI預設、SDK版本、權限、manifest與既有APK均不改。只觀察**當下**相同SDK/default的單次 `checkStatus()`；不能反推歷史 `notReady` 原因、RN/JSI全鏈或Nano推論成功。UNAVAILABLE是有效觀察，不是「模型可用」PASS。

準備來源為完整 `58fc9e2ffb3ea7e51e63e897ea63fc28bbceed87`。目標ordinary ID為 `invalid.noteonce.lab.r110`，既有APK SHA-256為 `3afb7cdec20a99fa39a9da86b0da1751a9fb879e3fcba6d2b7764c17de989251`（source809，Module與58逐位元相同，不能把整包重標為58重編）。公開debug cert SHA-256為 `fac61745dc0903786fb9ede62a962b399f7348f0bb6f899b8332667591033b9c`。

## 2026-12-22 實測結果

API 35 arm64 專用模擬器離線背景執行一次 checkStatus，在 119 毫秒內回覆 UNAVAILABLE（0），沒有逾時或 SDK 例外。未下載或執行模型。這項觀察只適用於該次背景環境，產品前景與其他裝置仍須分別驗證。

測試套件已移除。前後 LocalStorage 及 IndexedDB 封存檔雜湊一致，原有 60 個檔案內容均相同，另新增兩個 Android DataTransport 資料庫相關檔案。未確認其內容或網路傳輸。權限、時間設定及原停止狀態相符，模擬器與 ADB 均正常退出。

## 執行前檢查

在此目錄使用 Python 3.12 執行 `python3 -B -m unittest discover -p '*_test.py'`。完整測試需要本機保存的 SDK 與建置證據。只在專用測試環境使用本工具。實際執行結果見 [工程狀態](https://github.com/pcedison/noteonce-app/blob/engineering/status/STATUS.md)。

Android 15 的套件資訊使用 appId。解析器只在指定套件區段接受唯一的 appId 或舊版 userId，另查詢明列 UID 的套件清單及 run-as 身分。關機說明可能由標準錯誤輸出傳回，因此同時檢查兩條輸出串流，仍要求成功結束與預期的關機指令說明。錯誤記錄僅保留預定義的階段、類別及代碼。

## 建置階段的歷史紀錄

2026-12-21獲得獨立Java-only handoff後，JDK17 `javac --release 8` **exit0**、`java ProbeCoreTest` **exit0**，各約0.623秒，固定heap256/128MiB。真正跑過四status/unknown、typed/other/factory/close error、timeout、external cancel、阻塞cancel及阻塞close控組；測試main跑到成功stdout。沒有送signal、stopReason或自有PGID殘留；source/輸入前後exact、pressure1、零其他compiler/VM。當時可用**磁碟**約3.220GiB，記憶體另以pressure判斷。

實際命令、hash、exit、elapsed與stdout保存在lab根目錄：`evidence/android-query-availability/java-20261221T045656Z-99e8ecf0/{receipt.json,step-0.log,step-1.log}`。本次編譯的Core/Test來源均仍可由hash核對。較早的prepared-receipt仍是當時「未編譯」快照；原Java receipt內嵌inventory的舊固定 `Java_tests_compiled_or_run:false` 欄位原意是**inventory指令本身不執行Java**，不是否認另列的實際exit0。新inventory已改成明確的per-command欄位，舊回條不覆寫。

**test APK已實際建置，獨立靜態接受；尚未runtime。** 單次aapt2/javac/D8/align/sign及驗證工具全exit0，原Python checker因SDK37輸出格式／精確D8 metadata例外而保留complete=false。另經外部純Python及peer直接AXML/DEX/signblock審查，root接受 `artifact-independent-accepted.json`（SHA7b0f5f…48ad6），artifact_verified=true/runtime=false；原失敗回條c6e5…、frozen acd301…與APK a74a3d…/24979bytes全部不改。

後續checker及concrete runtime adapter是**host B來源**，不可重標舊build A=0d9759…；Core/Instrumentation/Manifest與SDK jars、signed APK均不變。沒有重編/重簽，沒有ADB/VM/SDK/model呼叫。`runtime_adapter.py`只有source/pureMock，freeze只記metadata；execute必須再有root明確handoff及approved binding SHA，不能自行啟動。Runtime source B與immutable build A分欄，SDK claim key不含B。

| 檔案 | 層級 |
| --- | --- |
| `ProbeCore.java`／`ProbeCoreTest.java` | 無Android/SDK依賴；純JVM實際編譯與控組通過 |
| `SdkStatusInstrumentation.java`／`AndroidManifest.xml` | 平台Instrumentation、固定lab/test ID、testOnly=true；實際Android編譯／test APK靜態接受；尚未執行 |
| `protocol.py`／`protocol_test.py` | 真閉合stdout/schema parser，12個Python tests通過 |
| `driver.py`／`driver_test.py` | Java-only CLI與SDK生命週期policy；18個純fake Python tests通過，具體adapter在runtime_adapter.py，尚未執行 |
| `prepare.py` | 純offline來源/SDK/target metadata核對；不執行Java/ADB/VM/SDK |
| `process_owner.py`／test | CPython/mainthread/SIGCHLD/sole-reaper與deferred TERM/INT強lease控組；全mock，不建立child或送真signal |

## 固定單次SDK邊界

Runner只允許固定target/test package、雙方debuggable、同signer、無參數，並以static claim限制同process只呼叫一次。test APK沒有Activity、receiver、provider、permission、自動入口、HTTPserver或deep link。不啟MainActivity、ReactHost或WebView，不讀記事／prompt／storage／檔案／設定，不加入產品API。

唯一SDK序列是default `Generation.INSTANCE.getClient()` → `GenerativeModelFutures.from(model).checkStatus()`一次 → finally `model.close()`。沒有generate/download/warmup/getBaseModelName、模型選擇、poll或retry。App不新增網路API；不能在未實測時聲稱底層SDK沒有自己的背景活動。

SDK工作在一個自有daemon worker，以monotonic4500ms總deadline及最多500ms清理觀察。controller只取消自有FutureTask/executor；**SDK Future.cancel、分類與close都留worker**，避免SDK cancel阻塞主執行緒。取消、own timeout及SDK錯誤分開；忽略interrupt或cleanup不明時，workerTerminated=false/UNCONFIRMED，分類INCOMPLETE，不因拿到JSON就宣稱SDK已停。這個邊界已含真正JVM阻塞cancel/close控組。

Pinned beta4的FeatureStatus是int annotation：0=UNAVAILABLE、1=DOWNLOADABLE、2=DOWNLOADING、3=AVAILABLE；未知signed int留UNRECOGNIZED。GenAiException是另一個allowlisted numeric namespace；未知碼保留GENAI_ERROR、code=null，不捏造FeatureStatus。timeout/error不是SDK status常數。回傳不包含exception message/class/stacktrace、記事、prompt、model output或裝置識別。

既有target APK內prompt/common properties都明載beta4，manifest有nonexported MlKitInitProvider。這只是靜態metadata，**不是probe或context成功**；失敗就閉合記錄，不偷偷手動初始化全域SDK。因不啟MainActivity，這次觀察可能在**背景**；若是background相關GENAI_ERROR，不能外推為產品前景notReady的唯一原因，也不為求綠重試改前景。

## 目前可審的driver與測試

```sh
PYTHONDONTWRITEBYTECODE=1 python3 protocol_test.py -v
PYTHONDONTWRITEBYTECODE=1 python3 driver_test.py -v
PYTHONDONTWRITEBYTECODE=1 python3 driver.py plan
```

protocol拒絕extra/private/duplicate keys、bool-as-int、錯誤status/code配對、未知enum、超界資料、缺/多JSON、非零exit或缺正確terminal，cleanup不明不成功。classifier分OBSERVED_STATUS／OBSERVED_ERROR／TIMED_OUT／CANCELLED／UNSUPPORTED／BLOCKED／INCOMPLETE，沒有籠統PASS。driver tests使用完全fake Ops，涵蓋來源/SDK/target/artifact負例、持久one-shot、checkpoint順序、呼叫失敗收尾、未知test APK拒卸載、權限變動、原epoch+elapsed、foreign VM拒關、-O/envopt及自有PGID正常退出/資源stop控組。它們**不能**替代真Android簽章、安裝、資料保存或關機驗證。

所有Python入口最前explicit拒絕optimized mode，不依賴assert。`driver.py plan`只印argv；`java --execute-java-only`是需明確handoff的Java-only階段，不能自行重跑。concrete adapter只接受固定artifact A／來源B／installed bytes／AVD/UID/port；執行flag仍需另次handoff，不能以布林self-filled JSON代替真實身份。

最新Host B另有76個純Python測試通過，包含INT／TERM在有效結果後仍overall=false、每2秒資源stop、取消後固定host觀察、partial-startup正常server清理／未知quiescence，以及未驗stdout不落盤。舊B的兩P1與startup／tail控制紅例，以及63a6在cleanup快照後的late-cancel紅例另保留。終局回條在context最後清理並恢復handlers後，才由保留controller的真實cancel flag歸併；這涵蓋快照回傳間隙與__exit__清理期間的INT／TERM。修補不改舊binding或build來源；真runtime仍為零。

新build controller補強以 `BUILD-ONLY.md`／`process_owner.py` 為準：任何Popen前重驗單thread CPython mainthread與SIGCHLD default，reset清SA_NOCLDWAIT；SIG_IGN/custom拒絕。TERM/INT只設取消bool、強引用保留每個Popen，不在return/assignment gap任意raise；不mask child signals。已reap不signal、initialESRCH保守失敗、BaseException/未知spawn產閉合非成功回條。新增ownership11、driver18、package7、protocol12，合計48個純Python/mock tests通過；不因此重跑已過的Core JVM或宣稱native package已驗。

Java命令固定JDK17：javac `-J-Xms32m -J-Xmx256m -J-XX:MaxMetaspaceSize=128m --release 8`；java `-Xms16m -Xmx128m -XX:MaxMetaspaceSize=96m`，均關閉heapdump、OOM退出。輸出在新exclusive `java-UTC-random/classes`，每個自有child deadline30秒，正常exit後不向cached PGID送signal。這不是APK或Release建置。

## 已完成test APK建置的原流程（不可重跑求綠）

1. root明確交回build slot後，固定新output、來源/QA hashes、target3afb及cert、cached beta4 jars與工具版本；guard失敗停，不下載或清別人的工具。產品路徑必須與58 exact。
2. 已有JDK17、SDK35 android.jar、buildtools37 aapt2/D8/zipalign/apksigner、兩beta4 AAR及Guava/Kotlin jars。aapt2只link本test manifest；javac只編Core/Runner，不放CoreTest；D8只以這些runner classes為program input。SDK/Guava/Kotlin只當compile/D8classpath，**不重複打入testDEX**。
3. 加入classes.dex、zipalign至新路徑，再用既有lab debugkey簽test APK；不把private key材料放evidence。獨立核對hash/cert/package、testOnly/debuggable/min26/target36、唯一instrumentation target/class、無權限與exported元件、DEX只有runner/helper。所有工具exit/命令/log/manifest/checksums保存。target APK與產品檔案重新hash不變。
4. 這些是待驗正常SDK流程；classloader/context是否真的能取得target的beta4，必須等實跑，不能拿properties或provider當PASS。

## 後續單次runtime與收尾（仍未授權執行）

1. 只重用自有 `NoteOnce-durability-1d15`／serial5584／ADB5042；root指定資源預算並交唯一VM後才boot。fresh核exact AVD/serial、target3afb/ID/cert/debuggable/唯一UID、無其他VM、正常pressure與freeDiskGiB。不能動foreign8081、其他ADB/VM、安全設定或正式ID。
2. 本policy**只接受原targetStopped=true且PID空**，保opaque自有虛構AppData備份及hash、permissions、guest epoch與同process monotonic、timezone/auto flags/network/forward狀態。不解析記事。不為滿足guard任意殺App；狀態不符就BLOCKED。
3. test ID已佔用即拒絕。持久claim以target/testAPK/AVD/serial為key，exclusive-create後才安裝；換新run目錄也不能自動retry。Install只對新同signer test APK `adb install -t`（無-r）；實際安裝bytes/manifest/cert核對後，單次固定命令、無-e：

   ```sh
   adb -P 5042 -s emulator-5584 shell am instrument -w -r \
     invalid.noteonce.lab.r110.availabilitytest/.SdkStatusInstrumentation
   ```

4. `sendStatus`只輸出一份sdkProbe JSON與terminal−1。Host嚴格parse後exclusive保存sdk-result/receipt，附來源/target/test hashes、工具metadata、UTC/elapsed/exit。缺結果、多結果、schema錯、cleanup不明均不成功；即使SDK回UNAVAILABLE也只說當下狀態，不重試/換模型/改前景。
5. Instrumentation會改target lifecycle、SDK可能寫cache，不能稱no writes或混入R4 warm/Q09快停證據。SDK測量結束後才還原原stopped=true；permissions與static settings必須exact，**guest clock核原epoch＋同process elapsed（容許5秒）**，不可要求牆鐘等於舊epoch或直接重設。異常記INCOMPLETE，不默默grant/revoke/reset設定。
6. 保存結果與post opaque checkpoint後，只在fresh identity仍同一test APK時卸載test package；hash不明則拒卸載，不動target資料。任何恢復失敗保留回條，不覆蓋原fixture/LS/origin。自己的forward收掉後，tail sync＋標準svc power shutdown，實際觀察ADB offline及emulator正常exit0，再停自己的ADB。tail sync只是guest收尾，不是durability修復，也不能把SDK worker清理未明補成成功。明確回報heavy handoff。

真ADB adapter、固定claim path、A/B binding與正常關機接線已有source，但仍待peer審查／真正runtime；不得把pureMock當成Android執行證據。沒有root的新階段授權，不打包、不安裝、不啟VM、不呼叫SDK、不推PR。
