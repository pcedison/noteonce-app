import Foundation
#if canImport(FoundationModels)
import FoundationModels
#endif
let v = ProcessInfo.processInfo.operatingSystemVersionString
print("os:", v)
#if canImport(FoundationModels)
if #available(macOS 26.0, *) {
  let m = SystemLanguageModel.default
  print("availability:", m.availability)
  print("zh-Hant:", m.supportsLocale(Locale(identifier: "zh-Hant-TW")))
} else { print("availability: os too old") }
#else
print("availability: sdk without FoundationModels")
#endif
