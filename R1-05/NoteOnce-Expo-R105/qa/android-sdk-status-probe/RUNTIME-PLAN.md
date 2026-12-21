# SDK-only 單次 runtime 最小計畫（尚未執行）

只用既有test APK a74a3d…24979B。接受回條為原package目錄的 `artifact-independent-accepted.json`（7b0f5f…48ad6），artifact_verified=true/runtime=false；父build receipt c6e5…complete=false保留。普通target3afb、三個編譯input與原SDK/tool hashes不變，不重編／重簽，不開MainActivity／RN／WebView，不讀記事、不切前景求綠。

## A／B分欄

- A=`0d975998ed0fad4685fef648a438e6bded4c0e26bba916320cd9b0ea0b05c6c9`，是原build frozen QA map的hash，連同frozen acd301…永遠保留；artifact.qaHash若有只能是A。
- B另外hash實際runtime controller／adapter／binding／protocol／owner／metadata／static verifier檔案清單；binding綁接受回條SHA、signed APK SHA、Core7cb995…／Instrumentation353ae0…／Manifest2ff83b…與原4classpath jar hashes。B變動不修改A，也不宣稱新來源重建此APK。
- SDK one-shot key仍 `9656c8ac3e2b69a6434f25ec319fa757c6adefd87c9a956d246813578ac93652`，只由target/test APK hashes＋AVD/serial組成，不含A/B。registry固定lab `evidence/android-query-availability/requests`，不得換目錄或清claim繞過重試。

## 既有唯一VM及ADB所有權

下一則明確handoff之前只寫source／purePython／metadata。未來start門檻與floor以root新runtime授權為準；提案沿用freeDisk≥2.50開始、<2.25或pressure≥2停止擴測，單一自有既有AVD、memory2048MiB/cores2，無新image／AVD／snapshot erase。

先驗5584/5585/5042均空、無其他VM/heavy；Python預先bind/listen **127.0.0.1:5042**保留socket，再以同controller直接強持有前景ADB `server nodaemon -L acceptfd:<owned fd>`，不讓CLI自動spawn untracked daemon。原lab wrapper的ANDROID_USER_HOME/AVD_HOME與mdns關閉僅child env。若pinned adb不支援或server退出，閉合失敗，不換daemon模式。此socket activation是[AOSP公開模式](https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/android12-mainline-adbd-release/SOCKET-ACTIVATION.txt)，沒有安裝launchd/systemd或host安全變更；父socket持續持有到server清理完，避免server死後port被foreign重占。

VM只boot既有NoteOnce-durability-1d15／serial5584，無UI、無snapshot、無erase。ADB與VM都用強Popen lease，**protocol-only**：一般build cleanup不得對VM或server送host SIGINT；取消也先標flag，走guest正常關機／own-server protocol stop，無法完成就quiescence未知、不交回heavy成功。沒有pthread_sigmask或foreign PID操作。

## 觀察、呼叫與還原

1. 每次ADB都明列-P5042/-s5584、驗server lease仍live、serial/AVD精確且只有自有transport；server不在就拒絕CLI，不能暗中重啟。包路徑只接受固定target/test，實際installed APK streaming SHA核3afb/a74…；same bytes綁已接受cert/manifest。唯一target UID、run-as id、stopped=true/PID空才繼續；不為滿足guard預先force-stop。
2. 存原clock epoch＋同process monotonic、staticflags/permissions/network/無reverse與opaque AppData/LS/IDB tar/hash，不解析記事。SDK方法不含任何資料輸入。test package已佔用即拒絕；採固定canonical claim、exclusive-create，失敗不自動重試。
3. 只install -t新test package、實際byte核對後，執行唯一固定background `am instrument -w -r`，無-e／prompt／配置。4500ms SDK deadline和500ms worker清理觀察在已通過Core中；host另有有限startup/transport deadline。closed parser缺/多JSON、非零exit、未知cleanup都不變成功。
4. 所有非cleanup ADB client（包含install／instrument）由主執行緒selector在有限deadline內收取，每2秒檢查disk／pressure／foreign重工作；取消或資源stop只SIGINT強lease的自有client，不signal VM/server。未驗stdout／stderr只留byte count與SHA，原文字不落盤；只有通過closed parser的schema結果可保存。只保存schema結果、ADB命令/exit/elapsed、APK/source hashes、metadata與opaque備份；不dump其他App/logcat或讀記事。background error不外推產品前景notReady根因，不改前景再試。SDK可能更新自己的cache，不能稱整輪no writes。
5. 測量結束後才還原原stopped=true，staticflags/permissions exact，clock比原epoch+elapsed±5s，不重設牆鐘或默默grant/revoke。只在test bytes仍是a74…時卸載test package；原target不清資料／不卸載。
6. INT／TERM即使剛好收到有效SDK結果且所有children已退出，overall仍complete=false，closed結果可留，不改成成功。終局歸併與回條保存放在context最後cleanup及handlers恢復之後，使用強引用controller的實際flag，不使用較早的bool快照；__exit__清理期間取消也必須保留。cleanup以固定白名單host metadata helpers收尾，不讓取消flag阻止狀態觀察。ADB readiness在VM／adapter建立前失敗時，也只對仍owned的保留socket送host:kill、wait退出並關父listener；未知exit／live guest則quiescence未知。最後tail sync＋標準svc power shutdown，255/0只是ADB transport現象，還須實際offline及自有VM正常exit0。own server protocol stop／wait、父socket關閉，所有Root lease有明確exit才交回heavy。guest不可達時不host硬殺VM，不把未知quiescence補成PASS。

## pureMock 必須先覆蓋

接受回條／signed bytes／compiled3／SDKjar／controllerB任一漂移、固定ID/UID/serial錯、occupied ports/test包、existing claim、新B不能重試、foregroundserver退出、cleanup白名單不得執行instrument、VM protocol-only不可host signal、取消return/assignment gap、原clock+elapsed、permission漂移、wrong test bytes拒卸載、正常offline+VMexit0與未知quiescence分列。真ADB/classloader/SDK狀態全部仍未測；只有root後續explicit runtime handoff才可執行。
