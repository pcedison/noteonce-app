#if DEBUG
import Foundation
#if canImport(FoundationModels)
import FoundationModels
#endif
#if targetEnvironment(simulator)
import os
#endif

// All text fields are closed constants. Never stringify model availability or
// emit arbitrary bundle metadata, prompts, account data, or error descriptions.
enum QueryAvailabilityDiagnostics {
  enum State: String, CaseIterable {
    case available, deviceNotEligible, appleIntelligenceNotEnabled, modelNotReady, unknown
  }

  static func payload(state: State, supportsZhHantTW: Bool,
                      osVersion: OperatingSystemVersion, sdkName: String?) -> String {
    let sdk = sdkVersion(from: sdkName)
    let record: [String: Any] = [
      "event": "availability", "availability": state.rawValue,
      "supportsZhHantTW": supportsZhHantTW,
      "osVersion": [osVersion.majorVersion, osVersion.minorVersion, osVersion.patchVersion],
      "sdkVersion": sdk ?? [0, 0, 0], "sdkKnown": sdk != nil
    ]
    guard let data = try? JSONSerialization.data(withJSONObject: record, options: [.sortedKeys]) else { return "{}" }
    return String(decoding: data, as: UTF8.self)
  }

  private static func sdkVersion(from name: String?) -> [Int]? {
    let prefix = "iphonesimulator"
    guard let name, name.hasPrefix(prefix), name.utf8.count <= 40 else { return nil }
    let parts = name.dropFirst(prefix.count).split(separator: ".", omittingEmptySubsequences: false)
    guard (1...3).contains(parts.count) else { return nil }
    var numbers: [Int] = []
    for part in parts {
      guard !part.isEmpty, part.utf8.allSatisfy({ (48...57).contains($0) }),
            let number = Int(part), number <= 65535 else { return nil }
      numbers.append(number)
    }
    return numbers + Array(repeating: 0, count: 3 - numbers.count)
  }

  #if canImport(FoundationModels)
  @available(iOS 26.0, macOS 26.0, *)
  static func state(for availability: SystemLanguageModel.Availability) -> State {
    switch availability {
    case .available: return .available
    case .unavailable(let reason):
      switch reason {
      case .deviceNotEligible: return .deviceNotEligible
      case .appleIntelligenceNotEnabled: return .appleIntelligenceNotEnabled
      case .modelNotReady: return .modelNotReady
      @unknown default: return .unknown
      }
    @unknown default: return .unknown
    }
  }

  #if targetEnvironment(simulator)
  @available(iOS 26.0, *)
  static func log(_ availability: SystemLanguageModel.Availability, supportsZhHantTW: Bool) {
    let record = payload(state: state(for: availability), supportsZhHantTW: supportsZhHantTW,
                         osVersion: ProcessInfo.processInfo.operatingSystemVersion,
                         sdkName: Bundle.main.object(forInfoDictionaryKey: "DTSDKName") as? String)
    let logger = Logger(subsystem: "invalid.noteonce.lab.r110", category: "FoundationModels")
    logger.info("NoteQueryDiagnostic \(record, privacy: .public)")
  }
  #endif
  #endif
}
#endif
