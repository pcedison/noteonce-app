import ExpoModulesCore
import UIKit

public final class NoteMindModule: Module {
  public func definition() -> ModuleDefinition {
    Name("NoteMind")
    AsyncFunction("status") { () -> String in Mind.status() }
    AsyncFunction("run") { (input: String) async throws -> String in try await Mind.run(input) }
    // 考題庫要十幾分鐘，螢幕暫時不自動關。
    // 語音試用：錄音、用 TinyASR 或 Apple 內建辨識轉成文字。
    AsyncFunction("voice") { (action: String, arg: String) async throws -> String in try await Voice.handle(action, arg) }
    AsyncFunction("awake") { (on: Bool) in UIApplication.shared.isIdleTimerDisabled = on }.runOnQueue(.main)
  }
}
