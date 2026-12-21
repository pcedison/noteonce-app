# Simulator「未簽署」用語與AppGroup界線

先前3c arm64 Simulator Release報告中的「unsigned」，指建置關閉簽署、沒有使用開發者身分，並非Mach-O完全沒有任何signature。唯讀重查App與Widget實際都有linker建立的ad-hoc signature，flags `0x20002`、TeamIdentifier未設、Info.plist未bound、signed entitlements空。[去敏核對](ios-simulator-signature-scope.json)

source entitlements宣告了測試AppGroup，但不等於目前安裝包已有可用的signed AppGroup entitlement。Shutdown metadata未找到預期group；先前get-container的exit117沒有保留原argv／stderr，因此只保留未驗證狀態，不能單憑exit碼定唯一原因。沒有為此重簽、註冊、登入或修改原App。

此用語補充不改既有P0／Q21、實際注音或cold資料證據；亦不代表AppGroup／正式簽署通過。真正iphoneos7f產物另有codesign未簽署exit1的證據，與Simulator linker ad-hoc分開記錄。

OpenToday Widget本身是靜態SwiftUI標籤加widgetURL，不讀AppGroup；真SpringBoard加入與點擊可獨立測，不拿AppGroup未知補成Widget通過。Xcode27的正式前端為Device Hub，正確Home路徑是Controls > Home或bezel下方Home按鈕；先前全部Simulator關機時的cgWindowNotFound不能證明開機並選對canvas後也無法操作。[Apple正式操作方式](https://developer.apple.com/documentation/xcode/interacting-with-your-app-in-device-hub)
