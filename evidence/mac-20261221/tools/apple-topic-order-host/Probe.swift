import Foundation
import FoundationModels

private struct Fixture: Decodable {
  let id: String
  let group: String
  let question: String
  let intent: String
  let topic: String
}
private struct FixtureRoot: Decodable { let cases: [Fixture] }

private func emit(_ record: [String: Any]) {
  guard let data = try? JSONSerialization.data(withJSONObject: record, options: [.sortedKeys]) else { return }
  FileHandle.standardOutput.write(data)
  FileHandle.standardOutput.write(Data([10]))
}

@main struct Probe {
  static func main() async {
    // These arguments are frozen local synthetic fixture/envelope files, never an
    // App container or free-form user input. The supervisor verifies their hashes.
    guard CommandLine.arguments.count == 3,
          let data = try? Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])),
          let root = try? JSONDecoder().decode(FixtureRoot.self, from: data),
          root.cases.count == 6,
          let prefix = try? String(contentsOfFile: CommandLine.arguments[2], encoding: .utf8) else {
      emit(["event": "setup", "status": "invalid-fixture"])
      return
    }
    let model = SystemLanguageModel.default
    let state = QueryAvailabilityDiagnostics.state(for: model.availability)
    let isAvailable = model.isAvailable
    let supports = model.supportsLocale(Locale(identifier: "zh-Hant-TW"))
    let os = ProcessInfo.processInfo.operatingSystemVersion
    emit(["event": "environment", "availability": state.rawValue,
          "isAvailable": isAvailable, "supportsZhHantTW": supports,
          "osVersion": [os.majorVersion, os.minorVersion, os.patchVersion]])
    guard state == .available && isAvailable else {
      emit(["event": "skipped", "reason": "modelUnavailable"])
      return
    }
    guard supports else {
      emit(["event": "skipped", "reason": "languageUnsupported"])
      return
    }
    for (index, fixture) in root.cases.enumerated() {
      let started = Date()
      emit(["event": "attempt", "sampleIndex": index])
      do {
        let questionData = try JSONSerialization.data(
          withJSONObject: fixture.question,
          options: [.fragmentsAllowed, .withoutEscapingSlashes])
        let input = prefix + String(decoding: questionData, as: UTF8.self)
        // This is the unchanged production extraction function. No options,
        // sampling changes, model fallback, local topic repair or confirmation.
        let raw = try await structuredQuery(input)
        let object = try JSONSerialization.jsonObject(with: Data(raw.utf8)) as? [String: String]
        let intents = ["buy", "visit", "remind", "text"]
        let actualIntent = object?["intent"] ?? ""
        let closed = object.map { Set($0.keys) == Set(["intent", "topic"]) } ?? false
        let valid = closed && intents.contains(actualIntent)
        emit(["event": "success", "sampleIndex": index,
              "elapsedMs": Int(Date().timeIntervalSince(started) * 1000),
              "jsonValid": valid,
              "actualIntent": intents.contains(actualIntent) ? actualIntent : "invalid",
              "intentMatchesExpected": valid && actualIntent == fixture.intent,
              "topicMatchesExpected": valid && object?["topic"] == fixture.topic,
              "topicUtf16Count": object?["topic"]?.utf16.count ?? -1,
              "topicEqualsWholeQuestion": object?["topic"] == fixture.question,
              "topicEqualsExpectedPlusNoteFraming": object?["topic"] == fixture.topic + "的記事",
              "topicEqualsExpectedPlusAppointment": object?["topic"] == fixture.topic + "預約",
              "topicContainsExpected": object?["topic"]?.contains(fixture.topic) ?? false,
              "questionContainsTopic": object?["topic"].map { fixture.question.contains($0) } ?? false])
      } catch {
        let safe = Data(QueryDiagnostics.payload(for: error).utf8)
        let diagnostics = (try? JSONSerialization.jsonObject(with: safe)) as? [String: Any] ?? [:]
        emit(["event": "failure", "sampleIndex": index, "diagnostics": diagnostics])
      }
    }
  }
}
