# 單獨 test APK 建置審查

本階段只建置 `invalid.noteonce.lab.r110.availabilitytest`，不ADB、不VM、不呼叫SDK／模型。普通target3afb與產品檔案全不改，沒有Gradle／prebuild／npm／下載。已有純Core JVM控組exit0不重跑；本次編Core/Runner以驗實際pinned Java Futures API，CoreTest不放進APK。

先以純Python `package_only.py freeze` 建立exclusive `evidence/android-query-availability/package-UTC-random/`，保存所有QA／target／tool／SDK jars／debugkey的hash與**完整固定argv**於 `frozen.json`；只有空classes/dex目錄，沒有任何native/Java指令執行。root讀取frozen.json後才能另授建置。

固定順序：

1. SDK37 aapt2 link本test manifest（compile library SDK35 android.jar、min26／target36）。
2. JDK17 javac，heap256MiB／Metaspace128MiB，`--release 8 -proc:none`，只Core與SdkStatusInstrumentation；classpath僅android.jar、既有GenAI common/prompt beta4 classes.jar、Guava ListenableFuture1.0與Kotlinstdlib2.3.21。
3. 純Python只將own runner/helper classes打入新program jar，拒絕SDK或CoreTest classes。
4. JDK17直接執行SDK37 R8 D8 main，heap256MiB，android.jar為`--lib`，上述SDK/Guava/Kotlin jars只有`--classpath`；唯一program input為runner-classes.jar。沒有依賴解析與library program輸入。
5. 純Python複製已link資源並加入唯一classes.dex至新APK；zipalign（無-f覆寫）。
6. JDK17直接執行既有apksigner.jar，heap256MiB，使用原lab template debugkey，hash預期221e0a31…f5e58；公開template密碼android，不查詢任何使用者憑證。產物公開cert須等於普通target的fac61745…3b9c。private key bytes不放evidence。
7. 以獨立apksigner verify、aapt2 badging／compiled manifest tree、SDK dexdump核對：實際package/testOnly/debuggable/min/target、唯一instrumentation及精確target/class、無permission／Activity／receiver／provider／service，DEX僅own QA namespace且含runner、不含CoreTest或SDK duplicate。驗ZIP每檔checksum及總APK hash，大小須小於1MiB。
8. Source／SDK／tool／key／target原包再hash全同後，才寫接受的artifact.json與complete receipt；之前的output不代表可安裝。

D8原launcher預設heap2GiB、apksigner預設1GiB，因此此plan直接使用JDK17與固定256MiB，避免套到工具預設。每個command獨立own session/PGID、30秒deadline、正常exit後不向cached PGID發signal；異常只對仍存活且身份匹配的自有group送一次SIGINT，失敗不自動重跑、不加heap、不略過驗證。其他heavy／VM出現也停止。

程序所有權採fail-closed：任何Popen／metadata helper前只接受CPython、main thread、單一Python thread、無abandoned Popen及SIGCHLD=SIG_DFL，並重新安裝default清掉繼承SA_NOCLDWAIT；SIG_IGN／custom handler不會被偷偷改成可用。發signal前重驗相同contract、直接強持有Popen、returncode/poll皆未完成且group=本childPID；沒有其他reaper或waitpid(-1)。正常完成、已reap、fast-child初次getpgid的ESRCH都不授權signal；ESRCH記保守失敗／實際exit觀察。BaseException、KeyboardInterrupt及Popen constructor未確認也保留閉合receipt，quiescence未知即false，不交回heavy成功。全mock負控不建立child或送真signal；既有JVM成功不重跑。

Standalone在第一個Popen之前保存並接管TERM/INT：handler**只設取消bool**，不在任意bytecode raise、reap或發signal，避免Popen返回到caller assignment/registry之間丟失child。每個自有Native Popen都放在同controller的強引用registry，stage/monitor在安全邊界看取消flag，按仍未reap的lease收尾並寫閉合回條，最後恢復原handlers。**不使用pthread_sigmask**，不讓child繼承blocked TERM；natural TERM/INT不變成constructor任意例外。模擬constructor本身BaseException仍標spawn未確認，不冒稱零child或安全完成。

Profile：start **freeDiskGiB≥2.50**、pressure1／0VM／無其他closed-set compiler；執行中 **freeDiskGiB<2.25或pressure≥2** 停止。磁碟與memory pressure分欄記錄；normal completed child、stop／nonzero與未quiescent都分列。所有命令／log／失敗中間APK保留，只新增exclusive outputs，不清任何舊成果或globalcache。

真正執行仍須root下一則明確handoff，命令為：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 package_only.py execute \
  /完整的新exclusive-output/frozen.json --execute-build-only
```

這個入口會重算命令與frozen inputs，拒絕外部改寫argv／inputs，建立一次性的execution-requested標記後才開始；原失敗run不可覆寫或重試。同一source的完整Core/JVM控制與test APK Java API編譯是不同層級；APK打包成功也不是SDK runtime或model availability PASS。完成後立即交回heavy，等待新授權才實作/審查/執行真ADB adapter。
