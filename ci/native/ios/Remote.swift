import Darwin
import XCTest

/// 只替 ci/native/run.py 操作畫面，不含任何判斷。待測 App 是未修改的 Release 包，沒有測試掛鉤。
final class Remote: XCTestCase {
    private var socketFD: Int32 = -1
    private var pending = [UInt8]()

    func testRemote() throws {
        continueAfterFailure = true
        let port = try XCTUnwrap(UInt16(ProcessInfo.processInfo.environment["DRIVER_PORT"] ?? ""))
        let id = try XCTUnwrap(ProcessInfo.processInfo.environment["DRIVER_APP"])
        try connect(port)
        let app = XCUIApplication(bundleIdentifier: id)
        // 座標以主畫面程式為準。點擊前就不必等待測 App 回報畫面，主機忙碌時才不會逾時中斷。
        let screen = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        while let message = nextMessage(), let action = message["do"] as? String {
            var answer: [String: Any] = ["ok": true]
            switch action {
            case "ping": break
            case "launch": app.launch()
            case "activate": named(message, or: app).activate()
            case "home": XCUIDevice.shared.press(.home)
            case "tap":
                let point = CGVector(dx: message["x"] as? Double ?? 0, dy: message["y"] as? Double ?? 0)
                screen.coordinate(withNormalizedOffset: .zero).withOffset(point).tap()
            case "drag":
                // 按住很短的時間再移動，網頁收到的是一次連續的滑動。
                let from = CGVector(dx: message["x"] as? Double ?? 0, dy: message["y"] as? Double ?? 0)
                let to = CGVector(dx: message["to_x"] as? Double ?? 0, dy: message["to_y"] as? Double ?? 0)
                let corner = screen.coordinate(withNormalizedOffset: .zero)
                corner.withOffset(from).press(forDuration: 0.05, thenDragTo: corner.withOffset(to))
            case "dismiss":
                // 系統視窗要直接按它的按鈕。用座標點時，測試框架會先自動關掉視窗，那一下再落到底下的畫面。
                let button = app.alerts.buttons[message["text"] as? String ?? ""]
                let shown = button.waitForExistence(timeout: 5)
                if shown { button.tap() }
                answer["ok"] = shown
            case "type": app.typeText(message["text"] as? String ?? "")
            case "nodes":
                var rows = [[Any]]()
                if let root = try? named(message, or: app).snapshot() { collect(root, into: &rows) }
                answer["nodes"] = rows
            case "size":
                answer["size"] = [Double(screen.frame.width), Double(screen.frame.height)]
            case "keys":
                let keys = app.keyboards.firstMatch
                if keys.exists { answer["top"] = Double(keys.frame.minY) }
            case "hush":
                // 鍵盤上方的「完成」只收起鍵盤，不會送出或改字。
                if app.keyboards.firstMatch.exists {
                    let done = app.toolbars.buttons.matching(NSPredicate(format: "label IN %@", ["Done", "完成"])).firstMatch
                    if done.exists { done.tap() } else { answer["ok"] = false }
                    _ = app.keyboards.firstMatch.waitForNonExistence(timeout: 5)
                }
            case "seen", "press":
                // 通知橫幅、授權視窗與系統設定都在別的程式裡，直接找到那個項目。
                let target = named(message, or: app)
                let text = message["text"] as? String ?? ""
                let toggle = message["switch"] as? Bool ?? false
                let exact = message["exact"] as? Bool ?? false
                let wanted = NSPredicate(format: exact ? "label == %@" : "label CONTAINS %@", text)
                let kinds = toggle ? target.switches : target.descendants(matching: .any)
                var item = kinds.matching(wanted).firstMatch
                let found = item.waitForExistence(timeout: message["wait"] as? Double ?? 10)
                answer["ok"] = found
                if found { answer["label"] = item.label }
                guard found, action == "press" else { break }
                if toggle {
                    // 只點開關本身。點整列的中央不會切換。
                    if (item.value as? String) != "1" {
                        item.coordinate(withNormalizedOffset: CGVector(dx: 0.93, dy: 0.5)).tap()
                        _ = XCTWaiter.wait(for: [expectation(for: NSPredicate(format: "value == '1'"), evaluatedWith: item)], timeout: 5)
                    }
                    answer["value"] = (item.value as? String) ?? ""
                } else {
                    let button = target.buttons.matching(wanted).firstMatch
                    if button.exists { item = button }
                    item.tap()
                }
            case "scroll":
                let target = named(message, or: app)
                let ready = target.state == .runningForeground
                if ready { target.swipeUp() }
                answer["ok"] = ready
            case "a11y":
                // 系統內建的讀屏稽核。只收集，由 run.py 記錄。
                var issues = [String]()
                if #available(iOS 17.0, *) {
                    try? app.performAccessibilityAudit { issue in
                        issues.append("\(issue.auditType.rawValue)｜\(issue.compactDescription)｜\(issue.element?.label ?? "")")
                        return true
                    }
                }
                answer["issues"] = issues
            case "front":
                answer["ok"] = named(message, or: app).wait(for: .runningForeground, timeout: message["wait"] as? Double ?? 5)
            case "center":
                // 從左上角往下拉開通知中心。
                let top = screen.coordinate(withNormalizedOffset: CGVector(dx: 0.2, dy: 0.0))
                top.press(forDuration: 0.1, thenDragTo: screen.coordinate(withNormalizedOffset: CGVector(dx: 0.2, dy: 0.8)))
            case "quit":
                send(answer)
                return
            default: answer["ok"] = false
            }
            send(answer)
        }
    }

    private func named(_ message: [String: Any], or app: XCUIApplication) -> XCUIApplication {
        guard let other = message["app"] as? String, !other.isEmpty else { return app }
        return XCUIApplication(bundleIdentifier: other)
    }

    private func collect(_ item: XCUIElementSnapshot, into rows: inout [[Any]]) {
        let value = (item.value as? String) ?? ""
        if !item.label.isEmpty || !value.isEmpty {
            let box = item.frame
            let numbers = [box.minX, box.minY, box.width, box.height].map { $0.isFinite ? Double($0) : -1 }
            rows.append([item.label, value, numbers[0], numbers[1], numbers[2], numbers[3]])
        }
        for child in item.children { collect(child, into: &rows) }
    }

    private func connect(_ port: UInt16) throws {
        socketFD = socket(AF_INET, SOCK_STREAM, 0)
        var address = sockaddr_in()
        address.sin_family = sa_family_t(AF_INET)
        address.sin_port = port.bigEndian
        address.sin_addr.s_addr = inet_addr("127.0.0.1")
        let status = withUnsafePointer(to: &address) {
            $0.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.connect(socketFD, $0, socklen_t(MemoryLayout<sockaddr_in>.size))
            }
        }
        XCTAssertEqual(status, 0)
        if status != 0 { throw XCTSkip("driver host unavailable") }
    }

    private func nextMessage() -> [String: Any]? {
        while true {
            if let end = pending.firstIndex(of: 10) {
                let line = Data(pending[..<end])
                pending.removeSubrange(...end)
                return (try? JSONSerialization.jsonObject(with: line)) as? [String: Any]
            }
            var chunk = [UInt8](repeating: 0, count: 4096)
            let count = recv(socketFD, &chunk, chunk.count, 0)
            if count <= 0 { return nil }
            pending += chunk[..<count]
        }
    }

    private func send(_ answer: [String: Any]) {
        guard var data = try? JSONSerialization.data(withJSONObject: answer) else { return }
        data.append(10)
        data.withUnsafeBytes { raw in
            var sent = 0
            while sent < raw.count {
                let count = Darwin.send(socketFD, raw.baseAddress! + sent, raw.count - sent, 0)
                if count <= 0 { return }
                sent += count
            }
        }
    }
}
