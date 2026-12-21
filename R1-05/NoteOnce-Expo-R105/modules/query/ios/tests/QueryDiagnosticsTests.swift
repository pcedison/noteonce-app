import Foundation

func check(_ condition: @autoclosure () -> Bool, _ label: String) {
  if !condition() {
    print("FAIL: \(label)")
    exit(1)
  }
}

func diagnostic(_ error: Error) throws -> [String: Any] {
  let json = QueryDiagnostics.payload(for: error)
  check(!json.contains("PRIVATE_SENTINEL"), "description and custom userInfo stay private")
  return try JSONSerialization.jsonObject(with: Data(json.utf8)) as! [String: Any]
}

final class CyclicError: NSError, @unchecked Sendable {
  override var userInfo: [String: Any] { [NSUnderlyingErrorKey: self] }
  init() { super.init(domain: "invalid.noteonce.cycle", code: -5, userInfo: nil) }
  required init?(coder: NSCoder) { nil }
}

@main struct QueryDiagnosticsTests {
  static func main() throws {
    let underlying = NSError(domain: "NSOSStatusErrorDomain", code: -34018, userInfo: [NSLocalizedDescriptionKey: "PRIVATE_SENTINEL description"])
    let error = NSError(domain: "invalid.noteonce.synthetic", code: -900001, userInfo: [
      NSUnderlyingErrorKey: underlying,
      NSLocalizedDescriptionKey: "PRIVATE_SENTINEL question",
      "account": "PRIVATE_SENTINEL account"
    ])
    let record = try diagnostic(error)
    check(Set(record.keys) == ["errors", "truncated"], "only closed diagnostic fields")
    let errors = record["errors"] as? [[String: Any]] ?? []
    check(errors.count == 2, "retains underlying error chain")
    check(errors[0]["domain"] as? String == "invalid.noteonce.synthetic", "full safe domain")
    check(errors[0]["code"] as? Int == -900001, "preserves sign and code beyond five digits")
    check(errors[1]["code"] as? Int == -34018, "preserves underlying signed code")
    check(Set(errors[0].keys) == ["domain", "code", "path", "depth"], "does not expose userInfo keys or values")
    check(errors[0]["path"] as? String == "root", "identifies root error")
    check(errors[0]["depth"] as? Int == 0, "root hierarchy depth")
    check(errors[1]["path"] as? String == "root.underlying", "identifies underlying error parent")
    check(errors[1]["depth"] as? Int == 1, "underlying hierarchy depth")
    check(record["truncated"] as? Bool == false, "complete chain marked complete")

    let maxRecord = try diagnostic(NSError(domain: "NSCocoaErrorDomain", code: Int.max))
    let maxErrors = maxRecord["errors"] as! [[String: Any]]
    check(maxErrors[0]["code"] as? Int == Int.max, "preserves full Int range")
    let minRecord = try diagnostic(NSError(domain: "NSCocoaErrorDomain", code: Int.min))
    let minErrors = minRecord["errors"] as! [[String: Any]]
    check(minErrors[0]["code"] as? Int == Int.min, "preserves minimum signed code without abs overflow")

    let unsafe = try diagnostic(NSError(domain: "PRIVATE_SENTINEL account@example.invalid\n", code: 1))
    let unsafeErrors = unsafe["errors"] as! [[String: Any]]
    check(unsafeErrors[0]["domain"] as? String == "redacted", "redacts unsafe domain characters")

    let multiple = NSError(domain: "FoundationModels.LanguageModelSession.GenerationError", code: -1, userInfo: [
      NSMultipleUnderlyingErrorsKey: [
        NSError(domain: "ModelManagerServices.ModelManagerError", code: 1026),
        NSError(domain: "invalid.noteonce.secondary", code: -900002, userInfo: [NSLocalizedDescriptionKey: "PRIVATE_SENTINEL"])
      ]
    ])
    let multipleRecord = try diagnostic(multiple)
    let multipleErrors = multipleRecord["errors"] as! [[String: Any]]
    check(multipleErrors.count == 3, "retains multiple underlying errors used by FoundationModels")
    check(multipleErrors[1]["domain"] as? String == "ModelManagerServices.ModelManagerError", "retains model manager domain")
    check(multipleErrors[1]["code"] as? Int == 1026, "retains model manager code")
    check(multipleErrors[2]["code"] as? Int == -900002, "retains sibling signed code")
    check(multipleErrors[1]["path"] as? String == "root.multiple[0]", "preserves first array child path")
    check(multipleErrors[2]["path"] as? String == "root.multiple[1]", "preserves second array child path")
    check(multipleErrors[2]["depth"] as? Int == 1, "preserves array child depth")

    var deep = NSError(domain: "invalid.noteonce.deep", code: 0)
    for code in 1...12 { deep = NSError(domain: "invalid.noteonce.deep", code: code, userInfo: [NSUnderlyingErrorKey: deep]) }
    let deepRecord = try diagnostic(deep)
    check((deepRecord["errors"] as! [[String: Any]]).count == 8, "bounds chain depth")
    check(deepRecord["truncated"] as? Bool == true, "marks chain depth truncation")

    let cycleRecord = try diagnostic(CyclicError())
    check((cycleRecord["errors"] as! [[String: Any]]).count == 1, "stops error identity cycle")
    check(cycleRecord["truncated"] as? Bool == true, "marks cycle truncation")
    print("PASS: safe NSError domain, full signed codes, privacy, depth, and cycle checks")
  }
}
