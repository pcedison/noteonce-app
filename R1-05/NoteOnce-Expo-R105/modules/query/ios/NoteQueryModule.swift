import Foundation
import ExpoModulesCore
#if canImport(FoundationModels)
import FoundationModels
#endif

public final class NoteQueryModule: Module {
  public func definition() -> ModuleDefinition {
    Name("NoteQuery")
    AsyncFunction("status") { () -> String in
      #if canImport(FoundationModels)
      if #available(iOS 26.0, *) {
        let model = SystemLanguageModel.default
        #if DEBUG && targetEnvironment(simulator)
        QueryAvailabilityDiagnostics.log(model.availability,
          supportsZhHantTW: model.supportsLocale(Locale(identifier: "zh-Hant-TW")))
        #endif
        guard model.isAvailable else { return "notReady" }
        return model.supportsLocale(Locale(identifier: "zh-Hant-TW")) ? "apple" : "language"
      }
      #endif
      return "unsupported"
    }
    AsyncFunction("parse") { (input: String) async throws -> String in
      #if canImport(FoundationModels)
      if #available(iOS 26.0, *) {
        let model = SystemLanguageModel.default
        guard input.utf16.count <= 900, model.isAvailable,
              model.supportsLocale(Locale(identifier: "zh-Hant-TW")) else { return "" }
        return try await structuredQuery(input)
      }
      #endif
      return ""
    }
  }
}
