// 手機內建模型的唯一入口。App 與 Mac 考題庫的小程式共用這一份。
// 只收「說明、內容、輸出格式」，回傳符合格式的 JSON。沒有網路、檔案或改記事的能力。
import Foundation
#if canImport(FoundationModels)
import FoundationModels
#endif

enum MindError: Error { case format, unavailable }

enum Mind {
  static func status() -> String {
    var out: [String: Any] = ["os": ProcessInfo.processInfo.operatingSystemVersionString, "machine": machine()]
    #if canImport(FoundationModels)
    if #available(iOS 26.0, macOS 26.0, *) {
      let model = SystemLanguageModel.default
      switch model.availability {
      case .available:
        let missing = ["zh-Hant-TW", "zh-Hans-CN", "en-US"].filter { !model.supportsLocale(Locale(identifier: $0)) }
        out["state"] = "ready"
        out["missing"] = missing
      case .unavailable(.deviceNotEligible): out["state"] = "device"
      case .unavailable(.appleIntelligenceNotEnabled): out["state"] = "off"
      case .unavailable(.modelNotReady): out["state"] = "loading"
      case .unavailable: out["state"] = "other"
      }
    } else { out["state"] = "old" }
    #else
    out["state"] = "old"
    #endif
    // 只記狀態，不記任何內容。模擬器測試靠這一行確認橋接有接上。
    NSLog("noteonce-ai model state: %@", out["state"] as? String ?? "")
    return text(out)
  }

  static func run(_ json: String) async throws -> String {
    guard json.utf16.count <= 24000, let data = json.data(using: .utf8),
          let input = try JSONSerialization.jsonObject(with: data) as? [String: Any],
          let instructions = input["instructions"] as? String, let prompt = input["prompt"] as? String,
          let shape = input["schema"] as? [String: Any] else { throw MindError.format }
    let most = min(max(input["max"] as? Int ?? 400, 50), 1200)
    #if canImport(FoundationModels)
    if #available(iOS 26.0, macOS 26.0, *) {
      guard SystemLanguageModel.default.isAvailable else { throw MindError.unavailable }
      let schema = try GenerationSchema(root: try build(shape), dependencies: [])
      // 每次都用新的對話，前一題不會影響下一題。固定取最可能的字，同一題重跑才比得出差別。
      let session = LanguageModelSession(instructions: instructions)
      let reply = try await session.respond(to: prompt, schema: schema, includeSchemaInPrompt: true,
                                            options: GenerationOptions(sampling: .greedy, maximumResponseTokens: most))
      return reply.content.jsonString
    }
    #endif
    throw MindError.unavailable
  }

  #if canImport(FoundationModels)
  @available(iOS 26.0, macOS 26.0, *)
  private static func build(_ x: [String: Any]) throws -> DynamicGenerationSchema {
    let about = x["d"] as? String
    switch x["type"] as? String {
    case "string": return DynamicGenerationSchema(type: String.self, guides: [])
    case "int": return DynamicGenerationSchema(type: Int.self, guides: [])
    case "bool": return DynamicGenerationSchema(type: Bool.self, guides: [])
    case "enum":
      guard let of = x["of"] as? [String], !of.isEmpty else { throw MindError.format }
      return DynamicGenerationSchema(name: x["name"] as? String ?? "Choice" + String(of.count), description: about, anyOf: of)
    case "array":
      guard let of = x["of"] as? [String: Any] else { throw MindError.format }
      return DynamicGenerationSchema(arrayOf: try build(of), minimumElements: nil, maximumElements: x["max"] as? Int)
    case "object":
      guard let name = x["name"] as? String, let props = x["props"] as? [[String: Any]] else { throw MindError.format }
      return DynamicGenerationSchema(name: name, description: about, properties: try props.map { p in
        guard let n = p["n"] as? String, let t = p["t"] as? [String: Any] else { throw MindError.format }
        return DynamicGenerationSchema.Property(name: n, description: p["d"] as? String, schema: try build(t))
      })
    default: throw MindError.format
    }
  }
  #endif

  private static func machine() -> String {
    var info = utsname()
    uname(&info)
    return withUnsafeBytes(of: &info.machine) { String(decoding: $0.prefix { $0 != 0 }, as: UTF8.self) }
  }
  static func text(_ x: Any) -> String {
    (try? JSONSerialization.data(withJSONObject: x)).map { String(decoding: $0, as: UTF8.self) } ?? "{}"
  }
}
