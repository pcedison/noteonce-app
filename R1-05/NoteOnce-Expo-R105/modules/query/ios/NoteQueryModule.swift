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
        let session = LanguageModelSession(model: model)
        let result = try await session.respond(to: input)
        return result.content
      }
      #endif
      return ""
    }
  }
}
