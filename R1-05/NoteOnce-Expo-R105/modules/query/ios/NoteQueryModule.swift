import Foundation
import ExpoModulesCore
#if canImport(FoundationModels)
import FoundationModels
#endif

public final class NoteQueryModule: Module {
  public func definition() -> ModuleDefinition {
    Name("NoteQuery")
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
