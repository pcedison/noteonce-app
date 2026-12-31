package expo.modules.notemind

import android.view.WindowManager
import expo.modules.kotlin.functions.Coroutine
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

// Android 的原型外殼。這一版先接語音試用；手機內建的 AI（Gemini Nano）還沒接，所以一律回報這支手機不能用，
// 頁面會改用不需要 AI 的模糊搜尋和程式判斷。
class NoteMindModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("NoteMind")
    AsyncFunction("status") { -> Voice.about() }
    AsyncFunction("run") { input: String -> Voice.refuse(input) }
    AsyncFunction("voice") Coroutine { action: String, arg: String -> Voice.handle(appContext, action, arg) }
    AsyncFunction("awake") { on: Boolean ->
      appContext.currentActivity?.let { activity ->
        activity.runOnUiThread {
          if (on) activity.window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
          else activity.window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
      }
      Unit
    }
  }
}
