import Foundation
import FoundationModels

func require(_ condition: @autoclosure () -> Bool, _ label: String) {
  if !condition() { print("FAIL: \(label)"); exit(1) }
}

@main struct QueryAvailabilityDiagnosticsTests {
  static func main() throws {
    let version = OperatingSystemVersion(majorVersion: 26, minorVersion: 7, patchVersion: 3)
    for state in QueryAvailabilityDiagnostics.State.allCases {
      for supported in [true, false] {
        let text = QueryAvailabilityDiagnostics.payload(state: state, supportsZhHantTW: supported,
                                                       osVersion: version, sdkName: "iphonesimulator26.5")
        let record = try JSONSerialization.jsonObject(with: Data(text.utf8)) as! [String: Any]
        require(Set(record.keys) == ["event", "availability", "supportsZhHantTW", "osVersion", "sdkVersion", "sdkKnown"], "closed availability fields")
        require(record["event"] as? String == "availability", "fixed event")
        require(record["availability"] as? String == state.rawValue, "retains each safe availability state")
        require(record["supportsZhHantTW"] as? Bool == supported, "retains locale support boolean")
        require(record["osVersion"] as? [Int] == [26, 7, 3], "numeric OS version")
        require(record["sdkVersion"] as? [Int] == [26, 5, 0], "numeric simulator SDK version")
        require(record["sdkKnown"] as? Bool == true, "known SDK")
      }
    }
    for sdk in [nil, "PRIVATE_SENTINEL account@example.invalid", "iphonesimulator26.5\nPRIVATE_SENTINEL", "iphonesimulator-26.5", "iphonesimulator26..5", "iphonesimulator99999999999999999999999", "iphonesimulator26.5.0.1"] {
      let text = QueryAvailabilityDiagnostics.payload(state: .unknown, supportsZhHantTW: false,
                                                     osVersion: version, sdkName: sdk)
      require(!text.contains("PRIVATE_SENTINEL"), "never emits original SDK metadata")
      let record = try JSONSerialization.jsonObject(with: Data(text.utf8)) as! [String: Any]
      require(record["sdkKnown"] as? Bool == false, "rejects missing or malformed SDK metadata")
      require(record["sdkVersion"] as? [Int] == [0, 0, 0], "unknown SDK has numeric sentinel")
    }
    if #available(macOS 26.0, *) {
      let cases: [(SystemLanguageModel.Availability, QueryAvailabilityDiagnostics.State)] = [
        (.available, .available),
        (.unavailable(.deviceNotEligible), .deviceNotEligible),
        (.unavailable(.appleIntelligenceNotEnabled), .appleIntelligenceNotEnabled),
        (.unavailable(.modelNotReady), .modelNotReady)
      ]
      for (input, expected) in cases {
        require(QueryAvailabilityDiagnostics.state(for: input) == expected, "maps real public enum without model access")
      }
    }
    print("PASS: closed availability states, locale boolean, numeric versions, metadata privacy, public enum mapping; no model calls")
  }
}
