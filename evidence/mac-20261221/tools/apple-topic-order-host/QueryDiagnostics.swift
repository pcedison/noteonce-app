#if DEBUG
import Foundation
#if targetEnvironment(simulator)
import os
#endif

// Debug diagnostics contain only validated domains and numeric codes. Never log
// the NSError description, userInfo payload, prompt, or generated content.
enum QueryDiagnostics {
  static func payload(for error: Error) -> String {
    var errors: [[String: Any]] = []
    var pending: [(error: NSError, path: String, depth: Int)] = [(error as NSError, "root", 0)]
    var seen = Set<ObjectIdentifier>()
    var truncated = false
    while !pending.isEmpty, errors.count < 8 {
      let item = pending.removeFirst()
      let next = item.error
      guard seen.insert(ObjectIdentifier(next)).inserted else {
        truncated = true
        continue
      }
      let domain = next.domain
      let safeDomain = !domain.isEmpty && domain.utf8.count <= 256 &&
        domain.utf8.allSatisfy { byte in
          (65...90).contains(byte) || (97...122).contains(byte) ||
          (48...57).contains(byte) || byte == 46 || byte == 45 || byte == 95
        }
      errors.append(["domain": safeDomain ? domain : "redacted", "code": next.code,
                     "path": item.path, "depth": item.depth])
      if let underlying = next.userInfo[NSUnderlyingErrorKey] as? NSError {
        if pending.count < 8 {
          pending.append((underlying, item.path + ".underlying", item.depth + 1))
        } else { truncated = true }
      }
      if let multiple = next.userInfo[NSMultipleUnderlyingErrorsKey] as? [NSError] {
        for (index, child) in multiple.prefix(8).enumerated() {
          if pending.count < 8 {
            pending.append((child, item.path + ".multiple[\(index)]", item.depth + 1))
          } else { truncated = true }
        }
        if multiple.count > 8 { truncated = true }
      }
    }
    let record: [String: Any] = ["errors": errors, "truncated": truncated || !pending.isEmpty]
    guard let data = try? JSONSerialization.data(withJSONObject: record, options: [.sortedKeys]) else { return "{}" }
    return String(decoding: data, as: UTF8.self)
  }

  #if targetEnvironment(simulator)
  static func log(_ error: Error) {
    let logger = Logger(subsystem: "invalid.noteonce.lab.r110", category: "FoundationModels")
    logger.error("NoteQueryDiagnostic \(payload(for: error), privacy: .public)")
  }
  #endif
}
#endif
