# noteonce Flutter（iOS / Android 雙平台）

**一天一頁，未完成自己跟著你走。**

## 路線決策

選 **Flutter**，不選 Kotlin 原生、不選 PWA wrapper：

- Marcus 先前已關注 Flutter 一次編雙平台；一套 Dart 程式碼同時出 iOS + Android，
  主題（A 紙質手帳／C 日系極簡白／H 報紙編輯／綠 原始綠）與順延邏輯只維護一份。
- Kotlin 原生只能做 Android，iOS 還要再寫一遍 SwiftUI（已有 noteonce-ios），
  雙份邏輯會漂移——今天 A/C/H 圖就示範過漂移的代價。
- PWA wrapper（Capacitor/TWA）最快，但 Widget、鎖屏、Siri/App Intents、
  商店審核體驗都受限；PWA 版已存在，wrapper 沒有新增價值。
- 2026-12-17 已驗證 Flutter 3.50.1 / Dart 3.14.0、Android SDK 35/36、JDK17。
  `flutter test` 7 條全過（6 logic + 1 smoke），debug APK 建置成功
  （147 MB、package `com.example.noteonce`、minSdk 24、targetSdk 36，
  BUILD SUCCESSFUL 56s）。iOS 仍需 macOS + Xcode，未在此驗證。

## 已實作（lib/）

- `lib/logic.dart`：純邏輯——順延候選、rolledDays、拖最久釘頂、streak
  （今天未完成不斷連）、清償文案、主題 fallback。與 PWA/iOS 規則一致。
- `lib/main.dart`：今日頁、順延橫幅（移到今天／先放著 parked）、拖最久放大
  泛黃卡、完成紅「完」章、streak、每週回顧、打開即輸入聚焦、
  四主題切換持久化、shared_preferences 本地儲存、剪貼簿 JSON 匯出／匯入、
  首次種子示範（昨天未完成＋順延 4 天卡）、長按刪除。
- `test/logic_test.dart`：6 條 unit tests（順延、釘頂、streak、主題、JSON）。

## 建置步驟（一般機器：Mac / Windows / CI）

平台資料夾（android/、ios/）已在 repo 內，但 24 個二進位檔
（`gradle-wrapper.jar`、Android mipmap 圖示 5 檔、iOS 圖示 18 檔）
未進 repo。clone 後第一次建置前，先跑一次 setup script 重新生成
（會保留 `lib/`、`test/`、`pubspec.yaml` 等手寫檔案）：

```sh
cd flutter
bash setup-missing-binaries.sh
flutter pub get
flutter test
flutter build apk --debug          # Android 側載測試
flutter build apk --release        # Android release（需先設正式簽章）
flutter build ios --release        # iOS（需 macOS + Xcode + 簽章）
```

上架前必改：`applicationId` 目前是模板值 `com.example.noteonce`
（android/app/build.gradle.kts），release 仍用 debug 簽章，兩者都要換成正式值。

### Muse VM 沙盒建置備註（一般機器不用看）

2026-12-17 在 Muse VM 內，sandbox 攔截 Java TCP，Gradle daemon / worker
daemon 連不上、Java 不能直連外網抓依賴。當時解法是本地 Maven repo 預抓依賴
＋ in-process javac/Kotlin ＋ heap 對齊 no-daemon；那些檔案（`local-maven/`、
`.build-tools/`、`android/local-repo.init.gradle`）已列入 .gitignore、不進 repo，
repo 內的建置設定已還原為標準 google() / mavenCentral()。

## 未做／下一步

- 實機安裝驗證未做（APK 為 debug 簽章，可側載）；iOS 未編譯驗證。
- Widget／鎖屏（Android Glance、iOS WidgetKit 需原生橋接）、通知、iCloud/同步、
  月曆與換日手勢、重複記事——第二階段。
- 與 noteonce-ios 關係：Flutter 版成熟後可取代雙維護；在此之前 iOS 原生版
  繼續當主力，分支 feature/deep-optimization-20261217 未合併、未動。
