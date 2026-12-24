import Darwin
import XCTest

/// 只替 ci/native/run.py 操作畫面，不含任何判斷。待測 App 是未修改的 Release 包，沒有測試掛鉤。
final class Remote: XCTestCase {
    private var socketFD: Int32 = -1
    private var pending = [UInt8]()

    func testRemote() throws {
        continueAfterFailure = true
        let port = try XCTUnwrap(UInt16(ProcessInfo.processInfo.environment["DRIVER_PORT"] ?? ""))
        try connect(port)
        let app = XCUIApplication(bundleIdentifier: "invalid.noteonce.lab.r110")
        // 座標以主畫面程式為準。點擊前就不必等待測 App 回報畫面，主機忙碌時才不會逾時中斷。
        let screen = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        while let message = nextMessage(), let action = message["do"] as? String {
            var answer: [String: Any] = ["ok": true]
            switch action {
            case "ping": break
            case "launch": app.launch()
            case "activate": app.activate()
            case "home": XCUIDevice.shared.press(.home)
            case "tap":
                let point = CGVector(dx: message["x"] as? Double ?? 0, dy: message["y"] as? Double ?? 0)
                screen.coordinate(withNormalizedOffset: .zero).withOffset(point).tap()
            case "dismiss":
                // 系統視窗要直接按它的按鈕。用座標點時，測試框架會先自動關掉視窗，那一下再落到底下的畫面。
                let button = app.alerts.buttons[message["text"] as? String ?? ""]
                let shown = button.waitForExistence(timeout: 5)
                if shown { button.tap() }
                answer["ok"] = shown
            case "type": app.typeText(message["text"] as? String ?? "")
            case "nodes":
                var rows = [[Any]]()
                if let root = try? app.snapshot() { collect(root, into: &rows) }
                answer["nodes"] = rows
            case "quit":
                send(answer)
                return
            default: answer["ok"] = false
            }
            send(answer)
        }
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
